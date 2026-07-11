import os

from langgraph.config import get_stream_writer

from tools.filter_tools import FileFilter
from tools.hash_tools import compute_md5

HASH_SIZE_LIMIT_DEFAULT = 500 * 1024 * 1024  # 500 MB


def scan_folder(state: dict) -> dict:
    root   = state["root_dir"]
    cfg    = state.get("cleaner_config", {})
    writer = get_stream_writer()

    hash_limit = cfg.get("hash_size_limit_mb", 500) * 1024 * 1024
    ffilter    = FileFilter.from_config(cfg)

    file_inventory: list[dict] = []
    dir_inventory:  list[dict] = []
    ignored_dirs  = 0
    ignored_files = 0

    writer({"type": "phase", "name": "Scanning", "root": root})

    for dirpath, dirnames, filenames in os.walk(root):
        # Calculate depth relative to root (root itself = depth 0)
        rel = os.path.relpath(dirpath, root)
        depth = 0 if rel == "." else len(rel.split(os.sep))

        # Prune ignored directories in-place — os.walk respects this
        pruned = ffilter.prune_dirnames(dirnames, depth)
        ignored_dirs += pruned

        files_in_dir: list[dict] = []
        for fname in filenames:
            if ffilter.should_skip_file(fname):
                ignored_files += 1
                continue

            fpath = os.path.join(dirpath, fname)
            try:
                stat = os.stat(fpath)
                md5  = compute_md5(fpath) if stat.st_size < hash_limit else None
                entry = {
                    "path":        fpath,
                    "name":        fname,
                    "extension":   os.path.splitext(fname)[1].lower(),
                    "size":        stat.st_size,
                    "modified_at": stat.st_mtime,
                    "md5":         md5,
                }
                file_inventory.append(entry)
                files_in_dir.append(entry)
            except (PermissionError, OSError):
                pass

        dir_inventory.append({
            "path":       dirpath,
            "file_count": len(files_in_dir),
            "total_size": sum(f["size"] for f in files_in_dir),
        })

        # Emit live progress after each directory
        writer({
            "type":        "scan_progress",
            "current_dir": os.path.relpath(dirpath, root),
            "files_found": len(file_inventory),
            "dirs_scanned": len(dir_inventory),
        })

    writer({
        "type":        "phase_done",
        "name":        "Scanning",
        "total_files": len(file_inventory),
        "total_dirs":  len(dir_inventory),
    })

    msg = (f"Scanned {len(file_inventory)} files across {len(dir_inventory)} dirs "
           f"(skipped {ignored_dirs} dirs, {ignored_files} files)")
    return {
        "file_inventory":    file_inventory,
        "dir_inventory":     dir_inventory,
        "ignored_dirs_count":  ignored_dirs,
        "ignored_files_count": ignored_files,
        "messages": [msg],
    }

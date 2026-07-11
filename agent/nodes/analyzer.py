import os
from collections import defaultdict

from langgraph.config import get_stream_writer

CATEGORIES: dict = {
    "Images":      {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".heic", ".tiff"},
    "Videos":      {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"},
    "Documents":   {".pdf", ".docx", ".doc", ".txt", ".md", ".xlsx", ".xls", ".pptx", ".csv", ".odt", ".rtf"},
    "Music":       {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma"},
    "Archives":    {".zip", ".tar", ".gz", ".rar", ".7z", ".bz2", ".xz", ".tgz"},
    "Installers":  {".deb", ".rpm", ".sh", ".appimage", ".exe", ".msi", ".pkg"},
    "Screenshots": {".png", ".jpg", ".jpeg"},
}

PROJECT_MARKERS: dict = {
    "Python":  {"requirements.txt", "setup.py", "pyproject.toml", "setup.cfg"},
    "Node.js": {"package.json", "node_modules", "yarn.lock", "pnpm-lock.yaml"},
    "Git":     {".git"},
    "Rust":    {"Cargo.toml"},
    "Go":      {"go.mod"},
}


def analyze_issues(state: dict) -> dict:
    files = state["file_inventory"]
    dirs  = state["dir_inventory"]
    root  = state["root_dir"]
    cfg   = state.get("cleaner_config", {})

    large_threshold = cfg.get("large_file_threshold_mb", 100) * 1024 * 1024

    writer = get_stream_writer()
    writer({"type": "phase", "name": "Analyzing"})

    # Duplicates: group by MD5
    by_hash: dict = defaultdict(list)
    for f in files:
        if f["md5"]:
            by_hash[f["md5"]].append(f)
    duplicates = [group for group in by_hash.values() if len(group) > 1]
    writer({"type": "analysis_step", "step": "duplicates",
            "found": len(duplicates), "extra": f"{sum(len(g)-1 for g in duplicates)} redundant copies"})

    # Large files
    large_files = [f for f in files if f["size"] > large_threshold]
    writer({"type": "analysis_step", "step": "large files",
            "found": len(large_files), "extra": f">{cfg.get('large_file_threshold_mb', 100)} MB"})

    # Empty directories (exclude root)
    empty_dirs = [d["path"] for d in dirs if d["file_count"] == 0 and d["path"] != root]
    writer({"type": "analysis_step", "step": "empty dirs",
            "found": len(empty_dirs), "extra": "safe to remove"})

    # Project directories
    project_dirs: list = []
    seen: set = set()
    for d in dirs:
        dpath = d["path"]
        if not os.path.isdir(dpath) or dpath in seen:
            continue
        try:
            contents = set(os.listdir(dpath))
        except PermissionError:
            continue
        for lang, markers in PROJECT_MARKERS.items():
            if markers & contents:
                project_dirs.append({"path": dpath, "type": lang})
                seen.add(dpath)
                break
    writer({"type": "analysis_step", "step": "project dirs",
            "found": len(project_dirs), "extra": "will not be moved"})

    # Categorize files
    categorized: dict = defaultdict(list)
    for f in files:
        ext = f["extension"]
        placed = False
        # Screenshots: PNG/JPG with "screenshot" in the name (checked first)
        if ext in CATEGORIES["Screenshots"] and "screenshot" in f["name"].lower():
            categorized["Screenshots"].append(f)
            placed = True
        if not placed:
            for cat, exts in CATEGORIES.items():
                if cat == "Screenshots":
                    continue
                if ext in exts:
                    categorized[cat].append(f)
                    placed = True
                    break
        if not placed:
            categorized["Other"].append(f)

    writer({"type": "analysis_step", "step": "file categories",
            "found": len(categorized), "extra": str({k: len(v) for k, v in categorized.items()})})

    writer({"type": "phase_done", "name": "Analyzing"})

    msg = (f"Analysis: {len(duplicates)} duplicate groups | "
           f"{len(large_files)} large files | "
           f"{len(empty_dirs)} empty dirs | "
           f"{len(project_dirs)} projects")
    return {
        "duplicates":        duplicates,
        "large_files":       large_files,
        "empty_dirs":        empty_dirs,
        "project_dirs":      project_dirs,
        "categorized_files": dict(categorized),
        "messages":          [msg],
    }

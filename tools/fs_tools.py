import os
import shutil


def is_safe_path(path: str, root_dir: str) -> bool:
    """Return True only if path resolves to a location inside root_dir."""
    return os.path.realpath(path).startswith(os.path.realpath(root_dir))


def safe_move(src: str, dst: str, root_dir: str) -> str:
    if not is_safe_path(src, root_dir):
        raise ValueError(f"Source path is outside root_dir: {src}")
    if not is_safe_path(dst, root_dir):
        raise ValueError(f"Destination path is outside root_dir: {dst}")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src, dst)
    return f"Moved: {src} → {dst}"


def safe_rename(path: str, new_name: str, root_dir: str) -> str:
    if not is_safe_path(path, root_dir):
        raise ValueError(f"Path is outside root_dir: {path}")
    dst = os.path.join(os.path.dirname(path), new_name)
    if not is_safe_path(dst, root_dir):
        raise ValueError(f"Renamed destination is outside root_dir: {dst}")
    os.rename(path, dst)
    return f"Renamed: {path} → {dst}"


def compress_folder(folder: str, archive_path: str, root_dir: str) -> str:
    if not is_safe_path(folder, root_dir):
        raise ValueError(f"Folder is outside root_dir: {folder}")
    base = archive_path.removesuffix(".zip")
    shutil.make_archive(base, "zip", folder)
    return f"Compressed: {folder} → {archive_path}"


def delete_empty_dir(path: str, root_dir: str) -> str:
    if not is_safe_path(path, root_dir):
        raise ValueError(f"Path is outside root_dir: {path}")
    if os.listdir(path):
        raise ValueError(f"Directory is not empty, refusing to delete: {path}")
    os.rmdir(path)
    return f"Deleted empty directory: {path}"

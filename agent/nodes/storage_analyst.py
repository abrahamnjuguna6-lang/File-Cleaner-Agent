import time

from langgraph.config import get_stream_writer


def _fmt_bytes(n: int) -> str:
    """Format bytes as a human-readable string."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n //= 1024
    return f"{n:.1f} PB"


def storage_analysis(state: dict) -> dict:
    """Calculate storage waste metrics — no LLM needed, pure Python math."""
    writer = get_stream_writer()
    writer({"type": "phase", "name": "Storage Analysis"})

    files = state["file_inventory"]
    dirs  = state["dir_inventory"]
    cfg   = state.get("cleaner_config", {})

    stale_days   = cfg.get("stale_file_days", 365)
    stale_cutoff = time.time() - (stale_days * 24 * 3600)

    # Total disk usage of scanned files
    total_bytes = sum(f["size"] for f in files)
    writer({"type": "storage_step",
            "label": f"Total scanned: {_fmt_bytes(total_bytes)}"})

    # Duplicate waste: sum of every copy beyond the first in each group
    duplicate_waste = sum(
        sum(f["size"] for f in group[1:])
        for group in state["duplicates"]
    )
    writer({"type": "analysis_step", "step": "duplicate waste",
            "found": len(state["duplicates"]),
            "extra": f"{_fmt_bytes(duplicate_waste)} recoverable"})

    # Space consumed by large files
    large_file_bytes = sum(f["size"] for f in state["large_files"])
    writer({"type": "analysis_step", "step": "large files",
            "found": len(state["large_files"]),
            "extra": f"{_fmt_bytes(large_file_bytes)} total"})

    # Stale files (not modified in N days)
    stale_files = [f for f in files if f["modified_at"] < stale_cutoff]
    stale_bytes = sum(f["size"] for f in stale_files)
    writer({"type": "analysis_step", "step": f"stale files (>{stale_days}d)",
            "found": len(stale_files),
            "extra": f"{_fmt_bytes(stale_bytes)}"})

    # Top 10 files by size
    top_files = sorted(files, key=lambda f: f["size"], reverse=True)[:10]

    # Top 5 directories by total size
    top_dirs = sorted(dirs, key=lambda d: d["total_size"], reverse=True)[:5]

    stats = {
        "total_bytes":           total_bytes,
        "duplicate_waste_bytes": duplicate_waste,
        "large_file_bytes":      large_file_bytes,
        "stale_files_count":     len(stale_files),
        "stale_bytes":           stale_bytes,
        "stale_file_days":       stale_days,
        "top_files":             top_files,
        "top_dirs":              top_dirs,
    }

    writer({"type": "phase_done", "name": "Storage Analysis",
            "duplicate_waste_mb": duplicate_waste // (1024 * 1024),
            "stale_files":        len(stale_files)})

    msg = (f"Storage: {_fmt_bytes(total_bytes)} total | "
           f"{_fmt_bytes(duplicate_waste)} duplicate waste | "
           f"{len(stale_files)} stale files")
    return {"storage_stats": stats, "messages": [msg]}

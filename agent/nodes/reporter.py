from datetime import datetime


def _fmt_bytes(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n //= 1024
    return f"{n:.1f} PB"


def generate_report(state: dict) -> dict:
    now   = datetime.now().strftime("%Y-%m-%d %H:%M")
    mode  = "DRY RUN (no files changed)" if state["dry_run"] else "LIVE"
    stats = state.get("storage_stats", {})

    lines = [
        "=" * 60,
        "  FILE CLEANER — FINAL REPORT",
        "=" * 60,
        f"Date      : {now}",
        f"Root      : {state['root_dir']}",
        f"Mode      : {mode}",
        "",
        "SCAN SUMMARY",
        f"  Files scanned     : {len(state['file_inventory'])}",
        f"  Directories       : {len(state['dir_inventory'])}",
        f"  Ignored dirs      : {state.get('ignored_dirs_count', 0)}",
        f"  Ignored files     : {state.get('ignored_files_count', 0)}",
        f"  Duplicate groups  : {len(state['duplicates'])}",
        f"  Large files       : {len(state['large_files'])}",
        f"  Empty dirs found  : {len(state['empty_dirs'])}",
        f"  Project dirs      : {len(state['project_dirs'])}",
        "",
        "FILE CATEGORIES",
        *[f"  {cat:<14}: {len(files)} files"
          for cat, files in state["categorized_files"].items()],
    ]

    # Storage opportunity section (only if storage_stats populated)
    if stats:
        total    = stats.get("total_bytes", 0)
        waste    = stats.get("duplicate_waste_bytes", 0)
        stale_n  = stats.get("stale_files_count", 0)
        stale_b  = stats.get("stale_bytes", 0)
        stale_d  = stats.get("stale_file_days", 365)
        lines += [
            "",
            "STORAGE OPPORTUNITY",
            f"  Total scanned     : {_fmt_bytes(total)}",
            f"  Duplicate waste   : {_fmt_bytes(waste)} recoverable",
            f"  Large files       : {_fmt_bytes(stats.get('large_file_bytes', 0))}",
            f"  Stale (>{stale_d}d)   : {stale_n} files ({_fmt_bytes(stale_b)})",
        ]

        if stats.get("top_files"):
            lines += ["", "TOP 5 LARGEST FILES"]
            for f in stats["top_files"][:5]:
                lines.append(f"  {_fmt_bytes(f['size']):>10}  {f['path']}")

    lines += [
        "",
        f"ACTIONS TAKEN ({len(state['actions_taken'])})",
        *[f"  - {a}" for a in state["actions_taken"]],
    ]

    if state["errors"]:
        lines += [
            "",
            f"ERRORS ({len(state['errors'])})",
            *[f"  ! {e}" for e in state["errors"]],
        ]

    lines.append("=" * 60)
    summary = "\n".join(lines)
    print("\n" + summary)
    return {"summary": summary}

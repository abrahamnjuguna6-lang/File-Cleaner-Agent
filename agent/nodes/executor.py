from langgraph.config import get_stream_writer

from tools.fs_tools import safe_move, safe_rename, compress_folder, delete_empty_dir


def execute_actions(state: dict) -> dict:
    root    = state["root_dir"]
    dry_run = state["dry_run"]
    plan    = state["cleanup_plan"]
    results: list = []
    errors:  list = []

    writer = get_stream_writer()
    mode   = "DRY RUN" if dry_run else "LIVE"
    writer({"type": "phase", "name": f"Executing ({mode})"})

    total = len(plan)
    for i, action in enumerate(plan, 1):
        act = action["action"]
        src = action.get("src", "")
        dst = action.get("dst", "")

        writer({
            "type":   "exec_progress",
            "action": act,
            "src":    src,
            "index":  i,
            "total":  total,
        })

        if dry_run:
            results.append(
                f"[DRY RUN] Would {act}: {src}" + (f" → {dst}" if dst else "")
            )
            continue

        try:
            if act == "move":
                results.append(safe_move(src, dst, root))
            elif act == "rename":
                results.append(safe_rename(src, dst, root))
            elif act == "compress":
                results.append(compress_folder(src, dst, root))
            elif act == "delete_empty_dir":
                results.append(delete_empty_dir(src, root))
            elif act in ("suggest_archive", "skip"):
                results.append(f"Noted ({act}): {action['reason']} — {src}")
            else:
                results.append(f"Unknown action '{act}', skipped: {src}")
        except Exception as exc:
            errors.append(f"FAILED [{act}] {src}: {exc}")

    writer({"type": "phase_done", "name": "Executing",
            "completed": len(results), "errors": len(errors)})

    return {"actions_taken": results, "errors": errors}

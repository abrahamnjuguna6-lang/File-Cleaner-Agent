"""
File System Cleaner Agent
Usage:
  python main.py <directory>                      # dry-run (safe, no changes)
  python main.py <directory> --live               # execute changes for real
  python main.py <directory> --ignore logs media  # skip extra directories
  python main.py <directory> --max-depth 4        # limit scan depth
"""

import argparse
import dataclasses
import os
import sys

from dotenv import load_dotenv
from langgraph.types import Command
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
)

from agent.graph import build_graph
from config import CleanerConfig

load_dotenv()

console = Console()


# ---------------------------------------------------------------------------
# CLI argument parsing
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Intelligent file system cleaner powered by LangGraph + OpenRouter"
    )
    parser.add_argument(
        "root_dir",
        help="Directory to scan and clean (e.g. ~/Downloads)",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        default=False,
        help="Actually execute changes (default is dry-run — safe preview only)",
    )
    parser.add_argument(
        "--ignore",
        nargs="*",
        default=[],
        metavar="DIR",
        help="Extra directory names to skip during scanning (e.g. --ignore data logs media)",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=None,
        metavar="N",
        help="Maximum directory depth to scan (default: unlimited)",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Initial state construction
# ---------------------------------------------------------------------------

def build_initial_state(root_dir: str, dry_run: bool, cfg: CleanerConfig) -> dict:
    return {
        "root_dir":            root_dir,
        "dry_run":             dry_run,
        "cleaner_config":      cfg.to_dict(),
        "file_inventory":      [],
        "dir_inventory":       [],
        "ignored_dirs_count":  0,
        "ignored_files_count": 0,
        "duplicates":          [],
        "large_files":         [],
        "empty_dirs":          [],
        "project_dirs":        [],
        "categorized_files":   {},
        "storage_stats":       {},
        "cleanup_plan":        [],
        "plan_reasoning":      "",
        "user_approved":       False,
        "actions_taken":       [],
        "errors":              [],
        "summary":             "",
        "messages":            [],
    }


# ---------------------------------------------------------------------------
# Live event display
# ---------------------------------------------------------------------------

def _display_event(event: dict, progress: Progress, task_id) -> None:
    """Translate a streaming event from a graph node into terminal output."""
    if not isinstance(event, dict):
        return

    etype = event.get("type", "")

    if etype == "phase":
        progress.update(task_id, description=f"[bold blue]{event['name']}...")

    elif etype == "scan_progress":
        current = event.get("current_dir", "")[:55]
        progress.update(
            task_id,
            description=f"[blue]Scanning {current}",
        )

    elif etype == "analysis_step":
        extra = event.get("extra", "")
        extra_str = f"  [dim]{extra}[/dim]" if extra else ""
        console.print(
            f"  [green]✓[/green] {event['step']:<26} "
            f"[bold]{event['found']}[/bold] found{extra_str}"
        )

    elif etype == "storage_step":
        console.print(f"  [cyan]→[/cyan] {event['label']}")

    elif etype == "exec_progress":
        idx, total = event.get("index", 0), event.get("total", 1)
        progress.update(
            task_id,
            description=f"[yellow]{event['action'].upper()} ({idx}/{total})",
            completed=idx,
            total=total,
        )

    elif etype == "phase_done":
        name = event["name"]
        extras = ""
        if "total_files" in event:
            extras = f" [dim]— {event['total_files']} files, {event['total_dirs']} dirs[/dim]"
        elif "duplicate_waste_mb" in event:
            waste = event["duplicate_waste_mb"]
            stale = event.get("stale_files", 0)
            extras = f" [dim]— {waste} MB recoverable, {stale} stale files[/dim]"
        elif "completed" in event:
            errs = event.get("errors", 0)
            err_str = f", [red]{errs} errors[/red]" if errs else ""
            extras = f" [dim]— {event['completed']} actions{err_str}[/dim]"
        console.print(f"[bold green]✓ {name} complete[/bold green]{extras}")
        progress.update(task_id, description="[dim]waiting...[/dim]", total=None)


def _make_progress() -> Progress:
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        BarColumn(bar_width=28),
        TaskProgressColumn(),
        console=console,
        transient=False,
    )


def _stream_phase(graph, input_data: dict | Command, lg_config: dict,
                  progress: Progress, task_id) -> None:
    """Run one graph phase, displaying each streaming event live."""
    for event in graph.stream(input_data, config=lg_config, stream_mode="custom"):
        _display_event(event, progress, task_id)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    args    = parse_args()
    root_dir = os.path.realpath(os.path.expanduser(args.root_dir))

    if not os.path.isdir(root_dir):
        console.print(f"[red]Error:[/red] '{root_dir}' is not a directory.")
        sys.exit(1)

    # Load config from cleaner.json (if present), then apply CLI overrides
    cfg = CleanerConfig.from_file()
    if args.ignore:
        cfg.extra_ignore_dirs.extend(args.ignore)
    if args.max_depth is not None:
        cfg.max_scan_depth = args.max_depth

    dry_run = not args.live
    mode_label = (
        "[yellow]DRY RUN[/yellow] — no files will be changed"
        if dry_run
        else "[bold red]LIVE MODE[/bold red] — files will be moved/deleted"
    )

    console.print()
    console.print("[bold]File System Cleaner Agent[/bold]")
    console.print(f"  Root : {root_dir}")
    console.print(f"  Mode : {mode_label}")
    if cfg.extra_ignore_dirs:
        console.print(f"  Skip : {', '.join(cfg.extra_ignore_dirs)}")
    if cfg.max_scan_depth is not None:
        console.print(f"  Depth: max {cfg.max_scan_depth} levels")
    console.print()

    graph     = build_graph()
    lg_config = {"configurable": {"thread_id": "cleaner-session-1"}}

    # ------------------------------------------------------------------
    # Phase 1: scan → analyze → storage_analysis → generate_plan → confirm
    # graph.stream() pauses naturally when interrupt() is called
    # ------------------------------------------------------------------
    try:
        with _make_progress() as progress:
            task = progress.add_task("[blue]Starting...", total=None)
            _stream_phase(
                graph,
                build_initial_state(root_dir, dry_run, cfg),
                lg_config,
                progress,
                task,
            )
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted.[/yellow] No changes were made.")
        sys.exit(0)

    # Check whether the graph paused at human_confirm or ran to END
    snapshot = graph.get_state(lg_config)
    if not snapshot.next:
        return  # Graph finished without needing confirmation

    # ------------------------------------------------------------------
    # Human approval gate (outside Progress so input() works cleanly)
    # ------------------------------------------------------------------
    console.print()
    try:
        user_input = input("Type 'yes' to execute, anything else to cancel: ").strip().lower()
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/yellow]")
        sys.exit(0)

    approved = user_input in ("yes", "y")
    if not approved:
        console.print("\n[yellow]Cancelled.[/yellow] No changes were made.")
        return

    # ------------------------------------------------------------------
    # Phase 2: resume → execute_actions → generate_report
    # ------------------------------------------------------------------
    console.print()
    try:
        with _make_progress() as progress:
            task = progress.add_task("[yellow]Executing...", total=None)
            _stream_phase(
                graph,
                Command(resume={"approved": approved}),
                lg_config,
                progress,
                task,
            )
    except KeyboardInterrupt:
        console.print(
            "\n[red]Interrupted during execution![/red] "
            "Some changes may have already been applied."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()

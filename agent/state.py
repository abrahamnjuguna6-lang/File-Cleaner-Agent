from typing import Annotated
from typing_extensions import TypedDict
import operator


class AgentState(TypedDict):
    # Input
    root_dir: str
    dry_run: bool

    # Configuration dict (from CleanerConfig.to_dict — JSON-serializable)
    cleaner_config: dict

    # Scan results (scanner node)
    file_inventory: list[dict]
    dir_inventory: list[dict]
    ignored_dirs_count: int    # dirs pruned by FileFilter
    ignored_files_count: int   # files skipped by FileFilter

    # Analysis results (analyzer node)
    duplicates: list[dict]
    large_files: list[dict]
    empty_dirs: list[str]
    project_dirs: list[dict]
    categorized_files: dict

    # Storage stats (storage_analyst node)
    storage_stats: dict

    # Cleanup plan (planner node)
    cleanup_plan: list[dict]
    plan_reasoning: str

    # Human confirmation (confirmer node)
    user_approved: bool

    # Execution results — reducers accumulate across calls
    actions_taken: Annotated[list, operator.add]
    errors: Annotated[list, operator.add]

    # Final report
    summary: str
    messages: Annotated[list, operator.add]

import json
from typing import Literal

from langgraph.config import get_stream_writer
from pydantic import BaseModel

from utils.llm import get_llm


class CleanupAction(BaseModel):
    action: Literal["move", "rename", "compress", "delete_empty_dir", "suggest_archive", "skip"]
    src: str
    dst: str = ""
    reason: str


class CleanupPlan(BaseModel):
    reasoning: str
    actions: list[CleanupAction]


def _truncate(items: list, limit: int) -> str:
    return json.dumps(items[:limit], default=str, indent=2)


def generate_plan(state: dict) -> dict:
    writer = get_stream_writer()
    writer({"type": "phase", "name": "Planning"})

    cfg   = state.get("cleaner_config", {})
    limit = cfg.get("max_plan_items_per_section", 5)

    llm              = get_llm(cfg).with_structured_output(CleanupPlan)
    category_summary = {k: len(v) for k, v in state["categorized_files"].items()}

    prompt = f"""You are a Linux filesystem cleanup expert. Produce a concise cleanup plan.

Rules (must follow):
- Prefer moving files over deleting them.
- Only use delete_empty_dir for empty directories.
- Never move or delete project directories; use skip.
- Keep reasons short (one sentence max).

Root: {state["root_dir"]}

Duplicate groups ({len(state["duplicates"])} total, showing first {limit}):
{_truncate(state["duplicates"], limit)}

Large files ({len(state["large_files"])} total, showing first {limit}):
{_truncate(state["large_files"], limit)}

Empty dirs:
{json.dumps(state["empty_dirs"][:10], indent=2)}

Category counts:
{json.dumps(category_summary, indent=2)}

Project directories (do not touch):
{json.dumps([p["path"] for p in state["project_dirs"]], indent=2)}

Output a cleanup plan with a brief reasoning summary and one action per issue found.
"""

    result = llm.invoke(prompt)
    plan   = [a.model_dump() for a in result.actions]

    writer({"type": "phase_done", "name": "Planning",
            "actions_generated": len(plan)})

    msg = f"LLM generated {len(plan)} cleanup actions."
    return {
        "cleanup_plan":   plan,
        "plan_reasoning": result.reasoning,
        "messages":       [msg],
    }

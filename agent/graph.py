from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from agent.state import AgentState
from agent.nodes.scanner import scan_folder
from agent.nodes.analyzer import analyze_issues
from agent.nodes.storage_analyst import storage_analysis
from agent.nodes.planner import generate_plan
from agent.nodes.confirmer import human_confirm
from agent.nodes.executor import execute_actions
from agent.nodes.reporter import generate_report


def _route_after_confirm(state: AgentState) -> str:
    """Send approved runs to execution; cancelled runs straight to END."""
    return "execute_actions" if state["user_approved"] else END


def build_graph():
    builder = StateGraph(AgentState)

    builder.add_node("scan_folder",      scan_folder)
    builder.add_node("analyze_issues",   analyze_issues)
    builder.add_node("storage_analysis", storage_analysis)   # NEW: Phase 3
    builder.add_node("generate_plan",    generate_plan)
    builder.add_node("human_confirm",    human_confirm)
    builder.add_node("execute_actions",  execute_actions)
    builder.add_node("generate_report",  generate_report)

    # Linear pipeline: scan → analyze → storage stats → plan → confirm
    builder.add_edge(START,               "scan_folder")
    builder.add_edge("scan_folder",       "analyze_issues")
    builder.add_edge("analyze_issues",    "storage_analysis")  # NEW edge
    builder.add_edge("storage_analysis",  "generate_plan")
    builder.add_edge("generate_plan",     "human_confirm")

    # Branch: approved → execute → report; rejected → end immediately
    builder.add_conditional_edges(
        "human_confirm",
        _route_after_confirm,
        ["execute_actions", END],
    )
    builder.add_edge("execute_actions", "generate_report")
    builder.add_edge("generate_report", END)

    return builder.compile(checkpointer=MemorySaver())

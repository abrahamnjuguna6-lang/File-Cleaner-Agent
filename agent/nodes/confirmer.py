from langgraph.types import interrupt


def human_confirm(state: dict) -> dict:
    """Pause the graph and show the cleanup plan to the user for approval.

    LangGraph's interrupt() checkpoints state here. The caller catches GraphInterrupt,
    collects user input, then resumes with Command(resume={"approved": True/False}).
    """
    print("\n" + "=" * 60)
    print("  CLEANUP PLAN")
    print("=" * 60)
    print(f"\nStrategy: {state['plan_reasoning']}\n")
    print(f"Proposed actions ({len(state['cleanup_plan'])}):\n")

    for i, action in enumerate(state["cleanup_plan"], 1):
        tag = action["action"].upper()
        print(f"  {i:>3}. [{tag}] {action['src']}")
        if action.get("dst"):
            print(f"            → {action['dst']}")
        print(f"         Reason: {action['reason']}")

    print("\n" + "=" * 60)

    # Pause graph execution — control returns to main.py
    response = interrupt({
        "message": "Approve the plan above?",
        "plan": state["cleanup_plan"],
    })

    approved = str(response.get("approved", False)).lower() in ("true", "yes", "y", "1")
    return {"user_approved": approved}

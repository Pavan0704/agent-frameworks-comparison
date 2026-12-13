"""Adapter contract registry. Framework-backed execution is optional and isolated."""

FRAMEWORKS = {
    "langgraph": "LangGraph direct state-graph orchestration",
    "deepagents": "Deep Agents harness (built on LangGraph)",
    "crewai": "CrewAI role-based crew / flow",
    "autogen": "AutoGen AgentChat (archived; optional historical comparison)",
}

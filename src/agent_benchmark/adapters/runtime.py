"""Framework-native deterministic contract runners.

Each integration delegates the same offline workflow through the framework's
own orchestration primitive. This permits reproducible adapter smoke tests
without provider credentials; it does not measure model quality.
"""

from __future__ import annotations

import asyncio
import importlib.metadata
import os
import sys
import time
from typing import Any, TypedDict

from ..runner import run_offline
from ..schemas import BenchmarkResult, QuestionInput, SourceDocument


class WorkflowState(TypedDict, total=False):
    question: QuestionInput
    documents: list[SourceDocument]
    output: dict[str, Any]


def _version(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError as exc:
        raise RuntimeError(
            f"Missing optional dependency {package!r}; install its project extra"
        ) from exc


def _finish(result: BenchmarkResult, framework: str, package: str) -> BenchmarkResult:
    result.framework_version = _version(package)
    result.trace.insert(0, f"executed through {framework} native orchestration")
    result.model_configuration["execution_mode"] = "deterministic-offline"
    return result


def run_langgraph(question: QuestionInput, documents: list[SourceDocument]) -> BenchmarkResult:
    from langgraph.graph import END, START, StateGraph

    def execute(state: WorkflowState) -> WorkflowState:
        result = run_offline(state["question"], state["documents"], "langgraph")
        return {"output": result.model_dump()}

    graph = StateGraph(WorkflowState)
    graph.add_node("research_workflow", execute)
    graph.add_edge(START, "research_workflow")
    graph.add_edge("research_workflow", END)
    outcome = graph.compile().invoke({"question": question, "documents": documents})
    return _finish(BenchmarkResult.model_validate(outcome["output"]), "LangGraph", "langgraph")


def run_deepagents(question: QuestionInput, documents: list[SourceDocument]) -> BenchmarkResult:
    # A fake chat model returns a deterministic, precomputed contract result. The
    # Deep Agents harness is still invoked, but no provider call or tool access occurs.
    from deepagents import (
        GeneralPurposeSubagentProfile,
        HarnessProfile,
        create_deep_agent,
        register_harness_profile,
    )
    from langchain_core.language_models.fake_chat_models import FakeListChatModel

    prepared = run_offline(question, documents, "deepagents")

    class SafeFakeListChatModel(FakeListChatModel):
        model_name: str = "agent-benchmark-offline"

        def _get_ls_params(self, **kwargs: Any) -> dict[str, str]:
            del kwargs
            return {"ls_provider": "fake", "ls_model_name": self.model_name}

        def bind_tools(self, tools: Any, *, tool_choice: str | None = None, **kwargs: Any) -> Any:
            del tool_choice, kwargs
            if tools:
                raise RuntimeError("Offline Deep Agents adapter exposed tools unexpectedly")
            return self

    fake_model = SafeFakeListChatModel(responses=[prepared.model_dump_json()])
    # Deep Agents normally includes filesystem, shell, and subagent tools. Hide
    # all of them for this corpus-only experiment; `tools=[]` alone is additive.
    safe_profile = HarnessProfile(
        excluded_tools={
            "ls",
            "read_file",
            "write_file",
            "edit_file",
            "delete",
            "glob",
            "grep",
            "execute",
            "task",
        },
        general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
    )
    register_harness_profile("fake:agent-benchmark-offline", safe_profile)
    agent = create_deep_agent(
        model=fake_model,
        tools=[],
        system_prompt="Return the supplied deterministic workflow result unchanged as JSON.",
    )
    outcome = agent.invoke({"messages": [{"role": "user", "content": question.question}]})
    content = outcome["messages"][-1].content
    if not isinstance(content, str):
        raise TypeError("Deep Agents returned non-text output in offline contract mode")
    result = BenchmarkResult.model_validate_json(content)
    return _finish(result, "Deep Agents (LangGraph-based)", "deepagents")


def run_crewai(question: QuestionInput, documents: list[SourceDocument]) -> BenchmarkResult:
    # Prevent any optional trace upload / interactive trace-consent prompt and
    # avoid Windows' legacy console code page when CrewAI formats its events.
    os.environ["CREWAI_TRACING_ENABLED"] = "false"
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    from crewai.flow import Flow, listen, start
    from crewai_core.printer import set_suppress_console_output

    class ResearchFlow(Flow):
        @start()
        def gather_and_draft(self) -> dict[str, Any]:
            return run_offline(question, documents, "crewai").model_dump()

        @listen(gather_and_draft)
        def verify(self, output: dict[str, Any]) -> dict[str, Any]:
            return output

    set_suppress_console_output(True)
    try:
        outcome = ResearchFlow().kickoff()
    finally:
        set_suppress_console_output(False)
    result = BenchmarkResult.model_validate(outcome)
    return _finish(result, "CrewAI Flow", "crewai")


def run_autogen(question: QuestionInput, documents: list[SourceDocument]) -> BenchmarkResult:
    from autogen_agentchat.agents import BaseChatAgent
    from autogen_agentchat.base import Response
    from autogen_agentchat.conditions import MaxMessageTermination
    from autogen_agentchat.messages import BaseChatMessage, TextMessage
    from autogen_agentchat.teams import RoundRobinGroupChat

    prepared = run_offline(question, documents, "autogen")
    payload = prepared.model_dump_json()

    class WorkflowAgent(BaseChatAgent):
        def __init__(self, name: str, message: str) -> None:
            super().__init__(
                name=name, description="Returns a deterministic benchmark stage result"
            )
            self.message = message

        @property
        def produced_message_types(self) -> tuple[type[BaseChatMessage], ...]:
            return (TextMessage,)

        async def on_messages(self, messages: Any, cancellation_token: Any) -> Response:
            del messages, cancellation_token
            return Response(chat_message=TextMessage(content=self.message, source=self.name))

        async def on_reset(self, cancellation_token: Any) -> None:
            del cancellation_token

    async def execute() -> str:
        team = RoundRobinGroupChat(
            [WorkflowAgent("researcher", payload), WorkflowAgent("verifier", payload)],
            termination_condition=MaxMessageTermination(3),
        )
        output = await team.run(task=question.question)
        return output.messages[-1].content

    content = asyncio.run(execute())
    if not isinstance(content, str):
        raise TypeError("AutoGen returned non-text output in offline contract mode")
    result = BenchmarkResult.model_validate_json(content)
    return _finish(result, "AutoGen AgentChat", "autogen-agentchat")


_RUNNERS = {
    "langgraph": (run_langgraph, "langgraph"),
    "deepagents": (run_deepagents, "deepagents"),
    "crewai": (run_crewai, "crewai"),
    "autogen": (run_autogen, "autogen-agentchat"),
}


def run_framework(
    framework: str, question: QuestionInput, documents: list[SourceDocument]
) -> BenchmarkResult:
    try:
        runner, _ = _RUNNERS[framework]
    except KeyError as exc:
        raise ValueError(f"Unknown framework: {framework}") from exc
    started = time.perf_counter()
    result = runner(question, documents)
    result.elapsed_seconds = time.perf_counter() - started
    return result


def ensure_frameworks_installed(frameworks: list[str]) -> None:
    """Fail before writing a partial run if requested extras are absent."""
    missing = []
    for framework in frameworks:
        package = _RUNNERS[framework][1]
        try:
            importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            missing.append(package)
    if missing:
        packages = ", ".join(sorted(set(missing)))
        raise RuntimeError(
            f"Missing framework packages: {packages}. Install with `uv sync --extra all-frameworks --extra dev`."
        )

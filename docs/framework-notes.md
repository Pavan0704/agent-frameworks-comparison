# Framework notes

Checked 2026-12-11. Compatibility is selected conservatively for Python 3.11; resolve exact pins with `uv lock` before installing.

| Framework / package | Python compatibility checked | Version plan | Model support | Maintenance / limitations |
|---|---|---|---|---|
| LangGraph / `langgraph` | Python >=3.11 per PyPI | 1.3.2 pinned | Provider integrations are available; current adapter uses no model | Active; lower-level stateful orchestration |
| Deep Agents / `deepagents` | Python >=3.11 per PyPI | 0.7.48 pinned | Model-agnostic tool-calling models; adapter uses local fake model | Active beta harness built on LangGraph, so not an independent underlying runtime |
| AutoGen / `autogen-agentchat`, `autogen-ext` | Python >=3.10 per PyPI | 0.7.5 pinned as an optional extra | OpenAI extension available; current adapter uses custom model-free agents | Official repository archived Nov 20, 2026; no security fixes. Optional, isolated import path, historical use only. Do not use in production. |
| CrewAI / `crewai` | Python >=3.10,<3.14 per PyPI | 1.15.51 pinned | Multiple provider integrations; current adapter uses no model | Active; role-based crews and structured flows may add orchestration overhead |

## Sources checked

- LangGraph docs: https://langchain-ai.github.io/langgraph/ (accessed 2026-12-11)
- LangGraph graph API: https://langchain-ai.github.io/langgraph/reference/graphs/ (accessed 2026-12-11)
- LangGraph package metadata: https://pypi.org/project/langgraph/ (accessed 2026-12-11)
- Deep Agents package metadata: https://pypi.org/project/deepagents/ (accessed 2026-12-11)
- Deep Agents docs: https://docs.langchain.com/oss/python/deepagents/ (accessed 2026-12-11)
- Deep Agents `create_deep_agent` API, including built-in tool behavior: https://reference.langchain.com/python/deepagents/graph/create_deep_agent (accessed 2026-12-11)
- Deep Agents harness profiles: https://docs.langchain.com/oss/python/deepagents/profiles (accessed 2026-12-11)
- AutoGen repository and archive warning: https://github.com/microsoft/autogen (accessed 2026-12-11)
- AutoGen releases: https://github.com/microsoft/autogen/releases (accessed 2026-12-11)
- AutoGen AgentChat package: https://pypi.org/project/autogen-agentchat/ (accessed 2026-12-11)
- AutoGen extensions package: https://pypi.org/project/autogen-ext/ (accessed 2026-12-11)
- AutoGen custom agents: https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/custom-agents.html (accessed 2026-12-11)
- AutoGen teams: https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/teams.html (accessed 2026-12-11)
- CrewAI docs: https://docs.crewai.com/ (accessed 2026-12-11)
- CrewAI Flow quickstart: https://github.com/crewAIInc/crewAI/blob/main/docs/v1.15.2/en/quickstart.mdx (accessed 2026-12-11)
- CrewAI package metadata: https://pypi.org/project/crewai/ (accessed 2026-12-11)

## Plan and blockers

1. Completed: shared offline corpus, fixed questions, schemas, prompts, scoring, logging, and dry-run CLI.
2. Completed: native adapters for LangGraph, Deep Agents, CrewAI Flow, and optional AutoGen AgentChat.
3. Completed: adapter/citation tests and a 20-question × 4-framework deterministic offline run.
4. Remaining human task: score answer correctness and semantic citation support with `reports/scoring-rubric.md`; the generated review sheet is intentionally blank.

The repository was empty at inspection. AutoGen is isolated behind a pinned optional dependency group and should be installed only for historical comparison. The implemented benchmark uses no model API, so no provider credential is required. It does not report model accuracy, token use, or cost.

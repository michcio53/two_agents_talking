# TwoTalkingAgents

Small experiments with “two talking agents” using [LiteLLM](https://github.com/BerriAI/litellm). The repo currently contains three independent scripts:

- `agentic_conversation_v1`: minimal two-agent turn-taking
- `agentic_conversation_v2`: two agents + a moderator-style log + basic tool-calling (Hacker News top stories)
- `file_agent`: a single agent that can call file-related tools (create/read/find)

## Setup

### Requirements

- Python (recommended: 3.10+)
- An OpenAI-compatible API key (LiteLLM reads `OPENAI_API_KEY`)

### Install

```bash
cd /Users/michalsokol/Projects/Private/PythonNew/TwoTalkingAgents
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configure API key

All current entrypoints **overwrite** the environment variable with a placeholder:

- `src/two_talking_agents/agentic_conversation_v1/app.py`
- `src/two_talking_agents/agentic_conversation_v2/run_cli.py`
- `src/two_talking_agents/file_agent/file_agent.py`

Replace `"YOUR_OPENAI_API_KEY"` with your key, or remove those lines and set the env var yourself:

```bash
export OPENAI_API_KEY="..."
```

## Run

### V1: two agents taking turns

Runs a simple loop where Agent 1 and Agent 2 alternate messages until the stop phrase is produced.

```bash
python src/two_talking_agents/agentic_conversation_v1/app.py
```

Key files:

- `src/two_talking_agents/agentic_conversation_v1/app.py`: conversation loop using `litellm.completion`
- `src/two_talking_agents/agentic_conversation_v1/agent.py`: tiny `Agent` container (name/model/system prompt)

### V2: two agents + tool calling (Hacker News)

Runs a moderated debate where each agent can call tools (notably `fetch_top_stories`) and the conversation stops when the safe word is printed.

```bash
python src/two_talking_agents/agentic_conversation_v2/run_cli.py
```

What happens:

- `ConversationManager` stores messages and prints a simple log to stdout.
- Each `Agent.act(...)` calls the model with tool specs (`TOOL_SPECS`).
- If the model returns tool calls, the agent executes them via `ToolRunner`, publishes tool call + result to the conversation, then asks the model again with tool results included.

Key files:

- `src/two_talking_agents/agentic_conversation_v2/run_cli.py`: sets up prompts/agents and drives the rounds
- `src/two_talking_agents/agentic_conversation_v2/agent.py`: tool-call normalization + execution loop
- `src/two_talking_agents/agentic_conversation_v2/tool_runner.py`: tool implementations (`fetch_top_stories`, `add`)
- `src/two_talking_agents/agentic_conversation_v2/message.py`: message dataclass used by the manager

### File agent: create/read/find files through tools

This script prompts an agent to create a file using tool calls.

```bash
python src/two_talking_agents/file_agent/file_agent.py
```

Key file:

- `src/two_talking_agents/file_agent/file_agent.py`: tool schema + a loop that executes `create_file`, `read_file`, `find_file`

## Notes

- This repo is not packaged, so running them as shown above (by file path) is the simplest way.


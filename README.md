# Mini Paper Agent

A paper-reading AI agent built from scratch (no LangChain). Inspired by the [Claude Code teaching implementation](https://github.com/anthropics/claude-code), this agent can search arXiv, download papers, read specific sections, compare papers, and summarize research findings.

## Architecture

```
mini_paper_agent/
├── main.py                    # CLI entry point — wires everything together
│
├── core/                      # Agent infrastructure (framework-agnostic)
│   ├── agent.py               # PaperAgent: main while stop_reason=="tool_use" loop
│   ├── sub_agent.py           # SubAgent: WORK→IDLE→SHUTDOWN lifecycle, background thread
│   ├── tool.py                # Tool ABC + ToolSpec dataclass
│   ├── tool_registry.py       # ToolRegistry: register, LLM schema generation, dispatch
│   ├── skill.py               # SkillManager: two-layer skill loading (catalog + on-demand)
│   ├── message_bus.py         # MessageBus: JSONL-based inter-agent communication
│   └── prompt.py              # PromptBuilder: assembles system prompt from context
│
├── paper/                     # Paper domain logic
│   ├── models.py              # Paper dataclass (arxiv_id, title, authors, abstract, ...)
│   ├── index.py               # PaperIndex: persistent local metadata cache (JSON)
│   ├── arxiv_client.py        # arXiv API client (search, fetch by ID)
│   └── pdf_reader.py          # PDF download + text extraction + section splitting
│
├── tools/                     # Tool implementations (one class per tool)
│   ├── search_tools.py        # search_arxiv, search_index
│   ├── paper_tools.py         # download_paper, read_paper, list_papers
│   ├── analysis_tools.py      # compare_papers
│   ├── skill_tools.py         # load_skill, list_skills
│   └── system_tools.py        # task (spawn subagent), todo_write
│
├── skills/                    # Domain knowledge (loaded on demand)
│   ├── paper-reading/SKILL.md
│   ├── llm-reasoning/SKILL.md
│   └── nlp-foundations/SKILL.md
│
└── storage/                   # Persistent state
    ├── paper_index.json       # Paper metadata index
    └── .mailboxes/            # MessageBus inbox files
```

## Core Concepts

### Agent Loop

The main agent runs a `while` loop:

```
User Input → Agent Loop:
  1. Check MessageBus inbox (subagent results)
  2. Build system prompt (with skill catalog & loaded skills)
  3. Call LLM with tools
  4. If stop_reason != "tool_use" → return final answer
  5. Execute tool calls → append tool_results → repeat
```

### Tools

Each tool is a class inheriting from `Tool(ABC)` with:
- `spec` — the LLM function definition (name, description, JSON Schema, category)
- `execute(**kwargs) → str` — the actual implementation

Tools are registered in `ToolRegistry`, which generates LLM schemas and handles dispatch.

| Tool | Category | Description |
|------|----------|-------------|
| `search_arxiv` | search | Search arXiv, auto-add to PaperIndex |
| `search_index` | search | Search local paper cache |
| `download_paper` | paper | Download PDF + extract text |
| `read_paper` | paper | Read specific sections of a paper |
| `list_papers` | paper | List indexed/downloaded papers |
| `compare_papers` | analysis | Download & compare two papers |
| `load_skill` | system | Load a skill's full content |
| `list_skills` | system | List available skills |
| `task` | system | Spawn a sub-agent |
| `todo_write` | system | Track task progress |

### SubAgents

SubAgents run in background threads with scoped tools:

```
Lifecycle: WORK → (tool_use? repeat) → (stop? → IDLE) → (timeout? → SHUTDOWN)
```

- **Researcher**: search + paper tools (can spawn further subagents)
- **Analyst**: paper + analysis tools (no search, no task — prevents recursive spawning)
- Results flow back via `MessageBus` as "result" type messages
- Only the final summary is returned; the subagent's full message history is discarded

### Skills

Two-layer loading design:
- **Layer 1** (cheap): Skill names + descriptions injected into system prompt (~50 tokens each)
- **Layer 2** (on-demand): Full SKILL.md content loaded via `load_skill` tool (~2000 tokens each)

### Communication

Subagents communicate with the main agent through `MessageBus`:
- Each agent has a `{name}.jsonl` inbox file
- Messages are appended atomically (one JSON line per message)
- `read_inbox()` is a destructive read (returns all messages, deletes file)
- Message types: `message`, `result`, `shutdown_request`, `shutdown_response`

## Setup

### 1. Create conda environment

```bash
conda create -n mini_paper_agent python=3.12 -y
conda activate mini_paper_agent
pip install anthropic arxiv pypdf2 pyyaml python-dotenv
```

### 2. Set environment variables

```bash
export ANTHROPIC_API_KEY="your-api-key"
export ANTHROPIC_MODEL="claude-sonnet-4-6"      # optional, default
export ANTHROPIC_BASE_URL="..."                  # optional, for custom endpoints
```

Alternatively, copy `.env.example` to `.env` and fill in your key.

### 3. Run

```bash
python main.py
```

## Usage Examples

```
>> Find 3 recent papers about chain-of-thought reasoning in LLMs
>> Summarize these papers, focusing on their methodology
>> Compare paper 2301.12345 and 2302.67890 on methodology
>> Explain the approach used in paper 2301.12345
```

## Design Principles

- **No framework dependency**: Only uses `anthropic` SDK for LLM calls and `arxiv` for paper search
- **OOP**: Each component is a class in its own file — no monolithic scripts
- **Extensible**: Add a new tool by subclassing `Tool` and registering it
- **Scoped subagents**: Each subagent role gets a filtered tool set to prevent unwanted operations

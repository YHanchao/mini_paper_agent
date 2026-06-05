#!/usr/bin/env python3
"""Paper-Reading Agent - A Claude Code-inspired agent for academic paper analysis."""

import os
import sys
from pathlib import Path

from anthropic import Anthropic

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

# Core
from core.agent import PaperAgent
from core.tool_registry import ToolRegistry
from core.skill import SkillManager
from core.message_bus import MessageBus
from core.prompt import PromptBuilder
from core.sub_agent import SubAgent, SubAgentConfig

# Paper method
from paper.index import PaperIndex
from paper.arxiv_client import ArxivClient
from paper.pdf_reader import PdfReader

# Tools
from tools.search_tools import SearchArxivTool, SearchIndexTool
from tools.paper_tools import DownloadPaperTool, ReadPaperTool, ListPapersTool
from tools.analysis_tools import ComparePapersTool
from tools.skill_tools import LoadSkillTool, ListSkillsTool
from tools.system_tools import TaskTool, TodoWriteTool
from tools.file_tools import ReadFileTool, WriteFileTool, BashTool

# Others
import config

# Paths
STORAGE_DIR = PROJECT_ROOT / "storage"
SKILLS_DIR = PROJECT_ROOT / "skills"


def create_subagent_factory(client, model, message_bus, parent_registry):
    """Factory function for creating SubAgents from SubAgentConfig."""
    def factory(config: SubAgentConfig) -> SubAgent:
        return SubAgent(
            config=config,
            client=client,
            model=model,
            message_bus=message_bus,
            parent_registry=parent_registry,
        )
    return factory


def main():
    # Validate config
    api_key = config.API_KEY
    if not api_key:
        print("Error: ANTHROPIC_API_KEY not set. Add it to .env or export it.")
        sys.exit(1)

    model_id = config.MODEL_ID
    base_url = config.BASE_URL

    # Init anthropic client
    client_kwargs = {"api_key": api_key}
    if base_url:
        client_kwargs["base_url"] = base_url
    client = Anthropic(**client_kwargs)

    paper_index = PaperIndex(STORAGE_DIR / "paper_index.json", STORAGE_DIR / "papers")
    message_bus = MessageBus(STORAGE_DIR / ".mailboxes")
    skill_manager = SkillManager(SKILLS_DIR)
    arxiv_client = ArxivClient()
    pdf_reader = PdfReader(STORAGE_DIR / "papers")

    # Subagent role configs
    role_configs = {
        "researcher": {
            "system_prompt": (
                "You are a research sub-agent. Your job is to search for papers, "
                "download them, and gather information. You have access to search "
                "and paper management tools. Work efficiently and return a concise "
                "summary of what you found."
            ),
            "categories": ["search", "paper", "system"],
        },
        "analyst": {
            "system_prompt": (
                "You are a paper analysis sub-agent. Your job is to read downloaded "
                "papers and produce structured analysis. Read the relevant sections, "
                "identify key contributions, methodologies, and results. Return a "
                "well-organized summary with clear headings."
            ),
            "categories": ["paper", "analysis"],
        },
    }

    # Build tool registry
    registry = ToolRegistry()
    registry.register_all([
        SearchArxivTool(arxiv_client, paper_index),
        SearchIndexTool(paper_index),
        DownloadPaperTool(pdf_reader, paper_index),
        ReadPaperTool(pdf_reader, paper_index),
        ListPapersTool(paper_index),
        ComparePapersTool(pdf_reader, paper_index),
        LoadSkillTool(skill_manager),
        ListSkillsTool(skill_manager),
        TodoWriteTool(),
        ReadFileTool(PROJECT_ROOT),
        WriteFileTool(PROJECT_ROOT),
        BashTool(PROJECT_ROOT),
    ])

    # TaskTool is registered after subagent factory is ready
    subagent_factory = create_subagent_factory(client, model_id, message_bus, registry)
    registry.register(TaskTool(subagent_factory, message_bus, role_configs))

    # Prompt builder
    prompt_builder = PromptBuilder()

    # Create agent
    agent = PaperAgent(
        client=client,
        model=model_id,
        registry=registry,
        skill_manager=skill_manager,
        prompt_builder=prompt_builder,
        message_bus=message_bus,
        paper_index=paper_index,
        max_tokens=8000,
    )

    # Print welcome
    print(f"\033[1;36m{'='*60}\033[0m")
    print(f"\033[1;36m  Paper-Reading Agent\033[0m")
    print(f"\033[90m  Model: {model_id}\033[0m")
    print(f"\033[90m  Papers indexed: {len(paper_index.papers)}\033[0m")
    print(f"\033[90m  Skills available: {len(skill_manager.registry)}\033[0m")
    print(f"\033[1;36m{'='*60}\033[0m")
    print("\033[90m  Type your question or 'quit' to exit.\033[0m\n")

    # REPL loop
    try:
        while True:
            try:
                user_input = input("\033[36m>> \033[0m").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "q"):
                print("Goodbye!")
                break

            print("\033[90mThinking...\033[0m\n")
            try:
                result = agent.run(user_input)
                print(result)
                print()
            except Exception as e:
                print(f"\033[31mError: {e}\033[0m\n")

    except KeyboardInterrupt:
        print("\nGoodbye!")


if __name__ == "__main__":
    main()

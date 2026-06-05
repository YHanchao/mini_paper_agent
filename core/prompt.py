from datetime import datetime


class PromptBuilder:
    """Assembles the system prompt from context-sensitive sections.

    Pattern from s10 system_prompt: the prompt is built fresh each turn
    based on current state (active skills, indexed papers, etc.).
    """

    SYSTEM_PROMPT = """You are a paper-reading research assistant. You help users discover,
read, analyze, and compare academic papers from arXiv.

## Your capabilities

You have access to tools for:
- Searching arXiv for papers
- Downloading and reading paper PDFs
- Comparing papers across different dimensions
- Spawning sub-agents for parallel analysis tasks
- Loading domain-specific skills for deeper understanding

## How to work

1. When asked to find papers, use search_arxiv to discover them, then present the results clearly.
2. When asked to summarize papers, plan your approach: download them, read the key sections, then compose a structured summary. For multiple papers, consider spawning sub-agents to work in parallel.
3. When comparing papers, ensure both are downloaded first, then analyze them side by side.
4. Use load_skill when you need domain expertise (e.g., load "llm-reasoning" when analyzing reasoning papers).
5. Use todo_write to track your progress on multi-step tasks.

## Important rules

- Always verify a paper is downloaded before trying to read it.
- When searching, be specific with your queries to get the most relevant results.
- Present findings in clear, structured formats (headings, bullet points).
- Cite papers by their arxiv ID and title.
"""

    @staticmethod
    def build(
        skill_catalog: str = "",
        loaded_skills: str = "",
        paper_count: int = 0,
    ) -> str:
        sections = [PromptBuilder.SYSTEM_PROMPT]

        if loaded_skills:
            sections.append(loaded_skills)

        if skill_catalog:
            sections.append(skill_catalog)
            sections.append("Use load_skill to load a skill's full content when needed.")

        sections.append(
            f"<status>Current time: {datetime.now().isoformat()}. "
            f"Papers in local index: {paper_count}.</status>"
        )

        return "\n\n".join(sections)

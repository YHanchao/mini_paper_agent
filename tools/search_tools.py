from core.tool import Tool, ToolSpec
from paper.arxiv_client import ArxivClient
from paper.index import PaperIndex


class SearchArxivTool(Tool):
    """Search arXiv for papers matching a query. Auto-adds results to PaperIndex."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="search_arxiv",
            description=(
                "Search arXiv for academic papers. "
                "Returns id, title, authors, abstract, categories for each result. "
                "Results are automatically added to your local paper index."
            ),
            category="search",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "Search query. Supports field prefixes:\n"
                            "- au:NAME to search by author (e.g. 'au:Geoffrey_Hinton')\n"
                            "- ti:WORDS to search in titles (e.g. 'ti:transformer')\n"
                            "- abs:WORDS to search in abstracts (e.g. 'abs:reinforcement learning')\n"
                            "- cat:CATEGORY to filter by category (e.g. 'cat:stat.ML' for ML stats, 'cat:cs.AI' for AI)\n"
                            "- all:WORDS for full-text search\n"
                            "- AND/OR to combine terms (e.g. 'au:Bengio AND ti:deep learning')\n"
                            "When user asks about a specific author, ALWAYS use au: prefix. "
                            "When user asks about a specific field/category, use cat: prefix. "
                            "When user asks for 'latest' papers, set sort_by='submittedDate'."
                        ),
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results (default: 5, max: 50)",
                    },
                    "sort_by": {
                        "type": "string",
                        "enum": ["relevance", "submittedDate"],
                        "description": "Sort order: 'relevance' or 'submittedDate' (newest first)",
                    },
                },
                "required": ["query"],
            },
        )

    def __init__(self, arxiv_client: ArxivClient, index: PaperIndex):
        self.client = arxiv_client
        self.index = index

    def execute(self, query: str, max_results: int = 5,
                sort_by: str = "relevance") -> str:
        papers = self.client.search(query, max_results, sort_by)
        for p in papers:
            self.index.add(p)

        if not papers:
            return "No papers found for this query. Try different keywords."

        lines = [f"Found {len(papers)} papers:\n"]
        for i, p in enumerate(papers, 1):
            authors = ", ".join(p.authors[:3])
            if len(p.authors) > 3:
                authors += f" et al. ({len(p.authors)} total)"
            lines.append(
                f"[{i}] {p.title}\n"
                f"    arxiv_id: {p.arxiv_id}  |  Published: {p.published[:10]}\n"
                f"    Authors: {authors}\n"
                f"    Categories: {', '.join(p.categories)}\n"
                f"    Abstract: {p.abstract[:400]}...\n"
            )
        return "\n".join(lines)


class SearchIndexTool(Tool):
    """Search the local paper index without network calls."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="search_index",
            description="Search your local paper index for previously discovered papers. Does not use the network.",
            category="search",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Keyword to search in titles, abstracts, authors, and categories",
                    },
                },
                "required": ["query"],
            },
        )

    def __init__(self, index: PaperIndex):
        self.index = index

    def execute(self, query: str) -> str:
        results = self.index.search(query)
        if not results:
            return (
                f"No papers matching '{query}' found in local index.\n"
                "Use search_arxiv to discover new papers."
            )
        lines = [f"Found {len(results)} papers in local index:\n"]
        for p in results:
            status = "[downloaded]" if p.is_downloaded else "[metadata only]"
            lines.append(f"  {p.arxiv_id}: {p.title[:80]} {status}")
        return "\n".join(lines)

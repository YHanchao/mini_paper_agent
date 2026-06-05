from pathlib import Path

from core.tool import Tool, ToolSpec
from paper.index import PaperIndex
from paper.pdf_reader import PdfReader


class ComparePapersTool(Tool):
    """Download and extract two papers for side-by-side comparison."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="compare_papers",
            description="Download (if needed) and extract two papers for detailed comparison. Returns both texts for LLM analysis.",
            category="analysis",
            input_schema={
                "type": "object",
                "properties": {
                    "paper_a": {
                        "type": "string",
                        "description": "arXiv ID of the first paper",
                    },
                    "paper_b": {
                        "type": "string",
                        "description": "arXiv ID of the second paper",
                    },
                    "aspect": {
                        "type": "string",
                        "enum": ["methodology", "results", "contributions", "all"],
                        "description": "Which dimension to compare. 'all' returns full text of both papers.",
                    },
                    "max_chars_per_paper": {
                        "type": "integer",
                        "description": "Max characters per paper (default: 5000)",
                    },
                },
                "required": ["paper_a", "paper_b"],
            },
        )

    def __init__(self, reader: PdfReader, index: PaperIndex):
        self.reader = reader
        self.index = index

    def execute(self, paper_a: str, paper_b: str, aspect: str = "all",
                max_chars_per_paper: int = 6000) -> str:
        texts = {}
        for pid in (paper_a, paper_b):
            paper = self.index.get(pid)
            if not paper:
                return f"Paper '{pid}' not found. Use search_arxiv to find it first."
            if not paper.is_downloaded:
                try:
                    self.reader.download_and_extract(paper)
                    self.index.mark_downloaded(
                        pid,
                        paper.pdf_path or "",
                        paper.extracted_text_path or "",
                    )
                except Exception as e:
                    return f"Failed to download '{pid}': {e}"

            section_map = {
                "methodology": ["methodology", "method", "approach", "proposed method", "model"],
                "results": ["experiments", "results", "evaluation", "experimental"],
                "contributions": ["introduction", "abstract", "contributions", "conclusion"],
            }
            sections = section_map.get(aspect)
            text = self.reader.get_section(pid, sections, max_chars_per_paper)
            texts[pid] = text or f"[No text extracted for {pid}]"

        return (
            f"## Paper A ({paper_a})\n{texts[paper_a]}\n\n"
            f"---\n\n"
            f"## Paper B ({paper_b})\n{texts[paper_b]}\n\n"
            f"---\n"
            f"Comparison aspect: {aspect}. Analyze the differences above."
        )

from core.tool import Tool, ToolSpec
from paper.index import PaperIndex
from paper.pdf_reader import PdfReader


class DownloadPaperTool(Tool):
    """Download a paper PDF and extract its text."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="download_paper",
            description="Download a paper PDF from arXiv and extract its text content for analysis.",
            category="paper",
            input_schema={
                "type": "object",
                "properties": {
                    "arxiv_id": {
                        "type": "string",
                        "description": "arXiv ID (e.g., '2301.12345')",
                    },
                },
                "required": ["arxiv_id"],
            },
        )

    def __init__(self, reader: PdfReader, index: PaperIndex):
        self.reader = reader
        self.index = index

    def execute(self, arxiv_id: str) -> str:
        paper = self.index.get(arxiv_id)
        if not paper:
            return f"Paper '{arxiv_id}' not found in index. Use search_arxiv first to discover it."
        if paper.is_downloaded and paper.extracted_text_path:
            import os
            size = 0
            if paper.extracted_text_path and os.path.exists(paper.extracted_text_path):
                size = os.path.getsize(paper.extracted_text_path)
            return f"Already downloaded: \"{paper.title}\"\nExtracted text size: {size:,} chars. Use read_paper to read specific sections."
        try:
            text = self.reader.download_and_extract(paper)
            self.index.mark_downloaded(
                arxiv_id,
                paper.pdf_path or "",
                paper.extracted_text_path or "",
            )
            return (
                f"Downloaded: \"{paper.title}\"\n"
                f"Extracted {len(text):,} characters of text.\n"
                "Use read_paper with sections to read specific parts."
            )
        except Exception as e:
            return f"Download failed: {e}"


class ReadPaperTool(Tool):
    """Read sections of a downloaded paper."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="read_paper",
            description="Read specific sections of a downloaded paper. Use section names like: abstract, introduction, related work, methodology, method, approach, experiments, results, evaluation, discussion, conclusion.",
            category="paper",
            input_schema={
                "type": "object",
                "properties": {
                    "arxiv_id": {
                        "type": "string",
                        "description": "arXiv ID of the paper to read",
                    },
                    "sections": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Sections to read, e.g. ['abstract', 'methodology', 'experiments']. If omitted, returns the beginning of the paper.",
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "Max characters to return (default: 8000)",
                    },
                },
                "required": ["arxiv_id"],
            },
        )

    def __init__(self, reader: PdfReader, index: PaperIndex):
        self.reader = reader
        self.index = index

    def execute(self, arxiv_id: str, sections: list[str] | None = None,
                max_chars: int = 8000) -> str:
        paper = self.index.get(arxiv_id)
        if not paper:
            return f"Paper '{arxiv_id}' not found in index. Use search_arxiv first."
        if not paper.is_downloaded:
            return f"Paper '{arxiv_id}' is not yet downloaded. Use download_paper first."

        text = self.reader.get_section(arxiv_id, sections, max_chars)
        if text is None:
            return f"Extracted text not found for '{arxiv_id}'. Re-download with download_paper."

        header = f"--- {paper.title} ---\n"
        if sections:
            header += f"Sections requested: {', '.join(sections)}\n"
        header += f"Showing up to {max_chars:,} chars:\n\n"
        return header + text


class ListPapersTool(Tool):
    """List papers in the local index."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="list_papers",
            description="List papers in your local index, optionally filtering to only downloaded ones.",
            category="paper",
            input_schema={
                "type": "object",
                "properties": {
                    "downloaded_only": {
                        "type": "boolean",
                        "description": "Only show papers whose PDF has been downloaded",
                    },
                },
                "required": [],
            },
        )

    def __init__(self, index: PaperIndex):
        self.index = index

    def execute(self, downloaded_only: bool = False) -> str:
        papers = self.index.list_downloaded() if downloaded_only else self.index.list_all()
        if not papers:
            return "No papers in index. Use search_arxiv to discover papers."
        status = "downloaded" if downloaded_only else "total"
        lines = [f"{len(papers)} papers ({status}):\n"]
        for p in papers:
            dl = " [downloaded]" if p.is_downloaded else ""
            lines.append(f"  {p.arxiv_id}: {p.title[:80]}{dl}")
        return "\n".join(lines)

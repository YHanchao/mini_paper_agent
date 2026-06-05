import re
from pathlib import Path

import arxiv
from PyPDF2 import PdfReader as PyPdfReader

from paper.models import Paper


class PdfReader:
    """Downloads PDFs from arXiv and extracts text."""

    def __init__(self, papers_dir: Path):
        self.papers_dir = Path(papers_dir)
        self.papers_dir.mkdir(parents=True, exist_ok=True)

    def download_and_extract(self, paper: Paper) -> str:
        """Download PDF and extract text. Caches results on disk."""
        pdf_path = self.papers_dir / f"{paper.arxiv_id}.pdf"
        txt_path = self.papers_dir / f"{paper.arxiv_id}.txt"

        if txt_path.exists():
            paper.pdf_path = str(pdf_path)
            paper.extracted_text_path = str(txt_path)
            paper.is_downloaded = True
            return txt_path.read_text()

        # Download
        pdf_path = self._download(paper.arxiv_id, pdf_path)
        paper.pdf_path = str(pdf_path)

        # Extract
        text = self._extract_text(pdf_path)
        txt_path.write_text(text)
        paper.extracted_text_path = str(txt_path)
        paper.is_downloaded = True

        return text

    def _download(self, arxiv_id: str, dest: Path) -> Path:
        if dest.exists():
            return dest
        try:
            client = arxiv.Client()
            search = arxiv.Search(id_list=[arxiv_id])
            paper = next(client.results(search))
            paper.download_pdf(dirpath=str(self.papers_dir), filename=f"{arxiv_id}.pdf")
            return dest
        except Exception as e:
            raise RuntimeError(f"Failed to download {arxiv_id}: {e}")

    def _extract_text(self, pdf_path: Path) -> str:
        reader = PyPdfReader(str(pdf_path))
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n\n".join(text_parts)

    @staticmethod
    def extract_sections(full_text: str, sections: list[str] | None = None) -> str:
        """Extract specific sections from paper text by header matching.

        Splits on common academic paper section headers and returns
        matched content. Falls back to the beginning of the text for
        introduction if no headers match.
        """
        if not sections:
            return full_text

        # Build alternation of section names
        section_pattern = (
            r"(?:^|\n)"
            r"(?:\d+\.?\s+)?"
            r"(?:" + "|".join(re.escape(s) for s in sections) + r")"
            r"\s*\n"
        )

        parts = re.split(section_pattern, full_text, flags=re.IGNORECASE)
        if len(parts) <= 1:
            # No headers found, return beginning
            return full_text[:6000]

        result = []
        for i, part in enumerate(parts):
            if i > 0:
                result.append(f"[Section {i}]\n{part[:4000]}")
        return "\n\n".join(result) if result else full_text[:6000]

    def get_section(self, arxiv_id: str, sections: list[str] | None = None,
                    max_chars: int = 8000) -> str | None:
        txt_path = self.papers_dir / f"{arxiv_id}.txt"
        if not txt_path.exists():
            return None
        text = txt_path.read_text()
        filtered = self.extract_sections(text, sections)
        return filtered[:max_chars]

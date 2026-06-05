import json
from dataclasses import asdict
from pathlib import Path

from paper.models import Paper


class PaperIndex:
    """Persistent local cache of paper metadata. JSON-based (s12 Task pattern)."""

    def __init__(self, index_path: Path, papers_dir: Path):
        self.index_path = Path(index_path)
        self.papers_dir = Path(papers_dir)
        self.papers_dir.mkdir(parents=True, exist_ok=True)
        self.papers: dict[str, Paper] = {}
        self._load()

    def _load(self) -> None:
        if self.index_path.exists():
            try:
                data = json.loads(self.index_path.read_text())
                for k, v in data.items():
                    self.papers[k] = Paper(**v)
            except (json.JSONDecodeError, TypeError):
                pass

    def save(self) -> None:
        self.index_path.write_text(json.dumps(
            {k: asdict(v) for k, v in self.papers.items()},
            indent=2, ensure_ascii=False, default=str,
        ))

    def add(self, paper: Paper) -> None:
        if paper.arxiv_id in self.papers:
            existing = self.papers[paper.arxiv_id]
            # Preserve download state if already downloaded
            if existing.is_downloaded:
                paper.is_downloaded = True
                paper.pdf_path = existing.pdf_path
                paper.extracted_text_path = existing.extracted_text_path
        self.papers[paper.arxiv_id] = paper
        self.save()

    def get(self, arxiv_id: str) -> Paper | None:
        return self.papers.get(arxiv_id)

    def search(self, query: str) -> list[Paper]:
        q = query.lower()
        results = []
        for p in self.papers.values():
            if q in p.title.lower() or q in p.abstract.lower():
                results.append(p)
            elif any(q in a.lower() for a in p.authors):
                results.append(p)
            elif any(q in c.lower() for c in p.categories):
                results.append(p)
        return results

    def list_all(self) -> list[Paper]:
        return list(self.papers.values())

    def list_downloaded(self) -> list[Paper]:
        return [p for p in self.papers.values() if p.is_downloaded]

    def mark_downloaded(self, arxiv_id: str, pdf_path: str, extracted_text_path: str) -> None:
        paper = self.papers.get(arxiv_id)
        if paper:
            paper.is_downloaded = True
            paper.pdf_path = pdf_path
            paper.extracted_text_path = extracted_text_path
            self.save()

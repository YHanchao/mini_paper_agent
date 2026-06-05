import sys
import time
from pathlib import Path

# Allow running this file standalone for debugging
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import arxiv

from paper.models import Paper

# Override the library's default User-Agent — arXiv rate-limits the
# generic "arxiv.py/x.y.z" string aggressively. A unique identifier
# (with a real contact) is required by arXiv's API Terms of Use:
#   https://arxiv.org/help/api/tou
arxiv._USER_AGENT = "mini_paper_agent/1.0 (mailto:your_email@example.com)"


def _make_client() -> arxiv.Client:
    """Create an arXiv client configured for polite API usage."""
    return arxiv.Client(
        page_size=10,
        delay_seconds=10,   # arXiv asks for ≤1 req every 3s; be extra polite
        num_retries=3,
    )


class ArxivClient:
    """Thin wrapper around the arxiv Python library with retry on rate limits."""

    @staticmethod
    def search(query: str, max_results: int = 5,
               sort_by: str = "relevance") -> list[Paper]:
        sort = arxiv.SortCriterion.SubmittedDate
        if sort_by == "relevance":
            sort = arxiv.SortCriterion.Relevance

        max_results = min(max_results, 50)
        for attempt in range(3):
            try:
                client = _make_client()
                search = arxiv.Search(
                    query=query,
                    max_results=max_results,
                    sort_by=sort,
                )
                papers = []
                for result in client.results(search):
                    papers.append(Paper(
                        arxiv_id=result.get_short_id(),
                        title=result.title,
                        authors=[a.name for a in result.authors],
                        abstract=result.summary.replace("\n", " "),
                        categories=list(result.categories),
                        published=result.published.isoformat() if result.published else "",
                        pdf_url=result.pdf_url,
                    ))
                return papers
            except Exception:
                if attempt < 2:
                    time.sleep(3 * (attempt + 1))
                else:
                    raise RuntimeError(
                        "arXiv API is rate-limiting requests. "
                        "Please wait a moment and try again."
                    )

    @staticmethod
    def get_paper_by_id(arxiv_id: str) -> Paper | None:
        for attempt in range(2):
            try:
                client = _make_client()
                search = arxiv.Search(id_list=[arxiv_id])
                result = next(client.results(search))
                return Paper(
                    arxiv_id=result.get_short_id(),
                    title=result.title,
                    authors=[a.name for a in result.authors],
                    abstract=result.summary.replace("\n", " "),
                    categories=list(result.categories),
                    published=result.published.isoformat() if result.published else "",
                    pdf_url=result.pdf_url,
                )
            except Exception:
                if attempt < 1:
                    time.sleep(3)
        return None


if __name__ == "__main__":
    client = ArxivClient()

    tests = [
        ("普通关键词", "deep learning", 3, "relevance"),
        ("作者搜索", "au:Geoffrey_Hinton", 3, "submittedDate"),
        ("分类搜索", "cat:stat.ML", 3, "submittedDate"),
        ("组合搜索", "au:Bengio AND ti:deep", 3, "relevance"),
    ]

    for desc, query, n, sort in tests:
        print(f"\n=== {desc}: query={query!r}, max_results={n}, sort_by={sort} ===")
        try:
            papers = client.search(query, max_results=n, sort_by=sort)
            if not papers:
                print("  (no results)")
            for i, p in enumerate(papers, 1):
                print(f"  [{i}] {p.title}")
                print(f"      id={p.arxiv_id}  date={p.published[:10]}")
                print(f"      authors={p.authors[:3]}...")
                print(f"      categories={p.categories}")
                print(f"      abstract={p.abstract[:120]}...")
        except Exception as e:
            print(f"  ERROR: {e}")

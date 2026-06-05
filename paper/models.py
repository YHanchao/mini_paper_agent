from dataclasses import dataclass, field, asdict


@dataclass
class Paper:
    arxiv_id: str
    title: str
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    categories: list[str] = field(default_factory=list)
    published: str = ""
    pdf_url: str = ""
    pdf_path: str | None = None
    extracted_text_path: str | None = None
    is_downloaded: bool = False

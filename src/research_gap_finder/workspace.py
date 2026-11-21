"""Workspace manager for topics/<slug>/ directories, fetched corpora, and reports."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .models import Paper, TopicConfig
from .parsers import parse_local_file
from .parsers.sections import split_academic_sections
from .reporting.templates import render_validation_notes_template
from .sources.base import deduplicate_papers

SUPPORTED_LOCAL_EXTENSIONS = {".pdf", ".txt", ".md", ".bib", ".json"}


def slugify_topic(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    if not slug:
        raise ValueError(f"Cannot build a valid topic slug from '{name}'")
    return slug


class Workspace:
    """Manages structured topic folders, local/fetched papers, and report outputs."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = Path(root).resolve() if root else Path.cwd().resolve()
        self.topics_dir = self.root / "topics"
        self.comparisons_dir = self.root / "comparisons"

    def topic_dir(self, slug: str) -> Path:
        return self.topics_dir / slug

    def topic_config_path(self, slug: str) -> Path:
        return self.topic_dir(slug) / "topic.json"

    def papers_dir(self, slug: str) -> Path:
        return self.topic_dir(slug) / "papers"

    def fetched_dir(self, slug: str) -> Path:
        return self.topic_dir(slug) / "fetched"

    def downloaded_pdfs_dir(self, slug: str) -> Path:
        return self.fetched_dir(slug) / "pdfs"

    def fetched_papers_path(self, slug: str) -> Path:
        return self.fetched_dir(slug) / "papers.json"

    def search_log_path(self, slug: str) -> Path:
        return self.fetched_dir(slug) / "search-log.json"

    def local_ingested_path(self, slug: str) -> Path:
        return self.fetched_dir(slug) / "local_ingested.json"

    def reports_dir(self, slug: str) -> Path:
        return self.topic_dir(slug) / "reports"

    def init_topic(
        self,
        slug_or_name: str,
        name: str | None = None,
        description: str = "",
        queries: list[str] | None = None,
        sources: list[str] | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        doc_types: list[str] | None = None,
        profile: str | None = None,
        custom_methods: list[str] | None = None,
        custom_contexts: list[str] | None = None,
    ) -> TopicConfig:
        """Create or update a structured topic folder under `topics/<slug>/`."""
        slug = slugify_topic(slug_or_name)
        display_name = name.strip() if name and name.strip() else slug_or_name.replace("-", " ").title()

        for sub in (self.papers_dir(slug), self.fetched_dir(slug), self.reports_dir(slug)):
            sub.mkdir(parents=True, exist_ok=True)
            gitkeep = sub / ".gitkeep"
            if not gitkeep.exists():
                gitkeep.write_text("", encoding="utf-8")

        cfg_path = self.topic_config_path(slug)
        if cfg_path.exists():
            config = self.load_topic_config(slug)
            if name:
                config.name = display_name
            if description:
                config.description = description
            if queries:
                for q in queries:
                    if q not in config.queries:
                        config.queries.append(q)
            if sources:
                config.sources = list(sources)
            if year_from is not None:
                config.year_from = year_from
            if year_to is not None:
                config.year_to = year_to
            if doc_types:
                config.doc_types = list(doc_types)
            if profile is not None:
                config.profile = profile or None
            if custom_methods:
                for m in custom_methods:
                    if m not in config.custom_methods:
                        config.custom_methods.append(m)
            if custom_contexts:
                for c in custom_contexts:
                    if c not in config.custom_contexts:
                        config.custom_contexts.append(c)
        else:
            config = TopicConfig(
                slug=slug,
                name=display_name,
                description=description,
                queries=list(queries) if queries else [display_name],
                sources=list(sources) if sources else ["openalex", "arxiv", "crossref"],
                year_from=year_from,
                year_to=year_to,
                doc_types=list(doc_types or []),
                profile=profile or None,
                custom_methods=list(custom_methods or []),
                custom_contexts=list(custom_contexts or []),
            )

        self.save_topic_config(config)

        val_notes = self.reports_dir(slug) / "validation-notes.md"
        if not val_notes.exists():
            val_notes.write_text(render_validation_notes_template(slug, config.name), encoding="utf-8")

        return config

    def load_topic_config(self, slug: str) -> TopicConfig:
        cfg_path = self.topic_config_path(slug)
        if not cfg_path.exists():
            raise FileNotFoundError(f"Topic '{slug}' not found at {cfg_path}. Run `rgf init {slug}` first.")
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        return TopicConfig.from_dict(data)

    def save_topic_config(self, config: TopicConfig) -> Path:
        cfg_path = self.topic_config_path(config.slug)
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(config.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return cfg_path

    def load_search_log(self, slug: str) -> list[dict[str, Any]]:
        path = self.search_log_path(slug)
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def append_search_log(self, slug: str, records: list[dict[str, Any]], replace: bool = False) -> Path:
        existing = [] if replace else self.load_search_log(slug)
        combined = (existing + list(records))[-50:]
        path = self.search_log_path(slug)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return path

    def load_fetched_papers(self, slug: str) -> list[Paper]:
        path = self.fetched_papers_path(slug)
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
        return [Paper.from_dict(item) for item in data]

    def save_fetched_papers(self, slug: str, papers: list[Paper], merge: bool = True) -> list[Paper]:
        existing = self.load_fetched_papers(slug) if merge else []
        combined = deduplicate_papers(existing + papers)
        path = self.fetched_papers_path(slug)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps([p.to_dict() for p in combined], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return combined

    def ingest_local_papers(self, slug: str) -> tuple[list[Paper], list[str]]:
        """Parse all local PDF/txt/md/bib/json files in `topics/<slug>/papers/`."""
        pdir = self.papers_dir(slug)
        parsed: list[Paper] = []
        warnings: list[str] = []

        if pdir.exists():
            for file_path in sorted(pdir.rglob("*")):
                if not file_path.is_file() or file_path.name.startswith("."):
                    continue
                if file_path.suffix.lower() not in SUPPORTED_LOCAL_EXTENSIONS:
                    continue
                try:
                    items = parse_local_file(file_path)
                    parsed.extend(items)
                except Exception as exc:
                    warnings.append(f"{file_path.name}: {exc}")

        deduped = deduplicate_papers(parsed)
        out_path = self.local_ingested_path(slug)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps([p.to_dict() for p in deduped], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return deduped, warnings

    def load_all_topic_papers(self, slug: str, auto_ingest_local: bool = True) -> tuple[list[Paper], list[str]]:
        """Load and deduplicate both API-fetched and local papers for a topic."""
        warnings: list[str] = []
        fetched = self.load_fetched_papers(slug)

        if auto_ingest_local:
            local_papers, local_warnings = self.ingest_local_papers(slug)
            warnings.extend(local_warnings)
        else:
            local_path = self.local_ingested_path(slug)
            local_papers = (
                [Paper.from_dict(item) for item in json.loads(local_path.read_text(encoding="utf-8"))]
                if local_path.exists()
                else []
            )

        # Ensure sections are populated for all loaded papers
        combined = deduplicate_papers(local_papers + fetched)
        for p in combined:
            if p.full_text and not p.sections:
                p.sections = split_academic_sections(p.full_text, abstract=p.abstract)
                p.has_full_text = True
            elif p.abstract and "abstract" not in p.sections:
                p.sections["abstract"] = p.abstract
        return combined, warnings

    def list_topics(self) -> list[dict[str, Any]]:
        """Return summary metadata for every tracked topic in `topics/`."""
        results: list[dict[str, Any]] = []
        if not self.topics_dir.exists():
            return results
        for entry in sorted(self.topics_dir.iterdir()):
            if not entry.is_dir() or entry.name.startswith("_") or entry.name.startswith("."):
                continue
            cfg_path = entry / "topic.json"
            if not cfg_path.exists():
                continue
            cfg = self.load_topic_config(entry.name)
            fetched_cnt = len(self.load_fetched_papers(entry.name))
            local_files = [
                f for f in self.papers_dir(entry.name).rglob("*")
                if f.is_file() and f.suffix.lower() in SUPPORTED_LOCAL_EXTENSIONS
            ] if self.papers_dir(entry.name).exists() else []
            report_json = self.reports_dir(entry.name) / "gap-report.json"
            gap_count: int | None = None
            last_generated: str | None = None
            if report_json.exists():
                try:
                    rdata = json.loads(report_json.read_text(encoding="utf-8"))
                    gap_count = len(rdata.get("gaps", []))
                    last_generated = rdata.get("generated_at")
                except Exception:
                    pass
            results.append(
                {
                    "slug": cfg.slug,
                    "name": cfg.name,
                    "fetched_papers": fetched_cnt,
                    "local_files": len(local_files),
                    "gap_count": gap_count,
                    "last_generated": last_generated,
                }
            )
        return results

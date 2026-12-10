"""Optional domain research profiles keeping core research-gap-finder discipline-agnostic.

Profiles live in `<workspace>/profiles/<name>.json` (or any explicit JSON path) and
optionally extend custom methods, contexts, facets, rigor checks, and synonym groups
without polluting the general academic detection engine.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ResearchProfile:
    """Optional domain-specific taxonomy and rigor-check extension."""

    name: str
    description: str = ""
    custom_methods: list[str] = field(default_factory=list)
    custom_contexts: list[str] = field(default_factory=list)
    facet_keywords: dict[str, list[str]] = field(default_factory=dict)
    rigor_patterns: dict[str, dict[str, Any]] = field(default_factory=dict)
    complementary_axes: list[dict[str, str]] = field(default_factory=list)
    synonym_groups: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "custom_methods": self.custom_methods,
            "custom_contexts": self.custom_contexts,
            "facet_keywords": self.facet_keywords,
            "rigor_patterns": self.rigor_patterns,
            "complementary_axes": self.complementary_axes,
            "synonym_groups": self.synonym_groups,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ResearchProfile":
        return cls(
            name=str(data.get("name") or "custom"),
            description=str(data.get("description") or ""),
            custom_methods=list(data.get("custom_methods") or []),
            custom_contexts=list(data.get("custom_contexts") or []),
            facet_keywords={
                str(k): [str(item) for item in v]
                for k, v in (data.get("facet_keywords") or {}).items()
                if isinstance(v, list)
            },
            rigor_patterns={
                str(k): dict(v)
                for k, v in (data.get("rigor_patterns") or {}).items()
                if isinstance(v, dict)
            },
            complementary_axes=[
                dict(item)
                for item in (data.get("complementary_axes") or [])
                if isinstance(item, dict)
            ],
            synonym_groups={
                str(k): [str(item) for item in v]
                for k, v in (data.get("synonym_groups") or {}).items()
                if isinstance(v, list)
            },
        )


def resolve_profile_path(profile_ref: str, workspace_root: Path | None = None) -> Path | None:
    """Resolve a profile name (e.g. `photovoltaics`) or explicit JSON file path."""
    if not profile_ref or not profile_ref.strip():
        return None
    ref = profile_ref.strip()
    direct = Path(ref)
    if direct.is_file():
        return direct.resolve()

    candidates: list[Path] = []
    if workspace_root is not None:
        candidates.append(workspace_root / "profiles" / f"{ref}.json")
        candidates.append(workspace_root / "profiles" / ref)
    # Also check repository-relative profiles/ next to src/
    pkg_repo_root = Path(__file__).resolve().parents[2]
    candidates.append(pkg_repo_root / "profiles" / f"{ref}.json")
    candidates.append(pkg_repo_root / "profiles" / ref)

    for cand in candidates:
        if cand.is_file():
            return cand.resolve()
    return None


def load_profile(profile_ref: str | None, workspace_root: Path | None = None) -> ResearchProfile | None:
    """Load an optional ResearchProfile by name or path. Raises FileNotFoundError if explicitly missing."""
    if not profile_ref or not profile_ref.strip():
        return None
    path = resolve_profile_path(profile_ref, workspace_root=workspace_root)
    if path is None:
        raise FileNotFoundError(
            f"Research profile '{profile_ref}' not found. "
            f"Expected profiles/{profile_ref}.json or a valid JSON file path."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    return ResearchProfile.from_dict(data)


def list_available_profiles(workspace_root: Path | None = None) -> list[dict[str, str]]:
    """List available JSON profile files in workspace/repo `profiles/` directories."""
    seen: set[str] = set()
    results: list[dict[str, str]] = []
    search_dirs: list[Path] = []
    if workspace_root is not None:
        search_dirs.append(workspace_root / "profiles")
    pkg_repo_root = Path(__file__).resolve().parents[2]
    repo_profiles = pkg_repo_root / "profiles"
    if repo_profiles not in search_dirs:
        search_dirs.append(repo_profiles)

    for pdir in search_dirs:
        if not pdir.is_dir():
            continue
        for fp in sorted(pdir.glob("*.json")):
            if fp.stem in seen:
                continue
            seen.add(fp.stem)
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                results.append(
                    {
                        "name": fp.stem,
                        "description": str(data.get("description") or ""),
                        "path": str(fp),
                    }
                )
            except Exception:
                results.append({"name": fp.stem, "description": "(invalid JSON)", "path": str(fp)})
    return results

"""Method x Context/Dataset/Domain coverage matrix and blind-spot detector.

Works across disciplines by combining:
1. Optional user-defined custom methods & contexts from topic.json or an optional ResearchProfile
2. Broad, discipline-agnostic academic method and study-context lexicons
3. Usage-vs-mention section screening so background/reference mentions are not mistaken for used methods
4. Scientific formula/symbol normalization (e.g. Unicode subscripts -> ASCII)
"""

from __future__ import annotations

import re
from collections import Counter

from ..models import CoverageMatrix, EvidenceQuote, GapItem, Paper, TopicConfig
from ..normalize import normalize_scientific_text
from ..profiles import ResearchProfile
from .text_utils import is_background_citation_sentence, split_sentences

# General, discipline-agnostic academic method/approach patterns (domain specifics belong in profiles)
_METHOD_LEXICON: list[tuple[str, re.Pattern[str]]] = [
    ("Randomized Controlled Trial", re.compile(r"\b(?:randomized\s+controlled\s+trial|randomised\s+controlled\s+trial|rct)\b", re.I)),
    ("Meta-Analysis / Systematic Review", re.compile(r"\b(?:meta-analysis|systematic\s+review|scoping\s+review)\b", re.I)),
    ("Longitudinal / Cohort Study", re.compile(r"\b(?:longitudinal\s+(?:study|analysis|design)|cohort\s+study|panel\s+data)\b", re.I)),
    ("Qualitative / Ethnography / Interviews", re.compile(r"\b(?:qualitative\s+(?:study|analysis|interview)|ethnograph|semi-structured\s+interview|focus\s+group)\b", re.I)),
    ("Case Study", re.compile(r"\b(?:case\s+stud(?:y|ies))\b", re.I)),
    ("Survey / Questionnaire", re.compile(r"\b(?:survey\s+(?:study|data|instrument)|questionnaire|cross-sectional\s+survey)\b", re.I)),
    ("Causal Inference / Econometrics", re.compile(r"\b(?:causal\s+inference|difference-in-differences|instrumental\s+variable|propensity\s+score|regression\s+discontinuity)\b", re.I)),
    ("Simulation / Numerical Modeling", re.compile(r"\b(?:agent-based\s+model|monte\s+carlo|discrete-event\s+simulation|computational\s+simulation|numerical\s+simulation|finite\s+element)\b", re.I)),
    ("Bayesian Modeling", re.compile(r"\b(?:bayesian\s+(?:network|inference|model|optimization|hierarchical))\b", re.I)),
    ("Reinforcement Learning", re.compile(r"\b(?:reinforcement\s+learning|rlhf|q-learning|policy\s+gradient|actor-critic)\b", re.I)),
    ("Retrieval-Augmented Generation (RAG)", re.compile(r"\b(?:retrieval[- ]augmented|rag\b)", re.I)),
    ("Fine-Tuning / LoRA / PEFT", re.compile(r"\b(?:(?:model|pretrained|llm|network|lora)\s+fine-tun(?:ing|ed)|fine-tun(?:ing|ed)\s+(?:a\s+|the\s+|our\s+|pretrained\s+)?(?:model|models|llm|llms|transformer|network|weights|surrogate)|lora\b|parameter-efficient|instruction\s+tuning|peft\b)", re.I)),
    ("Prompting / Zero- & Few-Shot", re.compile(r"\b(?:zero-shot|few-shot|in-context\s+learning|chain-of-thought|prompt\s+engineering)\b", re.I)),
    ("Graph Neural Networks", re.compile(r"\b(?:graph\s+neural\s+network|gnn\b|knowledge\s+graph)\b", re.I)),
    ("Transformer / LLM", re.compile(r"\b(?:transformer|large\s+language\s+model|llm\b|bert\b|gpt-?\d)\b", re.I)),
    ("Diffusion / Generative Models", re.compile(r"\b(?:diffusion\s+model|generative\s+adversarial|variational\s+autoencoder|vae\b)\b", re.I)),
    ("Federated / Privacy-Preserving ML", re.compile(r"\b(?:federated\s+learning|differential\s+privacy|homomorphic\s+encryption)\b", re.I)),
    ("Explainable AI / Attribution", re.compile(r"\b(?:explainable\s+ai|xai\b|shap\b|lime\b|saliency\s+map|mechanistic\s+interpretability)\b", re.I)),
    ("Optimization / Heuristics", re.compile(r"\b(?:genetic\s+algorithm|evolutionary\s+algorithm|mixed-integer|convex\s+optimization|linear\s+programming|particle\s+swarm|simulated\s+annealing)\b", re.I)),
    ("Statistical Regression", re.compile(r"\b(?:logistic\s+regression|linear\s+regression|cox\s+proportional|multilevel\s+modeling|structural\s+equation)\b", re.I)),
    ("Tree Ensembles / Gradient Boosting", re.compile(r"\b(?:random\s+forest|xgboost|catboost|lightgbm|gradient\s+boosting|extra\s*trees|adaboost)\b", re.I)),
    ("Neural Surrogate / Deep Learning", re.compile(r"\b(?:multilayer\s+perceptron|mlp\b|neural\s+network|convolutional\s+neural|cnn\b|surrogate\s+model|deep\s+learning)\b", re.I)),
    ("Multi-Objective Pareto Optimization", re.compile(r"\b(?:multi-objective\s+optimization|pareto\s+(?:front|optimal)|nsga-?(?:ii|iii)|qehvi|mobo\b)\b", re.I)),
    ("Inverse Design / Invertible Models", re.compile(r"\b(?:inverse\s+design|invertible\s+neural|normalizing\s+flow|conditional\s+vae|cvae\b)\b", re.I)),
    ("Active Learning / Adaptive Sampling", re.compile(r"\b(?:active\s+learning|adaptive\s+sampling|sequential\s+design|latin\s+hypercube|sobol\s+sequence)\b", re.I)),
    ("Physics-Informed / Multi-Fidelity ML", re.compile(r"\b(?:physics-informed|pinn\b|multi-fidelity|transfer\s+learning|delta\s+learning|domain\s+adaptation)\b", re.I)),
    ("Uncertainty Quantification / Robustness", re.compile(r"\b(?:uncertainty\s+quantification|conformal\s+prediction|gaussian\s+process|kriging|cvar\b|robust\s+optimization|tolerance\s+analysis)\b", re.I)),
    ("Symbolic Regression", re.compile(r"\b(?:symbolic\s+regression|pysr\b|sisso\b|closed-form\s+equation)\b", re.I)),
]

# General, discipline-agnostic evaluation context / setting / population patterns
_CONTEXT_LEXICON: list[tuple[str, re.Pattern[str]]] = [
    ("Real-World / Field Deployment", re.compile(r"\b(?:real-world|in\s+the\s+wild|field\s+(?:study|trial|deployment)|production\s+environment|clinical\s+practice)\b", re.I)),
    ("Synthetic / Simulated Data", re.compile(r"\b(?:synthetic\s+(?:data|dataset|benchmark)|simulated\s+(?:data|environment)|numerical\s+simulation|controlled\s+lab)\b", re.I)),
    ("Empirical / Experimental Calibration", re.compile(r"\b(?:experimental\s+(?:validation|calibration|verification|measurement|data)|calibrated\s+(?:against|with)\s+experimental|empirical\s+validation|physical\s+experiment)\b", re.I)),
    ("Low-Resource / Developing Context", re.compile(r"\b(?:low-resource|developing\s+countr|global\s+south|under-resourced|limited-resource|rural\s+(?:area|setting|communit))\b", re.I)),
    ("Multilingual / Non-English", re.compile(r"\b(?:multilingual|cross-lingual|non-english|bilingual|arabic|chinese|spanish|bengali|hindi|african\s+languages)\b", re.I)),
    ("Cross-Domain / Out-of-Distribution", re.compile(r"\b(?:cross-domain|out-of-distribution|domain\s+shift|external\s+validation|multi-center|multi-site|zero-shot\s+transfer)\b", re.I)),
    ("Longitudinal / Long-Term", re.compile(r"\b(?:longitudinal|long-term|multi-year|follow-up\s+period|temporal\s+shift|concept\s+drift|operational\s+stability)\b", re.I)),
    ("Adversarial / Noisy / Edge Cases", re.compile(r"\b(?:adversarial|noisy\s+(?:data|input|label)|corrupted|edge\s+case|stress\s+test|robustness\s+benchmark)\b", re.I)),
    ("Edge / Mobile / Low-Compute", re.compile(r"\b(?:edge\s+device|mobile\s+device|embedded\s+system|iot\b|on-device|low-latency|resource-constrained\s+hardware)\b", re.I)),
    ("Clinical / Healthcare Patients", re.compile(r"\b(?:clinical\s+(?:trial|cohort|setting|data)|patient\s+cohort|electronic\s+health\s+record|ehr\b|hospital\s+data)\b", re.I)),
    ("Pediatric / Elderly / Vulnerable", re.compile(r"\b(?:pediatric|children|adolescent|elderly|older\s+adult|geriatric|pregnant|minority\s+population)\b", re.I)),
    ("Multimodal (Text + Vision/Audio)", re.compile(r"\b(?:multimodal|vision-language|audio-visual|image-text|cross-modal)\b", re.I)),
    ("Human-in-the-Loop / User Study", re.compile(r"\b(?:user\s+study|human\s+evaluation|human-in-the-loop|expert\s+evaluation|clinician\s+review)\b", re.I)),
]

_DATASET_CUE_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9\-]{2,22})\s+(?:dataset|benchmark|corpus|cohort|database|registry)\b"
)
_EVAL_ON_RE = re.compile(
    r"\b(?:evaluated|tested|validated|benchmarked)\s+on\s+(?:the\s+)?([A-Z][A-Za-z0-9\-]{2,22}(?:\s+[A-Z][A-Za-z0-9\-]{2,18})?)\b"
)
_IGNORE_DATASET_WORDS = frozenset(
    {"The", "This", "Our", "These", "Such", "Each", "Both", "Several", "Multiple", "Various", "Real", "Public", "Large", "Small", "New", "Existing", "Standard", "Clinical", "Medical", "Human"}
)

_COMPLEMENTARY_AXES: list[tuple[str, str, str]] = [
    (
        "Synthetic / Simulated Data",
        "Real-World / Field Deployment",
        "Heavy reliance on synthetic/simulated evaluations with sparse real-world deployment validation",
    ),
    (
        "Synthetic / Simulated Data",
        "Empirical / Experimental Calibration",
        "Heavy reliance on purely synthetic/numerical simulations without empirical or experimental baseline calibration",
    ),
    (
        "Clinical / Healthcare Patients",
        "Cross-Domain / Out-of-Distribution",
        "Clinical studies frequently lack multi-center or external out-of-distribution validation",
    ),
    (
        "Transformer / LLM",
        "Edge / Mobile / Low-Compute",
        "Methods rarely evaluate deployment under edge or low-compute hardware constraints",
    ),
]

_CORE_USAGE_SECTIONS = frozenset(
    {"title", "abstract", "methodology", "experiments", "results", "conclusion", "body"}
)
_BACKGROUND_ONLY_SECTIONS = frozenset({"introduction", "related_work", "discussion", "limitations", "future_work"})


def compile_phrase_pattern(phrase: str) -> re.Pattern[str]:
    """Compile a case-insensitive phrase regex safe for hyphenated/symbolic scientific terms."""
    norm_phrase = normalize_scientific_text(phrase).strip()
    tokens = [re.escape(tok) for tok in norm_phrase.split() if tok]
    body = r"[\s\-]+".join(tokens) if len(tokens) > 1 else (tokens[0] if tokens else "")
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?![A-Za-z0-9])", re.IGNORECASE)


def parse_custom_taxonomy_entry(
    raw: str,
    profile_synonyms: dict[str, list[str]] | None = None,
) -> tuple[str, list[re.Pattern[str]], list[str]]:
    """Parse `'Plain Term'` or `'Canonical Label: alias 1 | alias 2'` into `(label, patterns, aliases)`."""
    cleaned = raw.strip()
    if not cleaned:
        return "", [], []
    if ":" in cleaned:
        label_part, alias_part = cleaned.split(":", 1)
        label = label_part.strip()
        aliases = [a.strip() for a in alias_part.split("|") if a.strip()]
        if not aliases and label:
            aliases = [label]
    else:
        aliases = [a.strip() for a in cleaned.split("|") if a.strip()]
        label = aliases[0] if aliases else cleaned

    # Optionally expand synonyms from an active ResearchProfile
    if profile_synonyms:
        expanded = list(aliases)
        seen_lower = {normalize_scientific_text(a).lower() for a in expanded}
        for alias in list(aliases):
            key = normalize_scientific_text(alias).lower()
            for syn in profile_synonyms.get(key, []):
                syn_key = normalize_scientific_text(syn).lower()
                if syn_key not in seen_lower:
                    expanded.append(syn)
                    seen_lower.add(syn_key)
        aliases = expanded

    patterns = [compile_phrase_pattern(a) for a in aliases if a]
    return label, patterns, aliases


def classify_pattern_in_paper(
    paper: Paper,
    patterns: list[re.Pattern[str]],
) -> tuple[str, list[str]]:
    """Distinguish whether patterns are actively USED in a paper vs MERELY MENTIONED in background.

    Returns `(role, matched_sections)` where `role` is `"used"`, `"mentioned_only"`, or `"none"`.
    References and headers are strictly ignored.
    """
    norm_title = normalize_scientific_text(paper.title or "")
    if norm_title and any(p.search(norm_title) for p in patterns):
        return "used", ["title"]

    used_sections: list[str] = []
    mention_sections: list[str] = []

    # Build section map ensuring abstract is always checked even when sections dict is empty
    sec_items: list[tuple[str, str]] = []
    seen_sec: set[str] = set()
    for sec_name, sec_text in paper.sections.items():
        if sec_name in ("references", "header") or not sec_text:
            continue
        sec_items.append((sec_name, sec_text))
        seen_sec.add(sec_name)
    if paper.abstract and "abstract" not in seen_sec:
        sec_items.append(("abstract", paper.abstract))

    for sec_name, raw_text in sec_items:
        norm_text = normalize_scientific_text(raw_text)
        if not any(p.search(norm_text) for p in patterns):
            continue

        if sec_name in ("methodology", "experiments", "results", "conclusion", "body"):
            # Even in body/methods, verify at least one matching sentence isn't pure prior-work framing
            sents = split_sentences(norm_text)
            matched_sents = [s for s in sents if any(p.search(s) for p in patterns)]
            if not matched_sents or any(not is_background_citation_sentence(s) for s in matched_sents):
                used_sections.append(sec_name)
            else:
                mention_sections.append(sec_name)
        elif sec_name == "abstract":
            # In abstracts, guard against background opening sentences ("Previous studies on X...")
            sents = split_sentences(norm_text)
            matched_sents = [s for s in sents if any(p.search(s) for p in patterns)]
            if not matched_sents:
                used_sections.append(sec_name)
            elif any(not is_background_citation_sentence(s) for s in matched_sents):
                used_sections.append(sec_name)
            else:
                mention_sections.append(sec_name)
        elif sec_name in _BACKGROUND_ONLY_SECTIONS:
            mention_sections.append(sec_name)

    if used_sections:
        return "used", used_sections
    if mention_sections:
        return "mentioned_only", mention_sections
    return "none", []


def _extract_named_datasets(paper: Paper) -> set[str]:
    """Extract named datasets/benchmarks from core sections (never References/Related Work)."""
    parts: list[str] = [paper.title, paper.abstract]
    for sec, txt in paper.sections.items():
        if sec in ("methodology", "experiments", "results", "body"):
            parts.append(txt)
    text = normalize_scientific_text("\n".join(p for p in parts if p))
    found: set[str] = set()
    for regex in (_DATASET_CUE_RE, _EVAL_ON_RE):
        for match in regex.finditer(text):
            candidate = match.group(1).strip()
            first_word = candidate.split()[0]
            if first_word in _IGNORE_DATASET_WORDS or len(candidate) < 3:
                continue
            found.add(f"Dataset: {candidate}")
    return found


def build_coverage_matrix(
    papers: list[Paper],
    config: TopicConfig | None = None,
    profile: ResearchProfile | None = None,
    max_methods: int = 16,
    max_contexts: int = 16,
) -> tuple[CoverageMatrix, list[GapItem]]:
    """Build a Method x Context/Dataset coverage matrix and detect candidate blind-spot gaps."""
    profile_syns = profile.synonym_groups if profile else None
    raw_custom_methods = list(config.custom_methods if config else [])
    raw_custom_contexts = list(config.custom_contexts if config else [])
    if profile:
        for item in profile.custom_methods:
            if item not in raw_custom_methods:
                raw_custom_methods.append(item)
        for item in profile.custom_contexts:
            if item not in raw_custom_contexts:
                raw_custom_contexts.append(item)

    exclude = {t.strip().lower() for t in (config.exclude_terms if config else []) if t.strip()}

    compiled_custom_methods: list[tuple[str, list[re.Pattern[str]]]] = []
    custom_m_labels: list[str] = []
    for raw in raw_custom_methods:
        lbl, pats, _ = parse_custom_taxonomy_entry(raw, profile_synonyms=profile_syns)
        if lbl and pats and lbl not in custom_m_labels:
            compiled_custom_methods.append((lbl, pats))
            custom_m_labels.append(lbl)

    compiled_custom_contexts: list[tuple[str, list[re.Pattern[str]]]] = []
    custom_c_labels: list[str] = []
    for raw in raw_custom_contexts:
        lbl, pats, _ = parse_custom_taxonomy_entry(raw, profile_synonyms=profile_syns)
        if lbl and pats and lbl not in custom_c_labels:
            compiled_custom_contexts.append((lbl, pats))
            custom_c_labels.append(lbl)

    paper_methods: dict[str, set[str]] = {}
    paper_contexts: dict[str, set[str]] = {}
    method_df: Counter[str] = Counter()
    context_df: Counter[str] = Counter()
    mention_only_methods: Counter[str] = Counter()
    mention_only_contexts: Counter[str] = Counter()
    dataset_counts: Counter[str] = Counter()

    for paper in papers:
        methods: set[str] = set()
        contexts: set[str] = set()

        # 1. Custom & profile taxonomy terms (usage-vs-mention aware)
        for label, pats in compiled_custom_methods:
            role, _ = classify_pattern_in_paper(paper, pats)
            if role == "used":
                methods.add(label)
            elif role == "mentioned_only":
                mention_only_methods[label] += 1

        for label, pats in compiled_custom_contexts:
            role, _ = classify_pattern_in_paper(paper, pats)
            if role == "used":
                contexts.add(label)
            elif role == "mentioned_only":
                mention_only_contexts[label] += 1

        # 2. Built-in cross-disciplinary lexicons (usage-vs-mention aware)
        for label, pat in _METHOD_LEXICON:
            if label.lower() in exclude or label in methods:
                continue
            role, _ = classify_pattern_in_paper(paper, [pat])
            if role == "used":
                methods.add(label)
            elif role == "mentioned_only":
                mention_only_methods[label] += 1

        for label, pat in _CONTEXT_LEXICON:
            if label.lower() in exclude or label in contexts:
                continue
            role, _ = classify_pattern_in_paper(paper, [pat])
            if role == "used":
                contexts.add(label)
            elif role == "mentioned_only":
                mention_only_contexts[label] += 1

        # 3. Named benchmarks / datasets mined from core sections
        for ds in _extract_named_datasets(paper):
            if ds.lower() not in exclude:
                dataset_counts[ds] += 1
                contexts.add(ds)

        paper_methods[paper.paper_id] = methods
        paper_contexts[paper.paper_id] = contexts
        for m in methods:
            method_df[m] += 1
        for c in contexts:
            context_df[c] += 1

    min_df = 2 if len(papers) >= 5 else 1

    selected_methods: list[str] = list(custom_m_labels[:max_methods])
    for m, cnt in method_df.most_common():
        if len(selected_methods) >= max_methods:
            break
        if m not in selected_methods and cnt >= min_df:
            selected_methods.append(m)

    selected_contexts: list[str] = list(custom_c_labels[:max_contexts])
    for c, cnt in context_df.most_common():
        if len(selected_contexts) >= max_contexts:
            break
        if c not in selected_contexts and cnt >= min_df:
            selected_contexts.append(c)

    counts: dict[str, dict[str, int]] = {
        m: {c: 0 for c in selected_contexts} for m in selected_methods
    }
    method_papers: dict[str, list[str]] = {m: [] for m in selected_methods}
    context_papers: dict[str, list[str]] = {c: [] for c in selected_contexts}
    paper_lookup = {p.paper_id: p for p in papers}

    for paper in papers:
        pid = paper.paper_id
        p_m = paper_methods[pid]
        p_c = paper_contexts[pid]
        for m in selected_methods:
            if m in p_m:
                method_papers[m].append(pid)
                for c in selected_contexts:
                    if c in p_c:
                        counts[m][c] += 1
        for c in selected_contexts:
            if c in p_c:
                context_papers[c].append(pid)

    matrix = CoverageMatrix(
        methods=selected_methods,
        contexts=selected_contexts,
        counts=counts,
        method_support={m: len(method_papers[m]) for m in selected_methods},
        context_support={c: len(context_papers[c]) for c in selected_contexts},
        method_papers=method_papers,
        context_papers=context_papers,
        mention_only_methods={m: mention_only_methods[m] for m in selected_methods if mention_only_methods[m] > 0},
        mention_only_contexts={c: mention_only_contexts[c] for c in selected_contexts if mention_only_contexts[c] > 0},
    )

    gaps: list[GapItem] = []
    n_papers = max(len(papers), 1)
    ft_count = sum(1 for p in papers if p.has_full_text)
    corpus_basis = "full_text" if ft_count == len(papers) and papers else ("mixed" if ft_count > 0 else "abstract_only")
    min_cell_support = 2 if len(papers) >= 4 else 1

    # 0. Surface Zero-Adoption Custom Frontier Axes (ALWAYS marked `Unverified` until external synonym check!)
    if len(papers) >= 5:
        for m in custom_m_labels:
            if m in matrix.method_support and matrix.method_support[m] == 0:
                score = min(84.0, 58.0 + min(len(papers), 40) * 0.5)
                mentions = mention_only_methods.get(m, 0)
                limits = [
                    "Absence of a keyword in this local corpus does NOT prove the method is absent globally; it may exist under alternative terminology.",
                ]
                if corpus_basis == "abstract_only":
                    limits.append("Corpus is abstract-only: methods described only in body text would not be captured.")
                if mentions > 0:
                    limits.append(f"Note: {mentions} paper(s) mentioned '{m}' in background/related-work text without using it as a core method.")
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="coverage_blind_spot",
                        title=f"Zero core-usage hits in sampled corpus for method: '{m}' (0/{len(papers)} papers)",
                        summary=(
                            f"Target method '{m}' has 0/{len(papers)} core-usage matches in the sampled corpus"
                            + (f" ({mentions} background-mention-only hit(s))" if mentions else "")
                            + ". Treat as an unverified candidate lead until checked with synonyms via `rgf novelty`."
                        ),
                        severity_score=round(score, 1),
                        confidence="medium" if (len(papers) >= 20 and ft_count >= 3) else "low",
                        facet="Coverage Blind Spot",
                        status="Unverified",
                        evidence_basis=corpus_basis,
                        paper_count=len(papers),
                        evidence_limitations=limits,
                        suggested_questions=[
                            f"Does '{m}' (or an equivalent method under a different name) already address bottlenecks in this domain?"
                        ],
                        verification_steps=[
                            f"Run `rgf novelty` combining '{m}' and broad synonyms with this topic's core terms across live APIs.",
                            "Read full texts of top adjacent papers to check whether the method exists under alternative terminology.",
                        ],
                        metadata={
                            "subtype": "zero_adoption_method",
                            "method": m,
                            "corpus_size": len(papers),
                            "method_support": 0,
                            "mention_only_count": mentions,
                        },
                    )
                )

        for c in custom_c_labels:
            if c in matrix.context_support and matrix.context_support[c] == 0:
                score = min(82.0, 56.0 + min(len(papers), 40) * 0.5)
                mentions = mention_only_contexts.get(c, 0)
                limits = [
                    "Absence in this sampled corpus does NOT prove global absence; search under alternative domain phrasing.",
                ]
                if corpus_basis == "abstract_only":
                    limits.append("Corpus is abstract-only: evaluation contexts detailed only in experiment sections may be missed.")
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="coverage_blind_spot",
                        title=f"Zero core-usage hits in sampled corpus for context: '{c}' (0/{len(papers)} papers)",
                        summary=(
                            f"Target evaluation context '{c}' has 0/{len(papers)} core-usage matches in the sampled corpus"
                            + (f" ({mentions} background-mention-only hit(s))" if mentions else "")
                            + ". Requires broader search verification."
                        ),
                        severity_score=round(score, 1),
                        confidence="medium" if (len(papers) >= 20 and ft_count >= 3) else "low",
                        facet="Coverage Blind Spot",
                        status="Unverified",
                        evidence_basis=corpus_basis,
                        paper_count=len(papers),
                        evidence_limitations=limits,
                        suggested_questions=[
                            f"Have existing approaches been tested under '{c}', and do conclusions shift if they are?"
                        ],
                        verification_steps=[
                            f"Run `rgf novelty` combining '{c}' and its synonyms with core methods to check for studies outside this corpus.",
                        ],
                        metadata={
                            "subtype": "zero_adoption_context",
                            "context": c,
                            "corpus_size": len(papers),
                            "context_support": 0,
                            "mention_only_count": mentions,
                        },
                    )
                )

    # 1. Detect high-support zero-coverage cells (untested Method x Context intersections)
    zero_cells: list[tuple[float, str, str, int, int]] = []
    for m in selected_methods:
        m_sup = matrix.method_support[m]
        if m_sup < min_cell_support:
            continue
        for c in selected_contexts:
            c_sup = matrix.context_support[c]
            if c_sup < min_cell_support:
                continue
            if counts[m][c] == 0:
                expected = (m_sup * c_sup) / n_papers
                score = min(90.0, 40.0 + expected * 13.0 + min(m_sup + c_sup, 14) * 2.0)
                zero_cells.append((score, m, c, m_sup, c_sup))

    zero_cells.sort(key=lambda item: item[0], reverse=True)
    for score, method, context, m_sup, c_sup in zero_cells[:10]:
        evidence: list[EvidenceQuote] = []
        ft_hits = 0
        for pid in method_papers[method][:2]:
            p = paper_lookup[pid]
            if p.has_full_text:
                ft_hits += 1
            evidence.append(
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="matrix:method",
                    quote=f"Uses '{method}' (0/{m_sup} papers with this method cover '{context}' in this sample).",
                    source=p.source,
                    url=p.resolved_url(),
                    doi=p.doi,
                    evidence_basis="full_text" if p.has_full_text else "abstract_only",
                )
            )
        for pid in context_papers[context][:2]:
            p = paper_lookup[pid]
            if p.has_full_text:
                ft_hits += 1
            evidence.append(
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="matrix:context",
                    quote=f"Covers '{context}' (0/{c_sup} papers in this context apply '{method}' in this sample).",
                    source=p.source,
                    url=p.resolved_url(),
                    doi=p.doi,
                    evidence_basis="full_text" if p.has_full_text else "abstract_only",
                )
            )

        ev_basis = "full_text" if ft_hits == len(evidence) and evidence else ("mixed" if ft_hits > 0 else "abstract_only")
        # Weak-evidence guard: never assign high confidence on tiny or abstract-only samples
        if m_sup >= 4 and c_sup >= 4 and ft_hits >= 2:
            confidence = "medium"
        else:
            confidence = "low"

        limits = [
            "Zero co-occurrence inside this sampled corpus is a candidate lead (`Unverified`), not proof that no study combines both axes globally.",
            "Check whether the combination is already published under alternative terminology or is methodologically incompatible.",
        ]
        if ev_basis == "abstract_only":
            limits.append("Supporting papers are abstract-only; body sections may contain the missing combination.")

        gaps.append(
            GapItem(
                gap_id="",
                category="coverage_blind_spot",
                title=f"Unobserved combination in sample: {method} x {context}",
                summary=(
                    f"'{method}' appears in {m_sup}/{len(papers)} papers and '{context}' appears in "
                    f"{c_sup}/{len(papers)} papers, with 0 co-occurrences in this corpus."
                ),
                severity_score=round(score, 1),
                confidence=confidence,
                facet="Coverage Blind Spot",
                status="Unverified",
                evidence_basis=ev_basis,
                paper_count=m_sup + c_sup,
                evidence=evidence,
                evidence_limitations=limits,
                suggested_questions=[
                    f"How does {method} behave under {context}, and has this intersection been studied under different terminology?"
                ],
                verification_steps=[
                    f"Run `rgf novelty` with synonyms for '{method}' and '{context}' across live sources.",
                    "Confirm whether combining them is scientifically valid or blocked by a known physical/methodological incompatibility.",
                ],
                metadata={
                    "method": method,
                    "context": context,
                    "method_support": m_sup,
                    "context_support": c_sup,
                    "joint_count": 0,
                },
            )
        )

    # 2. Complementary-setting skew (core + optional profile complementary axes)
    axes_to_check: list[tuple[str, str, str]] = list(_COMPLEMENTARY_AXES)
    if profile:
        for ax in profile.complementary_axes:
            dom = ax.get("dominant", "").strip()
            neg = ax.get("neglected", "").strip()
            rat = ax.get("rationale", "").strip()
            if dom and neg:
                axes_to_check.append((dom, neg, rat or f"Imbalance between {dom} and {neg}"))

    if len(papers) >= 5:
        for dominant, neglected, rationale in axes_to_check:
            dom_cnt = context_df.get(dominant, 0) or method_df.get(dominant, 0)
            neg_cnt = context_df.get(neglected, 0)
            if dom_cnt >= 3 and neg_cnt <= max(1, int(dom_cnt * 0.2)):
                skew_score = min(84.0, 50.0 + (dom_cnt - neg_cnt) * 4.0)
                status = "Potentially open" if (len(papers) >= 15 and ft_count >= 3) else "Unverified"
                limits = []
                if corpus_basis != "full_text":
                    limits.append(
                        f"Only {ft_count}/{len(papers)} papers have full text; some '{dominant}' papers may include '{neglected}' checks outside the abstract."
                    )
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="coverage_blind_spot",
                        title=f"Setting imbalance: '{neglected}' sparsely represented vs. '{dominant}'",
                        summary=(
                            f"{rationale}. Found {dom_cnt} papers matching '{dominant}' vs. "
                            f"{neg_cnt} matching '{neglected}' across {len(papers)} papers."
                        ),
                        severity_score=round(skew_score, 1),
                        confidence="medium" if (len(papers) >= 12 and ft_count >= 3) else "low",
                        facet="Real-World & Ecological Validity",
                        status=status,
                        evidence_basis=corpus_basis,
                        paper_count=dom_cnt,
                        evidence_limitations=limits,
                        suggested_questions=[
                            f"Do findings established under {dominant} hold when checked against {neglected}?"
                        ],
                        verification_steps=[
                            f"Inspect full texts of the top '{dominant}' papers to verify whether '{neglected}' validation is truly absent.",
                        ],
                        metadata={"dominant": dominant, "neglected": neglected, "dominant_count": dom_cnt, "neglected_count": neg_cnt},
                    )
                )

    gaps.sort(key=lambda g: g.severity_score, reverse=True)
    return matrix, gaps

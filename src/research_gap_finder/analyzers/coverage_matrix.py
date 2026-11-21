"""Method x Context/Dataset/Domain coverage matrix and blind-spot detector.

Works across disciplines by combining:
1. Optional user-defined custom methods & contexts from topic.json
2. Broad cross-disciplinary method and study-context lexicons
3. Automatic phrase extraction from contextual cues ("using ...", "evaluated on ...")
4. OpenAlex concepts tagged on fetched papers
"""

from __future__ import annotations

import re
from collections import Counter

from ..models import CoverageMatrix, EvidenceQuote, GapItem, Paper, TopicConfig

# Cross-disciplinary method/approach patterns (label -> regex)
_METHOD_LEXICON: list[tuple[str, re.Pattern[str]]] = [
    ("Randomized Controlled Trial", re.compile(r"\b(?:randomized\s+controlled\s+trial|randomised\s+controlled\s+trial|rct)\b", re.I)),
    ("Meta-Analysis / Systematic Review", re.compile(r"\b(?:meta-analysis|systematic\s+review|scoping\s+review)\b", re.I)),
    ("Longitudinal / Cohort Study", re.compile(r"\b(?:longitudinal\s+(?:study|analysis|design)|cohort\s+study|panel\s+data)\b", re.I)),
    ("Qualitative / Ethnography / Interviews", re.compile(r"\b(?:qualitative\s+(?:study|analysis|interview)|ethnograph|semi-structured\s+interview|focus\s+group)\b", re.I)),
    ("Case Study", re.compile(r"\b(?:case\s+stud(?:y|ies))\b", re.I)),
    ("Survey / Questionnaire", re.compile(r"\b(?:survey\s+(?:study|data|instrument)|questionnaire|cross-sectional\s+survey)\b", re.I)),
    ("Causal Inference / Econometrics", re.compile(r"\b(?:causal\s+inference|difference-in-differences|instrumental\s+variable|propensity\s+score|regression\s+discontinuity)\b", re.I)),
    ("Simulation / Agent-Based Modeling", re.compile(r"\b(?:agent-based\s+model|monte\s+carlo|discrete-event\s+simulation|computational\s+simulation)\b", re.I)),
    ("Bayesian Modeling", re.compile(r"\b(?:bayesian\s+(?:network|inference|model|optimization|hierarchical))\b", re.I)),
    ("Reinforcement Learning", re.compile(r"\b(?:reinforcement\s+learning|rlhf|q-learning|policy\s+gradient|actor-critic)\b", re.I)),
    ("Retrieval-Augmented Generation (RAG)", re.compile(r"\b(?:retrieval[- ]augmented|rag\b)", re.I)),
    ("Fine-Tuning / LoRA / PEFT", re.compile(r"\b(?:fine-tun(?:ing|ed)|lora|parameter-efficient|instruction\s+tuning|peft)\b", re.I)),
    ("Prompting / Zero- & Few-Shot", re.compile(r"\b(?:zero-shot|few-shot|in-context\s+learning|chain-of-thought|prompt\s+engineering)\b", re.I)),
    ("Graph Neural Networks", re.compile(r"\b(?:graph\s+neural\s+network|gnn\b|knowledge\s+graph)\b", re.I)),
    ("Transformer / LLM", re.compile(r"\b(?:transformer|large\s+language\s+model|llm\b|bert\b|gpt-?\d)\b", re.I)),
    ("Diffusion / Generative Models", re.compile(r"\b(?:diffusion\s+model|generative\s+adversarial|variational\s+autoencoder|vae\b)\b", re.I)),
    ("Federated / Privacy-Preserving ML", re.compile(r"\b(?:federated\s+learning|differential\s+privacy|homomorphic\s+encryption)\b", re.I)),
    ("Explainable AI / Attribution", re.compile(r"\b(?:explainable\s+ai|xai\b|shap\b|lime\b|saliency\s+map|mechanistic\s+interpretability)\b", re.I)),
    ("Optimization / Heuristics", re.compile(r"\b(?:genetic\s+algorithm|evolutionary\s+algorithm|mixed-integer|convex\s+optimization|linear\s+programming)\b", re.I)),
    ("Statistical Regression", re.compile(r"\b(?:logistic\s+regression|linear\s+regression|cox\s+proportional|multilevel\s+modeling|structural\s+equation)\b", re.I)),
]

# Cross-disciplinary evaluation context / setting / population patterns
_CONTEXT_LEXICON: list[tuple[str, re.Pattern[str]]] = [
    ("Real-World / Field Deployment", re.compile(r"\b(?:real-world|in\s+the\s+wild|field\s+(?:study|trial|deployment)|production\s+environment|clinical\s+practice)\b", re.I)),
    ("Synthetic / Simulated Data", re.compile(r"\b(?:synthetic\s+(?:data|dataset|benchmark)|simulated\s+(?:data|environment)|controlled\s+lab)\b", re.I)),
    ("Low-Resource / Developing Context", re.compile(r"\b(?:low-resource|developing\s+countr|global\s+south|under-resourced|limited-resource|rural\s+(?:area|setting|communit))\b", re.I)),
    ("Multilingual / Non-English", re.compile(r"\b(?:multilingual|cross-lingual|non-english|bilingual|arabic|chinese|spanish|bengali|hindi|african\s+languages)\b", re.I)),
    ("Cross-Domain / Out-of-Distribution", re.compile(r"\b(?:cross-domain|out-of-distribution|domain\s+shift|external\s+validation|multi-center|multi-site|zero-shot\s+transfer)\b", re.I)),
    ("Longitudinal / Long-Term", re.compile(r"\b(?:longitudinal|long-term|multi-year|follow-up\s+period|temporal\s+shift|concept\s+drift)\b", re.I)),
    ("Adversarial / Noisy / Edge Cases", re.compile(r"\b(?:adversarial|noisy\s+(?:data|input|label)|corrupted|edge\s+case|stress\s+test|robustness\s+benchmark)\b", re.I)),
    ("Edge / Mobile / Low-Compute", re.compile(r"\b(?:edge\s+device|mobile\s+device|embedded\s+system|iot\b|on-device|low-latency|resource-constrained\s+hardware)\b", re.I)),
    ("Clinical / Healthcare Patients", re.compile(r"\b(?:clinical\s+(?:trial|cohort|setting|data)|patient\s+cohort|electronic\s+health\s+record|ehr\b|hospital\s+data)\b", re.I)),
    ("Pediatric / Elderly / Vulnerable", re.compile(r"\b(?:pediatric|children|adolescent|elderly|older\s+adult|geriatric|pregnant|minority\s+population)\b", re.I)),
    ("Multimodal (Text + Vision/Audio)", re.compile(r"\b(?:multimodal|vision-language|audio-visual|image-text|cross-modal)\b", re.I)),
    ("Human-in-the-Loop / User Study", re.compile(r"\b(?:user\s+study|human\s+evaluation|human-in-the-loop|expert\s+evaluation|clinician\s+review)\b", re.I)),
]

# Contextual cue to capture named datasets/benchmarks (e.g. "on HotpotQA", "ImageNet dataset")
_DATASET_CUE_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9\-]{2,22})\s+(?:dataset|benchmark|corpus|cohort|database|registry)\b"
)
_EVAL_ON_RE = re.compile(
    r"\b(?:evaluated|tested|validated|benchmarked)\s+on\s+(?:the\s+)?([A-Z][A-Za-z0-9\-]{2,22}(?:\s+[A-Z][A-Za-z0-9\-]{2,18})?)\b"
)
_IGNORE_DATASET_WORDS = frozenset(
    {"The", "This", "Our", "These", "Such", "Each", "Both", "Several", "Multiple", "Various", "Real", "Public", "Large", "Small", "New", "Existing", "Standard", "Clinical", "Medical", "Human"}
)

# Complementary context pairs for dominance/skew checks (over-represented -> under-represented)
_COMPLEMENTARY_AXES: list[tuple[str, str, str]] = [
    (
        "Synthetic / Simulated Data",
        "Real-World / Field Deployment",
        "Heavy reliance on synthetic/simulated evaluations with sparse real-world deployment validation",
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


def _extract_custom_matches(text: str, custom_terms: list[str]) -> set[str]:
    found: set[str] = set()
    lowered = text.lower()
    for term in custom_terms:
        cleaned = term.strip()
        if not cleaned:
            continue
        pattern = re.compile(r"\b" + re.escape(cleaned.lower()) + r"\b")
        if pattern.search(lowered):
            found.add(cleaned)
    return found


def _extract_named_datasets(text: str) -> set[str]:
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
    max_methods: int = 12,
    max_contexts: int = 12,
) -> tuple[CoverageMatrix, list[GapItem]]:
    """Build a Method x Context/Dataset coverage matrix and detect blind-spot gaps."""
    custom_methods = config.custom_methods if config else []
    custom_contexts = config.custom_contexts if config else []
    exclude = {t.strip().lower() for t in (config.exclude_terms if config else []) if t.strip()}

    paper_methods: dict[str, set[str]] = {}
    paper_contexts: dict[str, set[str]] = {}
    method_df: Counter[str] = Counter()
    context_df: Counter[str] = Counter()
    dataset_counts: Counter[str] = Counter()

    for paper in papers:
        # Exclude References section from matrix counts so cited methods aren't misattributed
        non_ref_parts = [
            txt for sec, txt in paper.sections.items() if sec != "references"
        ]
        corpus_text = "\n".join([paper.title, paper.abstract] + non_ref_parts)

        methods: set[str] = set()
        contexts: set[str] = set()

        # 1. Custom taxonomy terms (highest priority)
        methods.update(_extract_custom_matches(corpus_text, custom_methods))
        contexts.update(_extract_custom_matches(corpus_text, custom_contexts))

        # 2. Built-in cross-disciplinary lexicons
        for label, pat in _METHOD_LEXICON:
            if label.lower() not in exclude and pat.search(corpus_text):
                methods.add(label)
        for label, pat in _CONTEXT_LEXICON:
            if label.lower() not in exclude and pat.search(corpus_text):
                contexts.add(label)

        # 3. Named benchmarks / datasets mined from text
        ds_hits = _extract_named_datasets(corpus_text)
        for ds in ds_hits:
            if ds.lower() not in exclude:
                dataset_counts[ds] += 1
                contexts.add(ds)

        paper_methods[paper.paper_id] = methods
        paper_contexts[paper.paper_id] = contexts
        for m in methods:
            method_df[m] += 1
        for c in contexts:
            context_df[c] += 1

    # Keep recurring items (or custom items with >= 1 hit) so matrix stays crisp
    custom_m_set = {m.strip() for m in custom_methods}
    custom_c_set = {c.strip() for c in custom_contexts}
    min_df = 2 if len(papers) >= 5 else 1

    selected_methods = [
        m for m, cnt in method_df.most_common()
        if (cnt >= min_df or m in custom_m_set)
    ][:max_methods]

    selected_contexts = [
        c for c, cnt in context_df.most_common()
        if (cnt >= min_df or c in custom_c_set)
    ][:max_contexts]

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
    )

    gaps: list[GapItem] = []
    n_papers = max(len(papers), 1)
    min_cell_support = 2 if len(papers) >= 4 else 1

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
                # Score rises when both axes are popular independently yet never combined
                expected = (m_sup * c_sup) / n_papers
                score = min(94.0, 42.0 + expected * 14.0 + min(m_sup + c_sup, 14) * 2.2)
                zero_cells.append((score, m, c, m_sup, c_sup))

    zero_cells.sort(key=lambda item: item[0], reverse=True)
    for score, method, context, m_sup, c_sup in zero_cells[:8]:
        evidence: list[EvidenceQuote] = []
        for pid in method_papers[method][:2]:
            p = paper_lookup[pid]
            evidence.append(
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="matrix:method",
                    quote=f"Uses '{method}' (0/{m_sup} papers with this method evaluate '{context}').",
                    source=p.source,
                    url=p.url,
                )
            )
        for pid in context_papers[context][:2]:
            p = paper_lookup[pid]
            evidence.append(
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="matrix:context",
                    quote=f"Covers '{context}' (0/{c_sup} papers in this context apply '{method}').",
                    source=p.source,
                    url=p.url,
                )
            )

        confidence = "high" if (m_sup >= 3 and c_sup >= 3) else ("medium" if (m_sup >= 2 and c_sup >= 2) else "low")
        gaps.append(
            GapItem(
                gap_id="",
                category="coverage_blind_spot",
                title=f"Untested combination: {method} x {context}",
                summary=(
                    f"'{method}' appears in {m_sup}/{len(papers)} papers and '{context}' appears in "
                    f"{c_sup}/{len(papers)} papers, yet 0 papers in this corpus evaluate them together."
                ),
                severity_score=round(score, 1),
                confidence=confidence,
                facet="Coverage Blind Spot",
                paper_count=m_sup + c_sup,
                evidence=evidence,
                suggested_questions=[
                    f"How does {method} perform when evaluated under {context}, and what new failure modes emerge compared to standard settings?"
                ],
                verification_steps=[
                    f"Run a targeted search for '\"{method}\" AND \"{context}\"' in OpenAlex/Google Scholar to verify the intersection is truly unstudied outside this sample.",
                    "Confirm whether combining them is methodologically valid or blocked by a known incompatibility.",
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

    # 2. Detect complementary-setting skew (e.g., Synthetic dominates Real-World)
    if len(papers) >= 5:
        for dominant, neglected, rationale in _COMPLEMENTARY_AXES:
            dom_cnt = context_df.get(dominant, 0) or method_df.get(dominant, 0)
            neg_cnt = context_df.get(neglected, 0)
            if dom_cnt >= 3 and neg_cnt <= max(1, int(dom_cnt * 0.2)):
                skew_score = min(88.0, 52.0 + (dom_cnt - neg_cnt) * 4.5)
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="coverage_blind_spot",
                        title=f"Setting imbalance: '{neglected}' severely under-tested vs. '{dominant}'",
                        summary=(
                            f"{rationale}. Found {dom_cnt} papers matching '{dominant}' vs. only "
                            f"{neg_cnt} matching '{neglected}' across {len(papers)} papers."
                        ),
                        severity_score=round(skew_score, 1),
                        confidence="medium" if len(papers) >= 8 else "low",
                        facet="Real-World & Ecological Validity",
                        paper_count=dom_cnt,
                        suggested_questions=[
                            f"Do findings established under {dominant} hold when replicated in {neglected}?"
                        ],
                        verification_steps=[
                            f"Check if full texts of the {dom_cnt} '{dominant}' papers contain unmentioned '{neglected}' experiments.",
                        ],
                        metadata={"dominant": dominant, "neglected": neglected, "dominant_count": dom_cnt, "neglected_count": neg_cnt},
                    )
                )

    gaps.sort(key=lambda g: g.severity_score, reverse=True)
    return matrix, gaps

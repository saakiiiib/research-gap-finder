"""Pure-stdlib academic text processing, sentence splitting, TF-IDF, and facet classification."""

from __future__ import annotations

import math
import re
from collections import Counter

from ..normalize import normalize_scientific_text

# Abbreviations that should not trigger sentence boundaries
_ABBREV_RE = re.compile(
    r"\b(?:et\s+al|e\.g|i\.e|vs|etc|fig|figs|eq|eqs|sec|secs|tab|ref|refs|dr|prof|mr|ms|mrs|no|vol|pp|st|cf|approx)\.",
    re.IGNORECASE,
)
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\"'])")
_WORD_RE = re.compile(r"[a-z][a-z0-9\-]{2,}")

# Signals indicating a sentence is discussing prior/background literature rather than the paper's own method
_BACKGROUND_MENTION_RE = re.compile(
    r"(?:"
    r"\b(?:prior|previous|earlier|existing|other|recent)\s+(?:work|works|studies|research|authors?|papers?|reviews?|literature)\b|"
    r"\b(?:in\s+the\s+literature|literature\s+review|reviewed\s+by|as\s+reviewed\s+in|has\s+been\s+(?:widely|extensively|previously)\s+(?:studied|reviewed|explored|reported))|"
    r"\b(?:for\s+example|e\.g\.,|such\s+as|including\s+applications?\s+in|applications?\s+ranging\s+from)\b|"
    r"\bet\s+al\.|"
    r"\[\d+(?:\s*[-,\u2013]\s*\d+)*\]"
    r")",
    re.IGNORECASE,
)

# Signals indicating the sentence is describing the paper's own active contribution/method
_ACTIVE_USAGE_RE = re.compile(
    r"\b(?:"
    r"(?:we|this\s+(?:study|paper|work|article|research)|our\s+(?:study|work|model|method|framework|approach|simulation|analysis|dataset|design))\s+"
    r"(?:use|used|using|apply|applied|employ|employed|train|trained|develop|developed|propose|proposed|simulate|simulated|optimize|optimized|evaluate|evaluated|investigate|investigated|perform|performed|conduct|conducted|combine|combined|integrate|integrated|build|built|design|designed|demonstrate|demonstrated|introduce|introduced)|"
    r"is\s+(?:simulated|modeled|modelled|trained|optimized|evaluated|investigated|performed|conducted)\s+(?:using|via|with|in|through)|"
    r"are\s+(?:simulated|modeled|modelled|trained|optimized|evaluated|investigated|performed|conducted)\s+(?:using|via|with|in|through)"
    r")\b",
    re.IGNORECASE,
)

STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "can", "could", "may", "might", "must",
        "will", "would", "should", "shall", "into", "onto", "upon", "about", "above",
        "below", "between", "among", "through", "during", "before", "after", "under",
        "over", "such", "than", "then", "there", "these", "those", "their", "them",
        "they", "our", "your", "his", "her", "its", "also", "more", "most", "less",
        "many", "much", "some", "any", "all", "both", "each", "other", "another",
        "only", "still", "even", "very", "well", "just", "however", "although",
        "though", "while", "whereas", "because", "since", "therefore", "thus", "hence",
        "furthermore", "moreover", "additionally", "finally", "first", "second", "third",
        "one", "two", "three", "four", "five", "new", "used", "using", "use", "based",
        "paper", "study", "studies", "work", "works", "approach", "approaches", "method",
        "methods", "model", "models", "result", "results", "finding", "findings",
        "show", "shows", "shown", "demonstrate", "demonstrates", "propose", "proposed",
        "present", "presented", "analysis", "research", "existing", "current", "prior",
        "previous", "recent", "future", "limit", "limited", "limitation", "limitations",
        "gap", "gaps", "remains", "remain", "remaining", "open", "question", "questions",
        "challenge", "challenges", "problem", "problems", "issue", "issues", "need",
        "needs", "needed", "further", "investigate", "investigation", "explore",
        "exploration", "important", "significant", "significantly", "across", "within",
        "without", "often", "usually", "mostly", "primarily", "largely", "especially",
        "particularly", "specifically", "including", "include", "includes", "different",
        "various", "several", "multiple", "single", "due", "given", "whether", "when",
        "where", "which", "who", "whom", "whose", "what", "how", "why", "being", "been",
        "does", "did", "doing", "done", "make", "makes", "made", "take", "takes",
        "taken", "provide", "provides", "provided", "allow", "allows", "enable",
        "enables", "perform", "performs", "performed", "evaluate", "evaluated",
        "evaluation", "consider", "considered", "considering", "focus", "focused",
        "address", "addressed", "addressing", "improve", "improved", "improvement",
        "better", "high", "higher", "low", "lower", "large", "small", "number",
        "set", "data", "well", "known", "unknown", "lack", "lacks", "lacking",
    }
)

# General, discipline-agnostic academic gap facets (domain-specific facets belong in optional profiles)
FACET_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    (
        "Generalization & Domain Transfer",
        ("generaliz", "out-of-distribution", "ood", "domain shift", "transfer", "unseen", "cross-domain", "external validity", "single-center", "single site", "overfit"),
    ),
    (
        "Data & Annotation Scarcity",
        ("sample size", "small sample", "dataset", "labeled data", "annotation", "ground truth", "data scarcity", "imbalanced", "missing data", "noisy label", "low-resource", "corpus"),
    ),
    (
        "Scalability & Compute Efficiency",
        ("scalab", "computational", "latency", "memory", "inference cost", "runtime", "overhead", "efficiency", "large-scale", "real-time", "resource-constrained", "edge device"),
    ),
    (
        "Causality & Theoretical Foundation",
        ("causal", "correlat", "confound", "theoretical", "proof", "convergence", "mechanism", "identifiab", "assumption", "endogeneity", "reverse causality"),
    ),
    (
        "Fairness, Bias & Safety",
        ("bias", "fairness", "hallucinat", "safety", "privacy", "ethical", "adversarial", "robustness", "toxicity", "demographic", "equity", "harm", "security"),
    ),
    (
        "Real-World & Ecological Validity",
        ("real-world", "clinical", "deployment", "in the wild", "laboratory", "controlled setting", "synthetic", "simulation", "ecological validity", "practical", "field study", "prospective"),
    ),
    (
        "Evaluation & Benchmarking",
        ("benchmark", "metric", "evaluation", "reproducib", "human evaluation", "baseline", "ablation", "standardized", "inter-rater", "ground-truth"),
    ),
    (
        "Longitudinal & Temporal Validity",
        ("longitudinal", "long-term", "follow-up", "cross-sectional", "temporal", "drift", "short-term", "over time", "historical", "snapshot"),
    ),
    (
        "Multilingual & Cross-Cultural Coverage",
        ("multilingual", "english-only", "cross-lingual", "non-english", "cultural", "western", "low-resource language", "regional", "developing countr", "global south"),
    ),
    (
        "Interpretability & Transparency",
        ("interpretab", "explainab", "black-box", "transparency", "auditab", "trust", "opaque"),
    ),
]


def is_background_citation_sentence(sentence: str) -> bool:
    """Return True if a sentence reads as a literature-background mention rather than the paper's own method."""
    if not sentence:
        return False
    if _ACTIVE_USAGE_RE.search(sentence):
        return False
    return bool(_BACKGROUND_MENTION_RE.search(sentence))


def split_sentences(text: str) -> list[str]:
    """Split academic text into clean sentences while preserving abbreviations."""
    if not text or not text.strip():
        return []
    protected = _ABBREV_RE.sub(lambda m: m.group(0).replace(".", "<DOT>"), text)
    protected = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", protected)
    protected = re.sub(r"\b([A-Z])\.(\s+[A-Z]\.)", r"\1<DOT>\2", protected)

    sentences: list[str] = []
    for paragraph in re.split(r"\n{2,}", protected):
        flat = re.sub(r"\s+", " ", paragraph).strip()
        if not flat:
            continue
        for chunk in _SENT_SPLIT_RE.split(flat):
            restored = chunk.replace("<DOT>", ".").strip()
            if len(restored) < 35 or len(restored) > 900:
                continue
            alpha_ratio = sum(ch.isalpha() for ch in restored) / max(len(restored), 1)
            if alpha_ratio < 0.55:
                continue
            sentences.append(restored)
    return sentences


_NO_STEM_WORDS: frozenset[str] = frozenset(
    {
        "nothing", "something", "everything", "anything", "during", "using",
        "meaning", "finding", "setting", "training", "testing", "learning",
        "reasoning", "prompting", "tuning", "ranking", "scaling", "modeling",
        "weaknesses", "processes", "analyses", "biases", "cases", "phases",
    }
)

_DISPLAY_EXTRA_STOPWORDS: frozenset[str] = frozenset(
    {
        "nothing", "something", "certain", "several", "various", "particular",
        "making", "leading", "based", "given", "using", "suggest", "suggests",
        "hope", "hopes", "conclude", "concludes", "discussion", "overview",
        "advantage", "advantages", "strength", "strengths", "weakness", "weaknesses",
        "avenue", "avenues", "direction", "directions", "insight", "insights",
        "person", "people", "thing", "things", "process", "processes",
    }
)


def tokenize_content(text: str, extra_stopwords: set[str] | None = None) -> list[str]:
    """Extract informative lowercase content tokens for similarity and clustering."""
    norm = normalize_scientific_text(text).lower()
    sw = STOPWORDS if not extra_stopwords else STOPWORDS | extra_stopwords
    tokens: list[str] = []
    for tok in _WORD_RE.findall(norm):
        cleaned = tok.strip("-")
        if len(cleaned) < 3 or cleaned in sw:
            continue
        if cleaned not in _NO_STEM_WORDS:
            if cleaned.endswith("ies") and len(cleaned) > 5:
                cleaned = cleaned[:-3] + "y"
            elif cleaned.endswith("ses") and len(cleaned) > 5:
                cleaned = cleaned[:-2]
            elif cleaned.endswith("s") and not cleaned.endswith(("ss", "us", "is")) and len(cleaned) > 4:
                cleaned = cleaned[:-1]
        if cleaned not in sw:
            tokens.append(cleaned)
    return tokens


def build_tfidf_vectors(docs: list[str]) -> list[dict[str, float]]:
    """Compute L2-normalized TF-IDF vectors (unigrams + bigrams) for a list of strings."""
    tokenized: list[list[str]] = []
    df: Counter[str] = Counter()

    for doc in docs:
        unigrams = tokenize_content(doc)
        bigrams = [f"{unigrams[i]}_{unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
        terms = unigrams + bigrams
        tokenized.append(terms)
        for term in set(terms):
            df[term] += 1

    n_docs = max(len(docs), 1)
    vectors: list[dict[str, float]] = []
    for terms in tokenized:
        tf = Counter(terms)
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for term, count in tf.items():
            idf = math.log((n_docs + 1) / (df[term] + 1)) + 1.0
            weight = (1.0 + math.log(count)) * idf
            vec[term] = weight
            norm_sq += weight * weight
        norm = math.sqrt(norm_sq) or 1.0
        vectors.append({k: v / norm for k, v in vec.items()})
    return vectors


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    """Compute cosine similarity between two normalized sparse TF-IDF dicts."""
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    return sum(val * vec_b.get(term, 0.0) for term, val in vec_a.items())


def classify_gap_facet(
    text: str,
    extra_facets: dict[str, list[str]] | None = None,
) -> str:
    """Assign the best-matching research gap facet based on core + optional profile cues."""
    lowered = normalize_scientific_text(text).lower()
    best_facet = "Domain-Specific / Methodological"
    best_hits = 0

    candidates: list[tuple[str, tuple[str, ...] | list[str]]] = list(FACET_KEYWORDS)
    if extra_facets:
        for facet_name, kws in extra_facets.items():
            candidates.append((facet_name, kws))

    for facet, keywords in candidates:
        hits = sum(1 for kw in keywords if kw.lower() in lowered)
        if hits > best_hits:
            best_hits = hits
            best_facet = facet
    return best_facet


def top_shared_terms(texts: list[str], limit: int = 4) -> list[str]:
    """Return clean, readable representative terms across a cluster of sentences."""
    sw = STOPWORDS | _DISPLAY_EXTRA_STOPWORDS
    counts: Counter[str] = Counter()
    for txt in texts:
        norm = normalize_scientific_text(txt).lower()
        words = {
            w.strip("-")
            for w in _WORD_RE.findall(norm)
            if len(w.strip("-")) >= 4 and w.strip("-") not in sw and not w.isdigit()
        }
        counts.update(words)
    return [term for term, _ in counts.most_common(limit)]


def truncate_quote(sentence: str, max_len: int = 340) -> str:
    """Clean whitespace and trim very long quotes neatly on a word boundary."""
    cleaned = re.sub(r"\s+", " ", sentence).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."

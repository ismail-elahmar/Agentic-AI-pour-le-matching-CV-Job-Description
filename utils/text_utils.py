import re
import unicodedata

STOPWORDS = {
    "de", "du", "des", "la", "le", "les", "l", "d", "en", "et", "a",
    "au", "aux", "un", "une", "par", "pour", "dans",
    "of", "the", "and", "in", "at", "for",
}


def normalize(text) -> str:
    """minuscules, sans accents, sans ponctuation."""

    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = re.sub(r"[^a-z0-9+#]+", " ", text)
    return text.strip()


def tokens(text) -> list[str]:
    return [
        t for t in normalize(text).split()
        if t not in STOPWORDS and (len(t) > 1 or t.isdigit())
    ]


def coverage(claim: str, line: str) -> float:
    """Part des mots de `claim` qui apparaissent dans `line` (0.0 à 1.0)."""

    claim_tokens = set(tokens(claim))

    if not claim_tokens:
        return 0.0

    return len(claim_tokens & set(tokens(line))) / len(claim_tokens)


def best_line(claim: str, lines: list[str]):
    """Retourne (meilleure_ligne, score)."""

    best, best_score = None, 0.0

    for line in lines:
        score = coverage(claim, line)
        if score > best_score:
            best, best_score = line, score

    return best, best_score


def flatten_json(node, key: str = "") -> list[str]:
    """Transforme un JSON de CV en lignes de texte lisibles
    (une ligne par objet : 'degree: Licence | institution: ...')."""

    lines: list[str] = []

    if isinstance(node, dict):

        scalars = [
            f"{k}: {v}"
            for k, v in node.items()
            if isinstance(v, (str, int, float))
            and not isinstance(v, bool)
            and str(v).strip()
        ]

        if scalars:
            lines.append(" | ".join(scalars))

        for k, v in node.items():
            if isinstance(v, (dict, list)):
                lines.extend(flatten_json(v, k))

    elif isinstance(node, list):

        for item in node:
            if isinstance(item, (dict, list)):
                lines.extend(flatten_json(item, key))
            elif str(item).strip():
                lines.append(f"{key}: {item}" if key else str(item))

    return lines
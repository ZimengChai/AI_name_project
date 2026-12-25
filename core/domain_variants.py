import re

from pypinyin import Style, lazy_pinyin


def normalize_domain_label(text: str) -> str:
    """Keep only characters that are valid inside a domain label."""
    text = text.lower().strip().replace("_", "-")
    text = re.sub(r"[^a-z0-9-]", "", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text[:63]


def build_domain_variants(name: str) -> list[dict[str, str]]:
    full_pinyin = "".join(lazy_pinyin(name))
    initials = "".join(lazy_pinyin(name, style=Style.FIRST_LETTER))

    candidates = [
        {"type": "full_pinyin", "label": normalize_domain_label(full_pinyin)},
        {"type": "initials", "label": normalize_domain_label(initials)},
        {"type": "raw", "label": normalize_domain_label(name)},
    ]

    seen: set[str] = set()
    result: list[dict[str, str]] = []
    for item in candidates:
        label = item["label"]
        if not label or label in seen:
            continue
        seen.add(label)
        result.append(item)

    return result

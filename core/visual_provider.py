from hashlib import sha256
from urllib.parse import quote


POLLINATIONS_IMAGE_ENDPOINT = "https://image.pollinations.ai/prompt"

STYLE_PRESETS = {
    "minimal": "minimal geometric vector logo, clean lines, refined spacing, modern sans-serif brand system",
    "科技": "futuristic technology logo, precise geometry, blue and silver accents, digital product identity",
    "tech": "futuristic technology logo, precise geometry, blue and silver accents, digital product identity",
    "国风": "modern Chinese aesthetic logo, elegant brush-inspired geometry, jade and ink accents",
    "chinese": "modern Chinese aesthetic logo, elegant brush-inspired geometry, jade and ink accents",
    "高端": "premium luxury logo, restrained gold and charcoal palette, elegant boutique identity",
    "luxury": "premium luxury logo, restrained gold and charcoal palette, elegant boutique identity",
    "可爱": "friendly playful logo, soft rounded shapes, warm color accents, approachable consumer brand",
    "cute": "friendly playful logo, soft rounded shapes, warm color accents, approachable consumer brand",
    "环保": "eco-friendly logo, natural green palette, leaf and growth symbolism, sustainable brand identity",
    "eco": "eco-friendly logo, natural green palette, leaf and growth symbolism, sustainable brand identity",
}

MOTIF_HINTS = {
    "禾": "grain, harvest, natural growth",
    "森": "forest, vitality, green ecosystem",
    "木": "wood, craft, stability",
    "水": "water, flow, clarity",
    "云": "cloud, lightness, digital service",
    "星": "star, aspiration, guidance",
    "光": "light, innovation, clarity",
    "智": "intelligence, neural pattern, precision",
    "新": "renewal, forward movement",
    "安": "trust, protection, calm",
    "雅": "elegance, cultural refinement",
    "萌": "warmth, cuteness, friendliness",
    "宠": "pet care, companionship",
    "绿": "sustainability, fresh nature",
    "源": "origin, source, continuity",
}

SLOGAN_TEMPLATES = {
    "科技": "让{name}，把灵感变成增长。",
    "tech": "让{name}，把灵感变成增长。",
    "国风": "{name}，东方意蕴的新表达。",
    "chinese": "{name}，东方意蕴的新表达。",
    "高端": "{name}，为珍贵选择而生。",
    "luxury": "{name}，为珍贵选择而生。",
    "可爱": "{name}，把喜欢变得更简单。",
    "cute": "{name}，把喜欢变得更简单。",
    "环保": "{name}，与自然一起向前。",
    "eco": "{name}，与自然一起向前。",
    "minimal": "{name}，清晰表达每一种可能。",
}


def _style_description(style: str) -> str:
    normalized = style.strip().lower()
    return STYLE_PRESETS.get(style.strip()) or STYLE_PRESETS.get(normalized) or (
        f"{style.strip()} visual style, professional brand identity"
    )


def _motif_description(name: str) -> str:
    hints = []
    for char in name:
        hint = MOTIF_HINTS.get(char)
        if hint and hint not in hints:
            hints.append(hint)
    if hints:
        return "; ".join(hints)
    return "abstract symbol inspired by the brand meaning, memorable and commercially usable"


def _stable_seed(name: str, style: str) -> int:
    digest = sha256(f"{name}:{style}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def build_visual_prompt(name: str, style: str) -> str:
    style_desc = _style_description(style)
    motif_desc = _motif_description(name)
    return (
        f"Professional logo concept for a brand named {name}. "
        f"Visual meaning cues: {motif_desc}. "
        f"Style: {style_desc}. "
        "Create a centered vector-style logo mark on a clean white background, "
        "balanced composition, strong silhouette, scalable icon, polished brand presentation, "
        "no mockup, no photo realism, no tiny details, no watermark, no extra text."
    )


def build_slogan(name: str, style: str) -> str:
    normalized = style.strip().lower()
    template = SLOGAN_TEMPLATES.get(style.strip()) or SLOGAN_TEMPLATES.get(normalized)
    if not template:
        template = "{name}，让名字先被记住。"
    return template.format(name=name)


def build_visual_package(name: str, style: str) -> dict:
    prompt = build_visual_prompt(name, style)
    seed = _stable_seed(name, style)
    encoded_prompt = quote(prompt)
    image_url = (
        f"{POLLINATIONS_IMAGE_ENDPOINT}/{encoded_prompt}"
        f"?width=1024&height=1024&model=flux&seed={seed}&nologo=true"
    )

    return {
        "name": name,
        "style": style,
        "slogan": build_slogan(name, style),
        "image_url": image_url,
        "prompt": prompt,
        "package": [
            "Logo concept image URL",
            "Brand visual prompt",
            "Launch slogan",
            "Style direction summary",
        ],
    }

import asyncio
import os
from typing import Any

import httpx

from core.domain_variants import build_domain_variants


WHOISXML_API_URL = "https://domain-availability.whoisxmlapi.com/api/v1"
WHOISXML_API_KEY = os.getenv("WHOISXML_API_KEY", "")
ALLOWED_TLDS = {"com", "cn", "ai"}


def _parse_availability(payload: dict[str, Any]) -> tuple[bool | None, str]:
    info = payload.get("DomainInfo") or payload.get("domainInfo") or payload
    raw_status = (
        info.get("domainAvailability")
        or info.get("domain_availability")
        or info.get("availability")
        or "UNKNOWN"
    )
    status = str(raw_status).upper()

    if status == "AVAILABLE":
        return True, status
    if status in {"UNAVAILABLE", "REGISTERED"}:
        return False, status
    return None, status


async def check_domain_api(domain: str) -> dict[str, Any]:
    if not WHOISXML_API_KEY:
        return {
            "domain": domain,
            "available": None,
            "status": "MISSING_API_KEY",
            "provider": "whoisxmlapi",
            "error": "WHOISXML_API_KEY is not configured",
        }

    async with httpx.AsyncClient(timeout=8) as client:
        response = await client.get(
            WHOISXML_API_URL,
            params={
                "apiKey": WHOISXML_API_KEY,
                "domainName": domain,
                "credits": "DA",
                "outputFormat": "JSON",
            },
        )
        response.raise_for_status()
        payload = response.json()

    available, status = _parse_availability(payload)
    return {
        "domain": domain,
        "available": available,
        "status": status,
        "provider": "whoisxmlapi",
    }


async def check_domain_matrix(name: str, tlds: list[str]) -> dict[str, Any]:
    variants = build_domain_variants(name)
    normalized_tlds = [
        tld.lower().lstrip(".") for tld in tlds if tld.lower().lstrip(".") in ALLOWED_TLDS
    ]

    jobs = []
    meta = []
    for variant in variants:
        for tld in normalized_tlds:
            domain = f"{variant['label']}.{tld}"
            jobs.append(check_domain_api(domain))
            meta.append(
                {
                    "domain": domain,
                    "variant": variant["type"],
                    "tld": tld,
                }
            )

    results = await asyncio.gather(*jobs, return_exceptions=True)

    matrix = []
    for item, item_meta in zip(results, meta):
        if isinstance(item, Exception):
            matrix.append(
                {
                    **item_meta,
                    "available": None,
                    "status": "ERROR",
                    "provider": "whoisxmlapi",
                    "error": str(item),
                }
            )
            continue

        matrix.append(
            {
                **item_meta,
                "available": item["available"],
                "status": item["status"],
                "provider": item["provider"],
                "error": item.get("error"),
            }
        )

    return {
        "base": name,
        "variants": [variant["label"] for variant in variants],
        "matrix": matrix,
    }

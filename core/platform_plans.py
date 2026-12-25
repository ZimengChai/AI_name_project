from dataclasses import dataclass


@dataclass(frozen=True)
class PlatformPlan:
    code: str
    name: str
    price_cents: int
    name_limit: int
    analysis_level: str
    includes_image: bool
    unlimited: bool = False
    duration_days: int | None = None


PLAN_CATALOG: dict[str, PlatformPlan] = {
    "basic_once": PlatformPlan(
        code="basic_once",
        name="基础单次",
        price_cents=1880,
        name_limit=5,
        analysis_level="basic",
        includes_image=False,
    ),
    "selected": PlatformPlan(
        code="selected",
        name="精选套餐",
        price_cents=8800,
        name_limit=10,
        analysis_level="detailed",
        includes_image=False,
    ),
    "vip_custom": PlatformPlan(
        code="vip_custom",
        name="VIP定制",
        price_cents=18800,
        name_limit=10,
        analysis_level="detailed",
        includes_image=True,
    ),
    "monthly": PlatformPlan(
        code="monthly",
        name="超值月卡",
        price_cents=28800,
        name_limit=10,
        analysis_level="detailed",
        includes_image=True,
        unlimited=True,
        duration_days=30,
    ),
    "distributor_premium": PlatformPlan(
        code="distributor_premium",
        name="推广员尊享套餐",
        price_cents=8800,
        name_limit=0,
        analysis_level="basic",
        includes_image=False,
    ),
}


FREE_TEXT_NAME_CALLS = 3


def yuan_from_cents(cents: int) -> float:
    return cents / 100

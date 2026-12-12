
from typing import Literal
from pydantic import BaseModel


class Insight(BaseModel):
    claim: str
    category: str
    metric: Literal["CTR", "CVR", "orders", "revenue"]
    segment_a: str
    segment_b: str
    value_a: float
    value_b: float
    lift: float
    query_id: str


class InsightReport(BaseModel):
    insights: list[Insight]


class CampaignBrief(BaseModel):
    category: Literal["FMCG", "Fashion"]
    objective_en: str
    objective_th: str
    audience_en: str
    audience_th: str
    strategy_en: str
    strategy_th: str
    schedule_en: str
    schedule_th: str
    voucher_strategy_en: str
    voucher_strategy_th: str
    execution_en: str
    execution_th: str
    kpi: str
    insight_ids: list[str]


class ContentHook(BaseModel):
    category: Literal["FMCG", "Fashion"]
    product_id: str
    voucher_id: str
    insight_id: str
    format: Literal["short_video", "livestream"]
    hook_en: str
    hook_th: str
    cta_en: str
    cta_th: str


class BriefReport(BaseModel):
    campaign_briefs: list[CampaignBrief]
    hooks: list[ContentHook]

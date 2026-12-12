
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

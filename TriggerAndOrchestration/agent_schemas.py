"""Pydantic output contracts exchanged between orchestration agents.

Kept flat on purpose: OpenAI's strict JSON-schema structured-output mode
(used via `.with_structured_output(...)`) handles deeply nested `Optional`
fields poorly, so every model here is a single level of lists/dicts.
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class RetrievedExample(BaseModel):
    brd_doc_id: str
    trd_doc_id: str
    domain: str
    regulatory_context: List[str] = Field(default_factory=list)
    budget_tier: str
    timeline_weeks: Optional[int] = None
    primary_tech: List[str] = Field(default_factory=list)
    brd_text: str
    trd_text: str
    score: float


class PlanningPhase(BaseModel):
    name: str
    description: str


class PlanningOutput(BaseModel):
    objectives: List[str]
    phases: List[PlanningPhase]
    assumptions: List[str]
    citations: List[str] = Field(default_factory=list)


class SchedulingPhase(BaseModel):
    name: str
    duration_weeks: int
    deliverable: str


class SchedulingOutput(BaseModel):
    phases: List[SchedulingPhase]
    total_weeks: int
    citations: List[str] = Field(default_factory=list)


class ArchitectureComponent(BaseModel):
    name: str
    description: str


class ArchitectureOutput(BaseModel):
    components: List[ArchitectureComponent]
    data_flow_summary: str
    key_decisions: List[str]
    citations: List[str] = Field(default_factory=list)


class PoCOutput(BaseModel):
    objective: str
    duration_weeks: int
    in_scope: List[str]
    out_of_scope: List[str]
    success_criteria: List[str]
    citations: List[str] = Field(default_factory=list)


class TechStackRecommendation(BaseModel):
    layer: str
    technology: str
    justification: str


class TechStackOutput(BaseModel):
    recommendations: List[TechStackRecommendation]
    citations: List[str] = Field(default_factory=list)


Badge = Literal["Green", "Amber", "Red"]


class ArtifactReview(BaseModel):
    badge: Badge
    feedback: str


class CriticReview(BaseModel):
    planning: ArtifactReview
    scheduling: ArtifactReview
    architecture: ArtifactReview
    poc: ArtifactReview
    techstack: ArtifactReview
    overall_badge: Badge
    overall_feedback: str


class FinalReport(BaseModel):
    doc_id: str
    generated_at: str
    validation_result: dict
    retrieved_sources: List[dict]
    planning_output: dict
    scheduling_output: dict
    architecture_output: dict
    poc_output: dict
    techstack_output: dict
    critic_review: dict

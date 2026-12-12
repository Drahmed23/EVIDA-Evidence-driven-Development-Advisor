from __future__ import annotations
from datetime import datetime, timezone
from typing import Literal, Optional, List
from pydantic import BaseModel, Field

ModuleID = Literal["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10"]
PriorityLevel = Literal["high", "medium", "low", "unknown"]


class ProjectContext(BaseModel):
    id: str = "proj_001"
    objective: Optional[str] = None
    success_metrics: List[str] = Field(default_factory=list)
    intervention_type: Optional[str] = None
    stage: Optional[Literal[
        "discovery", "preclinical_or_design", "clinical_or_pilot",
        "deployment_planning", "post_rollout", "unknown"
    ]] = "unknown"
    population: Optional[str] = None
    setting: Optional[str] = None
    constraints: dict = Field(default_factory=dict)  # budget, deadline, capacity
    stakeholder_roles: List[str] = Field(default_factory=list)
    data_readiness: Literal["unknown", "poor", "partial", "ready"] = "unknown"
    impact_assessment_mode: Optional[Literal["forward", "inverse", "both"]] = None


class EvidenceItem(BaseModel):
    id: str  # e.g., EV-001
    claim: str
    source_id: Optional[str] = None
    status: Literal["observed", "extrapolated", "expert_judgment", "superseded"] = "observed"
    quality_note: Optional[str] = None
    context: Optional[str] = None
    date: Optional[str] = None
    limitations: Optional[str] = None


class AssumptionItem(BaseModel):
    id: str  # e.g., AS-001
    statement: str
    rationale: Optional[str] = None
    plausible_range: Optional[str] = None
    uncertainty: PriorityLevel = "unknown"
    sensitivity_status: Literal["untested", "tested", "invalidated"] = "untested"


class GapItem(BaseModel):
    id: str  # e.g., GAP-001
    question: str
    decision_relevance: str
    mandatory: bool = False  # safety, ethics, or authorization
    priority: PriorityLevel = "unknown"
    rationale: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)  # linked EV/AS IDs
    status: Literal["open", "in_progress", "resolved", "deferred", "needs_review"] = "open"


class ActionItem(BaseModel):
    id: str  # e.g., ACT-001
    gap_ids: List[str] = Field(default_factory=list)
    method: str
    required_inputs: List[str] = Field(default_factory=list)
    owner_role: Optional[str] = None
    time_estimate: Optional[str] = None
    status: Literal["proposed", "approved", "completed", "deferred", "needs_review"] = "proposed"
    expected_output: Optional[str] = None


class DecisionItem(BaseModel):
    id: str  # e.g., DEC-001
    options: List[str] = Field(default_factory=list)
    recommendation: Optional[str] = None
    rationale: Optional[str] = None
    evidence_ids: List[str] = Field(default_factory=list)
    assumption_ids: List[str] = Field(default_factory=list)
    human_status: Literal["pending_confirmation", "confirmed", "rejected", "needs_review"] = "pending_confirmation"
    revisit_triggers: List[str] = Field(default_factory=list)


class SessionMeta(BaseModel):
    active_modules: List[ModuleID] = Field(default_factory=lambda: ["M1"])
    pending_questions: List[str] = Field(default_factory=list)
    revision: int = 1
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    model_version: str = "unconfigured"
    prompt_version: str = "v1.1"


class ProjectState(BaseModel):
    project: ProjectContext = Field(default_factory=ProjectContext)
    evidence: List[EvidenceItem] = Field(default_factory=list)
    assumptions: List[AssumptionItem] = Field(default_factory=list)
    gaps: List[GapItem] = Field(default_factory=list)
    actions: List[ActionItem] = Field(default_factory=list)
    decisions: List[DecisionItem] = Field(default_factory=list)
    session: SessionMeta = Field(default_factory=SessionMeta)
    history: List[dict] = Field(default_factory=list)  # immutable revision log
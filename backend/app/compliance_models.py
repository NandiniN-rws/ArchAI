
from enum import Enum
from typing import Optional, Any

from pydantic import BaseModel, Field


# --------------------------------------------------
# COMPLIANCE STATUS
# --------------------------------------------------

class ComplianceStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    NOT_ASSESSED = "NOT_ASSESSED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


# --------------------------------------------------
# LOCATION / JURISDICTION
# --------------------------------------------------

class JurisdictionContext(BaseModel):
    country: str = "India"
    state: Optional[str] = None
    district: Optional[str] = None
    city: Optional[str] = None
    local_authority: Optional[str] = None
    planning_authority: Optional[str] = None
    planning_area: Optional[str] = None
    land_use_zone: Optional[str] = None

    jurisdiction_status: ComplianceStatus = (
        ComplianceStatus.NOT_ASSESSED
    )

    notes: list[str] = Field(default_factory=list)


# --------------------------------------------------
# REGULATORY SOURCE EVIDENCE
# --------------------------------------------------

class RegulatoryEvidence(BaseModel):
    document_name: str
    document_version: Optional[str] = None
    issuing_authority: Optional[str] = None

    clause_number: Optional[str] = None
    page_number: Optional[int] = None

    source_path: Optional[str] = None
    quoted_text: Optional[str] = None

    effective_date: Optional[str] = None
    applicability_note: Optional[str] = None


# --------------------------------------------------
# NUMERICAL VALUES
# --------------------------------------------------

class ComplianceValue(BaseModel):
    value: Optional[float] = None
    unit: Optional[str] = None
    description: Optional[str] = None


class ComplianceRequirement(BaseModel):
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    target: Optional[float] = None
    unit: Optional[str] = None

    comparison_operator: Optional[str] = None
    description: Optional[str] = None


# --------------------------------------------------
# INDIVIDUAL COMPLIANCE CHECK
# --------------------------------------------------

class ComplianceCheck(BaseModel):
    check_id: str
    parameter: str
    category: str | None = None

    status: ComplianceStatus = (
        ComplianceStatus.NOT_ASSESSED
    )

    required_value: Optional[ComplianceRequirement] = None
    proposed_value: Optional[ComplianceValue] = None

    difference: Optional[float] = None
    difference_unit: Optional[str] = None

    calculation_method: Optional[str] = None
    calculation_inputs: dict[str, Any] = Field(
        default_factory=dict
    )

    explanation: str
    limitations: list[str] = Field(default_factory=list)

    evidence: list[RegulatoryEvidence] = Field(
        default_factory=list
    )


# --------------------------------------------------
# COMPLIANCE SUMMARY
# --------------------------------------------------

class ComplianceSummary(BaseModel):
    total_checks: int = 0
    passed: int = 0
    failed: int = 0
    review_required: int = 0
    not_assessed: int = 0
    not_applicable: int = 0

    overall_status: ComplianceStatus = (
        ComplianceStatus.NOT_ASSESSED
    )


# --------------------------------------------------
# COMPLETE COMPLIANCE REPORT
# --------------------------------------------------

class ComplianceReportResponse(BaseModel):

    project_id: Optional[str] = None
    project_name: Optional[str] = None

    jurisdiction: JurisdictionContext

    summary: ComplianceSummary

    checks: list[ComplianceCheck] = Field(
        default_factory=list
    )

    source_gaps: list[str] = Field(default_factory=list)

    assessment_notes: list[str] = Field(
        default_factory=list
    )


# --------------------------------------------------
# SUSTAINABILITY ASSESSMENT
# Kept separate from building-code compliance
# --------------------------------------------------

class SustainabilityCriterion(BaseModel):
    criterion_id: str
    criterion_name: str

    rating_system: str
    manual_version: Optional[str] = None

    status: ComplianceStatus = (
        ComplianceStatus.NOT_ASSESSED
    )

    maximum_points: Optional[float] = None
    awarded_points: Optional[float] = None

    explanation: Optional[str] = None

    evidence: list[RegulatoryEvidence] = Field(
        default_factory=list
    )


class SustainabilityAssessment(BaseModel):
    rating_system: str
    manual_version: Optional[str] = None

    eligibility_status: ComplianceStatus = (
        ComplianceStatus.NOT_ASSESSED
    )

    total_possible_points: Optional[float] = None
    total_awarded_points: Optional[float] = None

    criteria: list[SustainabilityCriterion] = Field(
        default_factory=list
    )

    assessment_notes: list[str] = Field(
        default_factory=list
    )

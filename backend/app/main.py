
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .schemas import Brief, GenerateRequest, GenerateResponse
from .brief_parser import interpret_description
from .generator import generate_alternatives

from .compliance_models import (
    ComplianceStatus,
    JurisdictionContext,
    RegulatoryEvidence,
    ComplianceValue,
    ComplianceCheck,
    ComplianceSummary,
    ComplianceReportResponse,
)

from .rag_retriever import RegulatoryRetriever
from .agents.orchestrator import WorkflowOrchestrator


app = FastAPI(
    title="FORM/SPACE API",
    description="Agentic AI for Compliance-Aware Architectural Layout Generation",
    version="0.5.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


_regulatory_retriever = None
_workflow_orchestrator = None


def get_regulatory_retriever():
    global _regulatory_retriever

    if _regulatory_retriever is None:
        try:
            _regulatory_retriever = RegulatoryRetriever()
        except Exception as error:
            raise HTTPException(
                status_code=503,
                detail=f"Regulatory search engine unavailable: {error}",
            )

    return _regulatory_retriever


def get_workflow_orchestrator():
    global _workflow_orchestrator

    if _workflow_orchestrator is None:
        _workflow_orchestrator = WorkflowOrchestrator()

    return _workflow_orchestrator


# ------------------------------------------------------------
# REQUEST MODELS
# ------------------------------------------------------------

class ProposedValue(BaseModel):
    value: Optional[float] = None
    unit: Optional[str] = None


class ComplianceQuery(BaseModel):
    check_id: str
    parameter: str
    category: Optional[str] = None

    query: str = Field(
        min_length=5,
        description="Question used to retrieve regulatory evidence",
    )

    proposed_value: Optional[ProposedValue] = None


class ComplianceAnalyzeRequest(BaseModel):
    project_id: Optional[str] = None
    project_name: Optional[str] = None

    jurisdiction: JurisdictionContext

    checks: list[ComplianceQuery] = Field(default_factory=list)

    top_k: int = Field(default=3, ge=1, le=10)


# ------------------------------------------------------------
# BASIC ROUTES
# ------------------------------------------------------------

@app.get("/")
def root():
    return {
        "name": "FORM/SPACE",
        "status": "running",
        "version": "0.5.0",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


# ------------------------------------------------------------
# BRIEF INTERPRETATION
# ------------------------------------------------------------

@app.post("/api/interpret")
def interpret(payload: dict):

    description = payload.get("description", "")

    if not isinstance(description, str) or len(description.strip()) < 5:
        raise HTTPException(
            status_code=422,
            detail="Describe the building in at least five characters.",
        )

    return interpret_description(description)


# ------------------------------------------------------------
# ORIGINAL GENERATION ROUTE
# ------------------------------------------------------------

@app.post("/api/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest):

    alternatives = generate_alternatives(req.brief)

    steps = [
        (
            "Brief interpretation",
            "COMPLETED",
            "Deterministic parser; no external LLM.",
        ),
        (
            "Spatial planning",
            "COMPLETED",
            "Three deterministic spatial strategies.",
        ),
        (
            "Geometry generation",
            "COMPLETED",
            "Room rectangles and illustrative openings.",
        ),
        (
            "Geometry review",
            "REVIEW_REQUIRED",
            "Prototype validation only; architect review required.",
        ),
        (
            "Regulatory retrieval",
            "NOT_ASSESSED",
            "Available through the jurisdiction-aware workflow.",
        ),
        (
            "Sustainability",
            "NOT_ASSESSED",
            "Verified GRIHA/SVAGRIHA criterion scoring is pending.",
        ),
        (
            "GNN inference",
            "NOT_IMPLEMENTED",
            "GraphSAGE inference is connected through the agentic workflow.",
        ),
    ]

    return GenerateResponse(
        brief=req.brief,
        alternatives=alternatives,
        workflow=[
            {
                "step": name,
                "status": status,
                "detail": detail,
            }
            for name, status, detail in steps
        ],
        compliance={
            "status": "NOT_ASSESSED",
            "message": "Verified numerical compliance checks are pending.",
            "findings": [],
        },
        sustainability={
            "status": "NOT_ASSESSED",
            "message": "Verified sustainability scoring is pending.",
            "findings": [],
        },
        research_metrics={
            "alternatives": len(alternatives),
            "rooms_generated": sum(
                alternative.room_count
                for alternative in alternatives
            ),
            "gnn_status": "AVAILABLE_THROUGH_WORKFLOW",
            "rag_status": "AVAILABLE",
        },
    )


# ------------------------------------------------------------
# AGENTIC WORKFLOW
# ------------------------------------------------------------


@app.post("/api/workflow/execute")
def execute_agentic_workflow(payload: dict):

    try:
        brief_data = payload.get("brief")

        if not brief_data:
            raise HTTPException(
                status_code=422,
                detail="Architectural brief is required."
            )

        brief = Brief.model_validate(brief_data)

        jurisdiction = payload.get(
            "jurisdiction",
            {
                "country": "India",
                "state": None,
                "district": None,
                "city": None,
                "local_authority": None,
                "planning_authority": None,
                "planning_area": None,
                "land_use_zone": None
            }
        )

        orchestrator = get_workflow_orchestrator()

        return orchestrator.execute(
            brief,
            jurisdiction=jurisdiction
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Agentic workflow execution failed: {str(error)}"
        )

# ------------------------------------------------------------
# REGULATORY EVIDENCE RETRIEVAL
# ------------------------------------------------------------

@app.post(
    "/api/compliance/analyze",
    response_model=ComplianceReportResponse,
)
def analyze_compliance(request: ComplianceAnalyzeRequest):

    retriever = get_regulatory_retriever()

    compliance_checks = []
    source_gaps = []

    jurisdiction = request.jurisdiction.model_dump()

    for check in request.checks:

        try:

            jurisdiction_parts = [
                request.jurisdiction.city,
                request.jurisdiction.state,
                request.jurisdiction.country,
                request.jurisdiction.local_authority,
            ]

            jurisdiction_label = ", ".join(
                str(value).strip()
                for value in jurisdiction_parts
                if value and str(value).strip()
            )

            contextual_query = (
                f"Project jurisdiction: {jurisdiction_label}. "
                f"Regulatory question: {check.query}"
                if jurisdiction_label
                else check.query
            )

            results = retriever.search(
                query=contextual_query,
                top_k=request.top_k,
                category=check.category or "building_code",
                jurisdiction=jurisdiction,
                source_type="building_code",
            )

        except Exception as error:

            raise HTTPException(
                status_code=500,
                detail=f"Regulatory retrieval failed: {error}",
            )

        evidence_items = []

        for result in results:

            evidence_items.append(
                RegulatoryEvidence(
                    document_name=result["document_name"],
                    document_version=None,
                    issuing_authority=result.get("issuing_authority"),
                    clause_number=None,
                    page_number=result["page_number"],
                    source_path=result["source_path"],
                    quoted_text=result["text"],
                    effective_date=None,
                    applicability_note=result.get(
                        "applicability_note",
                        "Legal applicability and current validity must be verified.",
                    ),
                )
            )

        if not evidence_items:

            source_gaps.append(
                f"No applicable source passages retrieved for: {check.parameter}"
            )

        proposed_value = None

        if check.proposed_value is not None:

            proposed_value = ComplianceValue(
                value=check.proposed_value.value,
                unit=check.proposed_value.unit,
                description="User-provided proposed design value",
            )

        compliance_checks.append(
            ComplianceCheck(
                check_id=check.check_id,
                parameter=check.parameter,
                category=check.category,
                status=ComplianceStatus.NOT_ASSESSED,
                required_value=None,
                proposed_value=proposed_value,
                difference=None,
                difference_unit=None,
                calculation_method=None,
                calculation_inputs={},
                explanation=(
                    "Jurisdiction-filtered regulatory passages retrieved. "
                    "Applicable clause, local adoption, numerical requirement "
                    "and design comparison still require verification. "
                    "No compliance decision has been made."
                ),
                limitations=[
                    "Semantic retrieval does not establish legal applicability.",
                    "Numerical regulatory thresholds have not been extracted.",
                    "Local planning and zoning regulations may also apply.",
                    "Document version and amendment status require verification.",
                ],
                evidence=evidence_items,
            )
        )

    total = len(compliance_checks)

    summary = ComplianceSummary(
        total_checks=total,
        passed=0,
        failed=0,
        review_required=0,
        not_assessed=total,
        not_applicable=0,
        overall_status=ComplianceStatus.NOT_ASSESSED,
    )

    return ComplianceReportResponse(
        project_id=request.project_id,
        project_name=request.project_name,
        jurisdiction=request.jurisdiction,
        summary=summary,
        checks=compliance_checks,
        source_gaps=source_gaps,
        assessment_notes=[
            "This endpoint performs jurisdiction-filtered regulatory retrieval.",
            "It does not certify building-code compliance.",
            "Source applicability and local adoption require verification.",
            "A qualified professional must verify applicable regulations.",
        ],
    )

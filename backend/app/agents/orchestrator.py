
from datetime import datetime, timezone
from uuid import uuid4


class WorkflowOrchestrator:
    """
    FORM/SPACE Agentic Workflow Orchestrator.

    Coordinates:
    1. Brief interpretation
    2. Spatial planning and layout generation
    3. Geometry validation
    4. Layout graph conversion
    5. GraphSAGE inference
    6. Jurisdiction-aware regulatory RAG
    7. Statutory compliance assessment
    8. GRIHA and SVAGRIHA sustainability assessment

    Important:
    Retrieved regulations are evidence candidates, not proof
    of legal applicability or statutory compliance.

    Sustainability ratings remain NOT_ASSESSED until
    verified criterion-level evidence is supplied.
    """

    def __init__(self):
        self.retriever = None
        self.gnn_agent = None
        self.sustainability_agent = None

    # ========================================================
    # AGENT LOADERS
    # ========================================================

    def get_retriever(self):
        if self.retriever is None:
            from ..rag_retriever import RegulatoryRetriever
            self.retriever = RegulatoryRetriever()

        return self.retriever

    def get_gnn_agent(self):
        if self.gnn_agent is None:
            from .gnn_agent import GraphSAGEAgent
            self.gnn_agent = GraphSAGEAgent()

        return self.gnn_agent

    def get_sustainability_agent(self):
        if self.sustainability_agent is None:
            from .sustainability_agent import SustainabilityAgent
            self.sustainability_agent = SustainabilityAgent()

        return self.sustainability_agent

    # ========================================================
    # JURISDICTION NORMALIZATION
    # ========================================================

    @staticmethod
    def normalize_jurisdiction(jurisdiction=None):
        """
        Normalize jurisdiction into a dictionary.

        Accepts a dictionary or a Pydantic-style model.
        """

        if jurisdiction is None:
            return {
                "country": "India",
                "state": None,
                "district": None,
                "city": None,
                "local_authority": None,
                "planning_authority": None,
                "planning_area": None,
                "land_use_zone": None
            }

        if hasattr(jurisdiction, "model_dump"):
            jurisdiction = jurisdiction.model_dump()

        elif not isinstance(jurisdiction, dict):
            jurisdiction = {
                "country": getattr(jurisdiction, "country", "India"),
                "state": getattr(jurisdiction, "state", None),
                "district": getattr(jurisdiction, "district", None),
                "city": getattr(jurisdiction, "city", None),
                "local_authority": getattr(
                    jurisdiction, "local_authority", None
                ),
                "planning_authority": getattr(
                    jurisdiction, "planning_authority", None
                ),
                "planning_area": getattr(
                    jurisdiction, "planning_area", None
                ),
                "land_use_zone": getattr(
                    jurisdiction, "land_use_zone", None
                )
            }

        return {
            "country": jurisdiction.get("country") or "India",
            "state": jurisdiction.get("state"),
            "district": jurisdiction.get("district"),
            "city": jurisdiction.get("city"),
            "local_authority": jurisdiction.get("local_authority"),
            "planning_authority": jurisdiction.get(
                "planning_authority"
            ),
            "planning_area": jurisdiction.get("planning_area"),
            "land_use_zone": jurisdiction.get("land_use_zone")
        }

    # ========================================================
    # MAIN WORKFLOW
    # ========================================================

    def execute(self, brief, jurisdiction=None):

        from ..generator import generate_alternatives

        from .layout_graph_adapter import (
            convert_alternatives_to_graphs
        )

        workflow_id = str(uuid4())

        jurisdiction = self.normalize_jurisdiction(jurisdiction)

        steps = []
        results = {}

        def record(agent, status, detail, output=None):
            steps.append({
                "agent": agent,
                "status": status,
                "detail": detail,
                "output": output
            })

        # ----------------------------------------------------
        # 1. BRIEF INTERPRETATION
        # ----------------------------------------------------

        record(
            "Brief Interpretation Agent",
            "COMPLETED",
            "Structured architectural brief received.",
            {
                "description": getattr(brief, "description", ""),
                "jurisdiction": jurisdiction
            }
        )

        results["jurisdiction"] = jurisdiction

        # ----------------------------------------------------
        # 2. SPATIAL PLANNING AND LAYOUT GENERATION
        # ----------------------------------------------------

        alternatives = generate_alternatives(brief)

        results["alternatives"] = [
            item.model_dump()
            for item in alternatives
        ]

        record(
            "Spatial Planning Agent",
            "COMPLETED",
            "Three deterministic spatial alternatives generated.",
            {
                "alternatives_created": len(alternatives)
            }
        )

        # ----------------------------------------------------
        # 3. GEOMETRY REVIEW
        # ----------------------------------------------------

        geometry_issues = []

        for alternative in alternatives:

            for issue in alternative.geometry_issues:

                geometry_issues.append({
                    "alternative": alternative.name,
                    "issue": issue
                })

        results["geometry_issues"] = geometry_issues

        record(
            "Geometry Validation Agent",
            "REVIEW_REQUIRED",
            (
                "Generator-reported geometry issues collected. "
                "Independent architectural review is required."
            ),
            {
                "issue_count": len(geometry_issues),
                "issues": geometry_issues
            }
        )

        # ----------------------------------------------------
        # 4. LAYOUT GRAPH CONVERSION
        # ----------------------------------------------------

        graphs = []

        try:

            graphs = convert_alternatives_to_graphs(
                alternatives
            )

            results["graph_conversion"] = {
                "status": "COMPLETED",
                "graphs_created": len(graphs),
                "node_counts": [
                    len(graph["node_features"])
                    for graph in graphs
                ],
                "edge_counts": [
                    len(graph["edge_indices"])
                    for graph in graphs
                ],
                "experimental": True
            }

            record(
                "Layout Graph Adapter",
                "COMPLETED",
                "Generated alternatives converted into graph structures.",
                results["graph_conversion"]
            )

        except Exception as error:

            results["graph_conversion"] = {
                "status": "FAILED",
                "error": str(error)
            }

            record(
                "Layout Graph Adapter",
                "FAILED",
                str(error)
            )

        # ----------------------------------------------------
        # 5. GRAPHSAGE INFERENCE
        # ----------------------------------------------------

        gnn_results = []

        if graphs:

            try:

                agent = self.get_gnn_agent()

                for index, graph in enumerate(graphs):

                    prediction = agent.predict_graph(graph)

                    gnn_results.append({
                        "alternative_id": alternatives[index].id,
                        "alternative_name": alternatives[index].name,
                        "model": prediction["model"],
                        "prediction_type": prediction["prediction_type"],
                        "node_count": prediction["node_count"],
                        "predictions": prediction["predictions"],
                        "experimental": True,
                        "limitations": graph["limitations"]
                    })

                results["gnn_predictions"] = gnn_results

                record(
                    "GraphSAGE Agent",
                    "COMPLETED",
                    (
                        "Trained GraphSAGE model performed room-type "
                        "classification on all generated alternatives."
                    ),
                    {
                        "model": "GraphSAGE",
                        "alternatives_analyzed": len(gnn_results),
                        "prediction_type": "room_type_classification",
                        "experimental": True
                    }
                )

            except Exception as error:

                results["gnn_predictions"] = []

                record(
                    "GraphSAGE Agent",
                    "FAILED",
                    str(error)
                )

        else:

            results["gnn_predictions"] = []

            record(
                "GraphSAGE Agent",
                "NOT_RUN",
                "No graph structures were available for inference."
            )

        # ----------------------------------------------------
        # 6. JURISDICTION-AWARE REGULATORY RAG
        # ----------------------------------------------------

        try:

            retriever = self.get_retriever()

            query = (
                "Residential building regulations, spatial planning, "
                "building requirements, setbacks, ventilation, "
                "daylight and design considerations. "
                + str(getattr(brief, "description", ""))
            )

            passages = retriever.search(
                query=query,
                top_k=5,
                category="building_code",
                jurisdiction=jurisdiction,
                source_type="building_code"
            )

            evidence = [
                {
                    "document_name": item.get("document_name"),
                    "category": item.get("category"),
                    "page_number": item.get("page_number"),
                    "chunk_id": item.get("chunk_id"),
                    "score": item.get("score"),
                    "text": item.get("text"),
                    "source_path": item.get("source_path"),
                    "jurisdiction_scope": item.get(
                        "jurisdiction_scope"
                    ),
                    "country": item.get("country"),
                    "state": item.get("state"),
                    "issuing_authority": item.get(
                        "issuing_authority"
                    ),
                    "legal_status": item.get("legal_status"),
                    "applicability_note": item.get(
                        "applicability_note"
                    )
                }
                for item in passages
            ]

            results["regulatory_evidence"] = evidence

            record(
                "Regulatory RAG Agent",
                "COMPLETED" if evidence else "REVIEW_REQUIRED",
                (
                    "Jurisdiction-filtered building-code passages "
                    "retrieved. Legal adoption and local applicability "
                    "still require verification."
                ),
                {
                    "passages_found": len(evidence),
                    "jurisdiction": jurisdiction
                }
            )

        except Exception as error:

            results["regulatory_evidence"] = []

            record(
                "Regulatory RAG Agent",
                "FAILED",
                str(error)
            )

        # ----------------------------------------------------
        # 7. STATUTORY COMPLIANCE
        # ----------------------------------------------------

        results["compliance"] = {
            "status": "NOT_ASSESSED",
            "jurisdiction": jurisdiction,
            "evidence_count": len(
                results.get("regulatory_evidence", [])
            ),
            "message": (
                "Jurisdiction-filtered regulatory references have "
                "been retrieved. Numerical design comparison, "
                "local authority adoption and legal verification "
                "are still required."
            )
        }

        record(
            "Compliance Assessment Agent",
            "NOT_ASSESSED",
            (
                "Statutory compliance requires verified jurisdiction, "
                "applicable regulations, local authority confirmation "
                "and validated numerical design measurements."
            ),
            results["compliance"]
        )

        # ----------------------------------------------------
        # 8. SUSTAINABILITY ASSESSMENT
        # ----------------------------------------------------

        try:

            sustainability_agent = (
                self.get_sustainability_agent()
            )

            # No verified criterion-level points or evidence
            # are currently generated by the layout generator.
            #
            # Therefore, do not invent GRIHA or SVAGRIHA scores.

            sustainability = sustainability_agent.assess(
                griha_criteria=[],
                svagriha_criteria=[],
                mandatory_requirements_verified=False
            )

            results["sustainability"] = sustainability

            assessments = sustainability.get(
                "assessments", {}
            )

            griha_status = assessments.get(
                "griha_v6", {}
            ).get("status", "NOT_ASSESSED")

            svagriha_status = assessments.get(
                "svagriha_v3", {}
            ).get("status", "NOT_ASSESSED")

            sustainability_status = sustainability.get(
                "status", "NOT_ASSESSED"
            )

            record(
                "Sustainability Assessment Agent",
                sustainability_status,
                (
                    "GRIHA V6 and SVAGRIHA V3 assessment engines "
                    "executed. Verified criterion-level measurements "
                    "and evidence are required before points can "
                    "be awarded."
                ),
                {
                    "overall_status": sustainability_status,
                    "griha_v6_status": griha_status,
                    "svagriha_v3_status": svagriha_status,
                    "griha_score": assessments.get(
                        "griha_v6", {}
                    ).get("score"),
                    "svagriha_score": assessments.get(
                        "svagriha_v3", {}
                    ).get("score")
                }
            )

        except Exception as error:

            results["sustainability"] = {
                "status": "FAILED",
                "error": str(error)
            }

            record(
                "Sustainability Assessment Agent",
                "FAILED",
                str(error)
            )

        # ----------------------------------------------------
        # 9. FINAL WORKFLOW RESPONSE
        # ----------------------------------------------------

        return {

            "workflow_id": workflow_id,

            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "status": "COMPLETED_WITH_PENDING_ASSESSMENTS",

            "jurisdiction": jurisdiction,

            "workflow": steps,

            "results": results,

            "summary": {

                "alternatives": len(alternatives),

                "geometry_issues": len(geometry_issues),

                "graphs_created": len(graphs),

                "gnn": (
                    "COMPLETED"
                    if gnn_results
                    else "NOT_RUN"
                ),

                "gnn_model": "GraphSAGE",

                "compliance": "NOT_ASSESSED",

                "regulatory_passages": len(
                    results["regulatory_evidence"]
                ),

                "sustainability": results[
                    "sustainability"
                ].get("status", "NOT_ASSESSED"),

                "griha_v6": results[
                    "sustainability"
                ].get("assessments", {}).get(
                    "griha_v6", {}
                ).get("status", "NOT_ASSESSED"),

                "svagriha_v3": results[
                    "sustainability"
                ].get("assessments", {}).get(
                    "svagriha_v3", {}
                ).get("status", "NOT_ASSESSED")
            }
        }

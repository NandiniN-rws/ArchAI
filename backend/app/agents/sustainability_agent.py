
class SustainabilityAgent:
    """
    Preliminary criterion-based assessment engine for:
    1. GRIHA Version 6.0
    2. SVAGRIHA Version 3

    Important:
    - Points must be supplied from verified criterion assessments.
    - Missing evidence is NOT treated as zero.
    - N/A criteria are excluded only when their applicability
      has been verified.
    - Results are provisional, never official certification.
    """

    GRIHA_BANDS = [
        (25, 40, "1 STAR"),
        (41, 55, "2 STARS"),
        (56, 70, "3 STARS"),
        (71, 85, "4 STARS"),
        (86, 100, "5 STARS")
    ]

    SVAGRIHA_BANDS = [
        (25, 29, "1 STAR"),
        (30, 34, "2 STARS"),
        (35, 39, "3 STARS"),
        (40, 44, "4 STARS"),
        (45, 50, "5 STARS")
    ]

    # --------------------------------------------------------
    # CRITERION VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _validate_criteria(criteria):

        if not isinstance(criteria, list):
            raise ValueError("Criteria must be supplied as a list.")

        awarded = 0.0
        applicable = 0.0
        pending = []
        excluded = []
        assessed = []

        for criterion in criteria:

            name = criterion.get("name", "Unnamed criterion")
            status = str(
                criterion.get("status", "PENDING")
            ).upper()

            evidence_verified = criterion.get(
                "evidence_verified", False
            )

            if status == "NOT_APPLICABLE":

                if criterion.get("applicability_verified", False):
                    excluded.append(name)
                else:
                    pending.append({
                        "criterion": name,
                        "reason": "N/A applicability is not verified."
                    })

                continue

            if status != "ASSESSED":
                pending.append({
                    "criterion": name,
                    "reason": "Criterion has not been assessed."
                })
                continue

            if not evidence_verified:
                pending.append({
                    "criterion": name,
                    "reason": "Supporting evidence is not verified."
                })
                continue

            maximum = criterion.get("maximum_points")
            points = criterion.get("awarded_points")

            if maximum is None or points is None:
                pending.append({
                    "criterion": name,
                    "reason": "Awarded or maximum points are missing."
                })
                continue

            maximum = float(maximum)
            points = float(points)

            if maximum <= 0:
                raise ValueError(
                    f"Maximum points must be positive: {name}"
                )

            if points < 0 or points > maximum:
                raise ValueError(
                    f"Invalid awarded points for criterion: {name}"
                )

            awarded += points
            applicable += maximum

            assessed.append({
                "criterion": name,
                "awarded_points": points,
                "maximum_points": maximum,
                "evidence_verified": True
            })

        return {
            "awarded_points": awarded,
            "applicable_points": applicable,
            "pending_criteria": pending,
            "excluded_criteria": excluded,
            "assessed_criteria": assessed
        }

    # --------------------------------------------------------
    # GRIHA VERSION 6.0
    # --------------------------------------------------------

    def assess_griha_v6(
        self,
        criteria=None,
        innovation_bonus=0,
        mandatory_requirements_verified=False
    ):

        criteria = criteria or []
        summary = self._validate_criteria(criteria)

        awarded = summary["awarded_points"]
        applicable = summary["applicable_points"]

        if innovation_bonus < 0:
            raise ValueError("Innovation bonus cannot be negative.")

        if applicable <= 0:
            return {
                "rating_system": "GRIHA",
                "version": "6.0",
                "status": "NOT_ASSESSED",
                "score": None,
                "star_rating": None,
                **summary,
                "message": "No verified applicable criterion points available."
            }

        if summary["pending_criteria"]:
            status = "PARTIALLY_ASSESSED"
        elif not mandatory_requirements_verified:
            status = "REVIEW_REQUIRED"
        else:
            status = "PROVISIONAL"

        score = min(
            ((awarded + innovation_bonus) / applicable) * 100,
            100
        )

        rating = (
            self._find_rating(score, self.GRIHA_BANDS)
            if status == "PROVISIONAL"
            else None
        )

        return {
            "rating_system": "GRIHA",
            "version": "6.0",
            "status": status,
            "score": round(score, 2),
            "star_rating": rating,
            "awarded_points": round(awarded, 2),
            "applicable_points": round(applicable, 2),
            "innovation_bonus": innovation_bonus,
            "mandatory_requirements_verified": (
                mandatory_requirements_verified
            ),
            **summary,
            "message": (
                "Provisional criterion-based assessment. "
                "Not an official GRIHA certification."
            )
        }

    # --------------------------------------------------------
    # SVAGRIHA VERSION 3
    # --------------------------------------------------------

    def assess_svagriha_v3(self, criteria=None):

        criteria = criteria or []
        summary = self._validate_criteria(criteria)

        awarded = summary["awarded_points"]
        applicable = summary["applicable_points"]

        if applicable <= 0:
            return {
                "rating_system": "SVAGRIHA",
                "version": "3",
                "status": "NOT_ASSESSED",
                "score": None,
                "maximum_points": 50,
                "star_rating": None,
                **summary,
                "message": "No verified applicable criterion points available."
            }

        # The official SVAGRIHA V3 rating uses a 50-point scale.
        # Do not silently convert an incomplete subset into a full score.
        if summary["pending_criteria"]:
            status = "PARTIALLY_ASSESSED"
        elif applicable != 50:
            status = "REVIEW_REQUIRED"
        else:
            status = "PROVISIONAL"

        score = round(awarded, 2)

        rating = (
            self._find_rating(score, self.SVAGRIHA_BANDS)
            if status == "PROVISIONAL"
            else None
        )

        return {
            "rating_system": "SVAGRIHA",
            "version": "3",
            "status": status,
            "score": score,
            "maximum_points": 50,
            "assessed_applicable_points": round(applicable, 2),
            "star_rating": rating,
            **summary,
            "message": (
                "Provisional criterion-based assessment. "
                "Not an official SVAGRIHA certification."
            )
        }

    # --------------------------------------------------------
    # RATING BAND HELPER
    # --------------------------------------------------------

    @staticmethod
    def _find_rating(score, bands):

        for lower, upper, rating in bands:
            if lower <= score <= upper:
                return rating

        return "BELOW RATING THRESHOLD"

    # --------------------------------------------------------
    # ASSESS BOTH RATING SYSTEMS
    # --------------------------------------------------------

    def assess(
        self,
        griha_criteria=None,
        svagriha_criteria=None,
        mandatory_requirements_verified=False,
        innovation_bonus=0
    ):

        griha = self.assess_griha_v6(
            criteria=griha_criteria,
            innovation_bonus=innovation_bonus,
            mandatory_requirements_verified=(
                mandatory_requirements_verified
            )
        )

        svagriha = self.assess_svagriha_v3(
            criteria=svagriha_criteria
        )

        return {
            "status": (
                "ASSESSMENT_AVAILABLE"
                if (
                    griha["status"] != "NOT_ASSESSED"
                    or svagriha["status"] != "NOT_ASSESSED"
                )
                else "NOT_ASSESSED"
            ),
            "assessments": {
                "griha_v6": griha,
                "svagriha_v3": svagriha
            },
            "notes": [
                "GRIHA V6 and SVAGRIHA V3 are separate rating systems.",
                "Only supplied verified criterion points are counted.",
                "Missing evidence is not treated as zero.",
                "Unverified N/A criteria remain pending.",
                "Official certification requires the relevant rating authority."
            ]
        }


class ComplianceAgent:
    """
    Performs preliminary geometric checks.

    These checks are not a substitute for statutory
    building-code or planning-authority approval.
    """

    def _room_bounds(self, room):
        return {
            "left": float(room.x),
            "right": float(room.x + room.width),
            "top": float(room.z),
            "bottom": float(room.z + room.depth)
        }

    def _overlap(self, room_a, room_b):
        a = self._room_bounds(room_a)
        b = self._room_bounds(room_b)

        overlap_x = (
            min(a["right"], b["right"])
            - max(a["left"], b["left"])
        )

        overlap_z = (
            min(a["bottom"], b["bottom"])
            - max(a["top"], b["top"])
        )

        return overlap_x > 0.01 and overlap_z > 0.01

    def analyze_alternative(self, alternative):

        checks = []

        # ------------------------------------------------
        # 1. SITE BOUNDARY CHECK
        # ------------------------------------------------

        boundary_issues = []

        for floor in alternative.floors:
            for room in floor.rooms:

                if (
                    room.x < 0
                    or room.z < 0
                    or room.x + room.width > floor.width
                    or room.z + room.depth > floor.depth
                ):
                    boundary_issues.append(room.id)

        checks.append({
            "check_id": "SITE_BOUNDARY",
            "category": "geometry",
            "status": (
                "FAIL" if boundary_issues else "PASS"
            ),
            "explanation": (
                "Rooms extending outside the supplied site boundary."
                if boundary_issues
                else "All generated rooms are within the supplied site dimensions."
            ),
            "affected_rooms": boundary_issues
        })

        # ------------------------------------------------
        # 2. ROOM OVERLAP CHECK
        # ------------------------------------------------

        overlap_issues = []

        for floor in alternative.floors:

            rooms = floor.rooms

            for i in range(len(rooms)):
                for j in range(i + 1, len(rooms)):

                    if self._overlap(rooms[i], rooms[j]):
                        overlap_issues.append({
                            "room_a": rooms[i].id,
                            "room_b": rooms[j].id,
                            "floor": floor.floor
                        })

        checks.append({
            "check_id": "ROOM_OVERLAP",
            "category": "geometry",
            "status": (
                "FAIL" if overlap_issues else "PASS"
            ),
            "explanation": (
                "Overlapping room rectangles detected."
                if overlap_issues
                else "No room rectangle overlaps detected."
            ),
            "issues": overlap_issues
        })

        # ------------------------------------------------
        # 3. OPENING REFERENCE CHECK
        # ------------------------------------------------

        opening_issues = []

        for floor in alternative.floors:

            room_ids = {
                room.id for room in floor.rooms
            }

            for opening in floor.openings:

                if opening.room_id not in room_ids:
                    opening_issues.append({
                        "opening_id": opening.id,
                        "room_id": opening.room_id,
                        "floor": floor.floor
                    })

        checks.append({
            "check_id": "OPENING_REFERENCES",
            "category": "geometry",
            "status": (
                "FAIL" if opening_issues else "PASS"
            ),
            "explanation": (
                "Some openings reference rooms that do not exist "
                "on the corresponding floor."
                if opening_issues
                else "All opening references point to rooms on their floor."
            ),
            "issues": opening_issues
        })

        # ------------------------------------------------
        # 4. MULTI-FLOOR CIRCULATION
        # ------------------------------------------------

        floor_count = len(alternative.floors)

        staircases = [
            room
            for floor in alternative.floors
            for room in floor.rooms
            if room.room_type == "staircase"
        ]

        circulation_status = (
            "REVIEW_REQUIRED"
            if floor_count > 1 and not staircases
            else "REVIEW_REQUIRED"
        )

        checks.append({
            "check_id": "VERTICAL_CIRCULATION",
            "category": "geometry",
            "status": circulation_status,
            "explanation": (
                "A staircase is represented, but its connectivity "
                "between floors requires verification."
                if staircases
                else "Multi-floor circulation has not been geometrically verified."
            )
        })

        # ------------------------------------------------
        # 5. STATUTORY COMPLIANCE
        # ------------------------------------------------

        checks.append({
            "check_id": "STATUTORY_BUILDING_COMPLIANCE",
            "category": "building_code",
            "status": "NOT_ASSESSED",
            "explanation": (
                "Applicable local authority, planning area, "
                "land-use zone and verified regulatory rules "
                "are required before statutory compliance "
                "can be evaluated."
            )
        })

        # ------------------------------------------------
        # FINAL RESULT
        # ------------------------------------------------

        failed = sum(
            1 for check in checks
            if check["status"] == "FAIL"
        )

        return {
            "alternative_id": alternative.id,
            "status": (
                "FAIL" if failed
                else "REVIEW_REQUIRED"
            ),
            "checks": checks,
            "summary": {
                "total_checks": len(checks),
                "failed": failed,
                "passed": sum(
                    1 for check in checks
                    if check["status"] == "PASS"
                ),
                "review_required": sum(
                    1 for check in checks
                    if check["status"] == "REVIEW_REQUIRED"
                ),
                "not_assessed": sum(
                    1 for check in checks
                    if check["status"] == "NOT_ASSESSED"
                )
            },
            "limitations": [
                "Geometric checks do not establish statutory compliance.",
                "Setbacks, FAR, ventilation, fire safety and parking "
                "require verified applicable rules and design inputs.",
                "Architectural review is required."
            ]
        }

    def analyze_alternatives(self, alternatives):

        return [
            self.analyze_alternative(alternative)
            for alternative in alternatives
        ]


from typing import Any

import math


# ============================================================
# GRAPHSAGE TRAINING LABEL MAPPING
# ============================================================

ROOM_LABELS = {
    "living": 0,
    "kitchen": 1,
    "bedroom": 2,
    "bathroom": 3,
    "balcony": 4,
    "front_door": 5,
    "unknown": 6
}


SUPPORTED_ROOM_TYPES = {
    "living",
    "kitchen",
    "bedroom",
    "bathroom",
    "balcony",
    "front_door"
}


# ============================================================
# GEOMETRY HELPERS
# ============================================================

def get_room_bounds(room):

    return {
        "left": float(room.x),
        "right": float(room.x + room.width),
        "top": float(room.z),
        "bottom": float(room.z + room.depth)
    }


def rooms_are_adjacent(room_a, room_b, tolerance=0.5):

    a = get_room_bounds(room_a)
    b = get_room_bounds(room_b)

    vertical_overlap = (
        min(a["bottom"], b["bottom"])
        - max(a["top"], b["top"])
    )

    horizontal_overlap = (
        min(a["right"], b["right"])
        - max(a["left"], b["left"])
    )

    horizontal_touch = (
        abs(a["right"] - b["left"]) <= tolerance
        or abs(b["right"] - a["left"]) <= tolerance
    ) and vertical_overlap > 0

    vertical_touch = (
        abs(a["bottom"] - b["top"]) <= tolerance
        or abs(b["bottom"] - a["top"]) <= tolerance
    ) and horizontal_overlap > 0

    return horizontal_touch or vertical_touch


# ============================================================
# FLOOR PLAN TO GRAPH CONVERSION
# ============================================================

def convert_alternative_to_graph(alternative):

    rooms = []
    edge_indices = []
    node_floor_indices = []

    # --------------------------------------------------------
    # 1. COLLECT ROOMS FROM ALL FLOORS
    # --------------------------------------------------------

    for floor_plan in alternative.floors:

        for room in floor_plan.rooms:

            room_type = room.room_type.lower()

            area = float(room.width * room.depth)

            centroid_x = float(
                room.x + room.width / 2
            )

            centroid_y = float(
                room.z + room.depth / 2
            )

            rooms.append({
                "id": room.id,
                "name": room.name,
                "room_type": room_type,
                "floor": floor_plan.floor,
                "features": [
                    area,
                    centroid_x,
                    centroid_y
                ]
            })

            node_floor_indices.append(floor_plan.floor)

    # --------------------------------------------------------
    # 2. BUILD SPATIAL EDGES
    # --------------------------------------------------------

    for i in range(len(rooms)):

        for j in range(i + 1, len(rooms)):

            # Do not connect rooms on different floors.
            if node_floor_indices[i] != node_floor_indices[j]:
                continue

            room_a = rooms[i]
            room_b = rooms[j]

            # Reconstruct geometric room objects are unnecessary:
            # use the stored bounds directly.
            ax, ay = room_a["features"][1:]
            bx, by = room_b["features"][1:]

            a = room_a["features"]
            b = room_b["features"]

            # Distance-based provisional adjacency.
            distance = math.sqrt(
                (ax - bx) ** 2 +
                (ay - by) ** 2
            )

            room_a_diagonal = math.sqrt(
                a[0]
            )

            room_b_diagonal = math.sqrt(
                b[0]
            )

            threshold = (
                room_a_diagonal + room_b_diagonal
            ) / 2 + 1.0

            if distance <= threshold:

                edge_indices.append([i, j])
                edge_indices.append([j, i])

    # --------------------------------------------------------
    # 3. NODE LABELS
    # --------------------------------------------------------

    node_labels = []

    for room in rooms:

        label = ROOM_LABELS.get(
            room["room_type"],
            ROOM_LABELS["unknown"]
        )

        node_labels.append(label)

    # --------------------------------------------------------
    # 4. BUILD GRAPH
    # --------------------------------------------------------

    graph = {

        "plan_id": alternative.id,

        "node_features": [
            room["features"]
            for room in rooms
        ],

        "edge_indices": edge_indices,

        # These are descriptive labels only.
        # Do not use them as model targets during inference.
        "node_labels": node_labels,

        "node_metadata": [
            {
                "room_id": room["id"],
                "room_name": room["name"],
                "room_type": room["room_type"],
                "floor": room["floor"]
            }
            for room in rooms
        ],

        "feature_names": [
            "area",
            "centroid_x",
            "centroid_y"
        ],

        "edge_construction": (
            "Provisional same-floor centroid-distance heuristic"
        ),

        "experimental": True,

        "limitations": [
            "Generated room features may have a different distribution "
            "from ResPlan training features.",
            "Centroid-distance edges are not verified ResPlan adjacency "
            "relationships.",
            "Cross-floor circulation relationships are not represented.",
            "Predictions must not be treated as validated classifications."
        ]
    }

    return graph


# ============================================================
# CONVERT ALL DESIGN ALTERNATIVES
# ============================================================

def convert_alternatives_to_graphs(alternatives):

    return [
        convert_alternative_to_graph(alternative)
        for alternative in alternatives
    ]

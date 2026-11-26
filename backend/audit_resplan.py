
import sys
import json
import pickle
from pathlib import Path
from collections import Counter

import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "raw" / "resplan"
OUTPUT_DIR = ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(DATA_DIR))

from resplan_utils import (
    normalize_keys,
    plan_to_graph,
    add_adjacency_edges
)


def main():
    dataset_path = DATA_DIR / "ResPlan.pkl"

    print("Loading ResPlan dataset...")

    with open(dataset_path, "rb") as file:
        plans = pickle.load(file)

    print("Total plans:", len(plans))
    print("Starting graph audit...\n")

    room_counts = Counter()
    edge_counts = Counter()

    strict_edge_counts = Counter()

    node_sizes = []
    edge_sizes = []

    successful = 0
    failed = 0
    disconnected = 0
    empty_graphs = 0
    invalid_geometries = 0

    errors = []

    for index, plan in enumerate(plans):

        try:
            normalize_keys(plan)

            # Check source geometries
            for key, value in plan.items():
                if hasattr(value, "is_valid"):
                    if not value.is_valid:
                        invalid_geometries += 1

            # Construct strict graph
            graph = plan_to_graph(plan)

            if graph.number_of_nodes() == 0:
                empty_graphs += 1
                continue

            # Record strict graph edges
            for _, _, attributes in graph.edges(data=True):
                strict_edge_counts[
                    attributes.get("type", "unknown")
                ] += 1

            # Add broader spatial adjacency
            add_adjacency_edges(graph)

            successful += 1

            node_sizes.append(graph.number_of_nodes())
            edge_sizes.append(graph.number_of_edges())

            for _, attributes in graph.nodes(data=True):
                room_counts[
                    attributes.get("type", "unknown")
                ] += 1

            for _, _, attributes in graph.edges(data=True):
                edge_counts[
                    attributes.get("type", "unknown")
                ] += 1

            if not nx.is_connected(graph):
                disconnected += 1

        except Exception as error:
            failed += 1

            if len(errors) < 20:
                errors.append({
                    "plan_index": index,
                    "error": str(error)
                })

        if (index + 1) % 1000 == 0:
            print(f"Processed {index + 1}/{len(plans)} plans")

    report = {
        "dataset": "ResPlan",
        "total_plans": len(plans),
        "successful_graphs": successful,
        "failed_graphs": failed,
        "empty_graphs": empty_graphs,
        "disconnected_graphs": disconnected,
        "invalid_geometry_count": invalid_geometries,
        "average_nodes": (
            sum(node_sizes) / len(node_sizes)
            if node_sizes else 0
        ),
        "average_edges": (
            sum(edge_sizes) / len(edge_sizes)
            if edge_sizes else 0
        ),
        "max_nodes": max(node_sizes, default=0),
        "max_edges": max(edge_sizes, default=0),
        "room_type_counts": dict(room_counts),
        "strict_edge_type_counts": dict(strict_edge_counts),
        "adjacency_edge_type_counts": dict(edge_counts),
        "errors": errors
    }

    output_file = OUTPUT_DIR / "resplan_audit.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n========== RESPLAN AUDIT ==========")
    print("Total plans:", len(plans))
    print("Successful graphs:", successful)
    print("Failed graphs:", failed)
    print("Empty graphs:", empty_graphs)
    print("Disconnected graphs:", disconnected)
    print("Invalid geometries:", invalid_geometries)

    print("\nAverage nodes:", round(report["average_nodes"], 2))
    print("Average edges:", round(report["average_edges"], 2))

    print("\nRoom types:")
    for name, count in sorted(room_counts.items()):
        print(f"{name}: {count}")

    print("\nAdjacency graph edge types:")
    for name, count in sorted(edge_counts.items()):
        print(f"{name}: {count}")

    print("\nAudit saved to:", output_file)


if __name__ == "__main__":
    main()

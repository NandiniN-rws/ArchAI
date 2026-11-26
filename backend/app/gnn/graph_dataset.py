
import json
from pathlib import Path

import torch
from torch.utils.data import Dataset


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = PROJECT_ROOT / "data" / "processed" / "gnn_dataset"

GRAPHS_FILE = DATA_DIR / "graphs.json"
SPLITS_FILE = DATA_DIR / "splits.json"
METADATA_FILE = DATA_DIR / "metadata.json"


def load_json(path: Path):
    """Load a JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_graph_data():
    """Load graphs, splits and metadata."""

    graphs = load_json(GRAPHS_FILE)
    splits = load_json(SPLITS_FILE)
    metadata = load_json(METADATA_FILE)

    if len(graphs) != metadata["processed_graphs"]:
        raise ValueError("Graph count does not match metadata.")

    return graphs, splits, metadata


def verify_splits(graphs, splits):
    """Check split indices and duplicate fingerprints."""

    required = ["train", "validation", "test"]

    for name in required:
        if name not in splits:
            raise ValueError(f"Missing split: {name}")

    split_sets = {
        name: set(splits[name])
        for name in required
    }

    # Check index validity.
    for name, indices in split_sets.items():
        invalid = [
            i for i in indices
            if not isinstance(i, int) or i < 0 or i >= len(graphs)
        ]

        if invalid:
            raise ValueError(
                f"{name} contains invalid indices: {invalid[:10]}"
            )

    # Check index overlap.
    for i, first in enumerate(required):
        for second in required[i + 1:]:
            overlap = split_sets[first] & split_sets[second]

            if overlap:
                raise ValueError(
                    f"Index leakage between {first} and {second}: "
                    f"{len(overlap)} overlaps"
                )

    # Check fingerprint overlap.
    fingerprints = {
        name: {
            graphs[index]["fingerprint"]
            for index in indices
        }
        for name, indices in split_sets.items()
    }

    for i, first in enumerate(required):
        for second in required[i + 1:]:
            overlap = fingerprints[first] & fingerprints[second]

            if overlap:
                raise ValueError(
                    f"Fingerprint leakage between {first} and "
                    f"{second}: {len(overlap)} overlaps"
                )

    print("Split verification: PASSED")
    print("Fingerprint leakage: NONE")

    for name in required:
        print(f"{name}: {len(split_sets[name])} graphs")

    return split_sets


def calculate_normalization(graphs, train_indices):
    """Calculate feature statistics using training graphs only."""

    features = []

    for index in train_indices:
        graph = graphs[index]
        features.extend(graph["node_features"])

    x = torch.tensor(features, dtype=torch.float32)

    mean = x.mean(dim=0)
    std = x.std(dim=0, unbiased=False)

    # Prevent division by zero.
    std = torch.where(std < 1e-8, torch.ones_like(std), std)

    return mean, std


class ResPlanGraphDataset(Dataset):
    """PyTorch dataset for room-level graph classification."""

    def __init__(self, graphs, indices, mean, std):

        self.graphs = graphs
        self.indices = list(indices)

        self.mean = mean
        self.std = std

    def __len__(self):
        return len(self.indices)

    def __getitem__(self, item):

        graph_index = self.indices[item]
        graph = self.graphs[graph_index]

        x = torch.tensor(
            graph["node_features"],
            dtype=torch.float32
        )

        # Apply training-only normalization.
        x = (x - self.mean) / self.std

        edge_index = torch.tensor(
            graph["edge_indices"],
            dtype=torch.long
        )

        # Convert [num_edges, 2] to [2, num_edges].
        if edge_index.numel() == 0:
            edge_index = torch.empty((2, 0), dtype=torch.long)
        else:
            edge_index = edge_index.t().contiguous()

        y = torch.tensor(
            graph["node_labels"],
            dtype=torch.long
        )

        if len(x) != len(y):
            raise ValueError(
                f"Node feature/label mismatch in graph {graph_index}"
            )

        return {
            "x": x,
            "edge_index": edge_index,
            "y": y,
            "plan_id": graph["plan_id"],
            "fingerprint": graph["fingerprint"]
        }


def prepare_datasets():

    graphs, splits, metadata = load_graph_data()

    split_sets = verify_splits(graphs, splits)

    mean, std = calculate_normalization(
        graphs,
        split_sets["train"]
    )

    train_dataset = ResPlanGraphDataset(
        graphs, split_sets["train"], mean, std
    )

    validation_dataset = ResPlanGraphDataset(
        graphs, split_sets["validation"], mean, std
    )

    test_dataset = ResPlanGraphDataset(
        graphs, split_sets["test"], mean, std
    )

    print("\nFeature normalization:")
    print("Mean:", mean.tolist())
    print("Std:", std.tolist())

    return (
        train_dataset,
        validation_dataset,
        test_dataset,
        mean,
        std,
        metadata
    )


if __name__ == "__main__":

    train, validation, test, mean, std, metadata = (
        prepare_datasets()
    )

    sample = train[0]

    print("\nSample graph:")
    print("Plan ID:", sample["plan_id"])
    print("Node features:", sample["x"].shape)
    print("Edge indices:", sample["edge_index"].shape)
    print("Node labels:", sample["y"].shape)

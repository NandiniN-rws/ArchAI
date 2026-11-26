
from pathlib import Path

import torch
import torch.nn.functional as F

from ..gnn.models import create_model


# ============================================================
# PATHS AND CONFIGURATION
# ============================================================

BACKEND_DIR = Path(__file__).resolve().parents[2]

CHECKPOINT_PATH = (
    BACKEND_DIR / "models" / "graphsage_resplan_v1.pt"
)

DEVICE = torch.device("cpu")


# ============================================================
# GRAPHSAGE INFERENCE AGENT
# ============================================================

class GraphSAGEAgent:

    def __init__(self):

        self.model = None
        self.mean = None
        self.std = None
        self.label_mapping = None
        self.reverse_mapping = None

        self.load_model()

    def load_model(self):

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"GraphSAGE checkpoint not found: {CHECKPOINT_PATH}"
            )

        checkpoint = torch.load(
            CHECKPOINT_PATH,
            map_location=DEVICE,
            weights_only=False
        )

        config = checkpoint["model_config"]

        self.model = create_model(
            model_name="graphsage",
            input_features=config["input_features"],
            hidden_features=config["hidden_features"],
            num_classes=config["num_classes"],
            dropout=config["dropout"]
        ).to(DEVICE)

        self.model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        self.model.eval()

        self.mean = checkpoint["mean"].to(DEVICE)
        self.std = checkpoint["std"].to(DEVICE)

        metadata = checkpoint["metadata"]

        self.label_mapping = metadata["node_label_mapping"]

        self.reverse_mapping = {
            value: key
            for key, value in self.label_mapping.items()
        }

        print("GraphSAGE agent loaded successfully.")
        print("Device:", DEVICE)
        print("Labels:", self.label_mapping)

    # --------------------------------------------------------
    # GRAPH PREDICTION
    # --------------------------------------------------------

    @torch.no_grad()
    def predict_graph(self, graph):

        if self.model is None:
            raise RuntimeError("GraphSAGE model is not loaded.")

        features = torch.tensor(
            graph["node_features"],
            dtype=torch.float32,
            device=DEVICE
        )

        edges = torch.tensor(
            graph["edge_indices"],
            dtype=torch.long,
            device=DEVICE
        )

        if features.ndim != 2:
            raise ValueError("Node features must be a 2D array.")

        if features.shape[1] != self.mean.numel():
            raise ValueError(
                "Feature count does not match training configuration."
            )

        if not torch.isfinite(features).all():
            raise ValueError("Node features contain invalid values.")

        if edges.numel() == 0:
            edges = torch.empty(
                (2, 0),
                dtype=torch.long,
                device=DEVICE
            )
        else:

            if edges.ndim != 2 or edges.shape[1] != 2:
                raise ValueError(
                    "Edge indices must have shape [num_edges, 2]."
                )

            if edges.min() < 0 or edges.max() >= features.shape[0]:
                raise ValueError("Graph contains invalid edge indices.")

            # Match training convention: [2, num_edges]
            edges = edges.t().contiguous()

        # Training-only normalization
        features = (features - self.mean) / self.std

        logits = self.model(features, edges)

        probabilities = F.softmax(logits, dim=1)

        confidence, predicted_classes = probabilities.max(dim=1)

        predictions = []

        for index in range(len(predicted_classes)):

            class_id = int(predicted_classes[index].item())

            predictions.append({
                "node_index": index,
                "predicted_class": class_id,
                "predicted_room_type": self.reverse_mapping.get(
                    class_id,
                    "unknown"
                ),
                "confidence": round(
                    float(confidence[index].item()), 4
                )
            })

        return {
            "model": "GraphSAGE",
            "prediction_type": "room_type_classification",
            "node_count": len(predictions),
            "predictions": predictions
        }

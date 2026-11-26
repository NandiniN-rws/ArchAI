
import torch
import torch.nn as nn
import torch.nn.functional as F

from torch_geometric.nn import SAGEConv, GCNConv, GATConv


class GraphSAGE(nn.Module):
    """GraphSAGE architecture."""

    def __init__(self, input_features=3, hidden_features=64,
                 num_classes=6, dropout=0.3):
        super().__init__()

        self.conv1 = SAGEConv(input_features, hidden_features)
        self.conv2 = SAGEConv(hidden_features, hidden_features)
        self.classifier = nn.Linear(hidden_features, num_classes)
        self.dropout = dropout

    def forward(self, x, edge_index):
        x = F.relu(self.conv1(x, edge_index))
        x = F.dropout(x, p=self.dropout, training=self.training)
        x = F.relu(self.conv2(x, edge_index))
        return self.classifier(x)


class GCN(nn.Module):
    """Graph Convolutional Network baseline."""

    def __init__(self, input_features=3, hidden_features=64,
                 num_classes=6, dropout=0.3):
        super().__init__()

        self.conv1 = GCNConv(input_features, hidden_features)
        self.conv2 = GCNConv(hidden_features, hidden_features)
        self.classifier = nn.Linear(hidden_features, num_classes)
        self.dropout = dropout

    def forward(self, x, edge_index):
        x = F.relu(self.conv1(x, edge_index))
        x = F.dropout(x, p=self.dropout, training=self.training)
        x = F.relu(self.conv2(x, edge_index))
        return self.classifier(x)


class GAT(nn.Module):
    """Graph Attention Network."""

    def __init__(self, input_features=3, hidden_features=64,
                 num_classes=6, dropout=0.3):
        super().__init__()

        self.conv1 = GATConv(
            input_features,
            hidden_features // 4,
            heads=4,
            dropout=dropout
        )

        self.conv2 = GATConv(
            hidden_features,
            hidden_features,
            heads=1,
            concat=False,
            dropout=dropout
        )

        self.classifier = nn.Linear(hidden_features, num_classes)
        self.dropout = dropout

    def forward(self, x, edge_index):
        x = F.elu(self.conv1(x, edge_index))
        x = F.dropout(x, p=self.dropout, training=self.training)
        x = F.elu(self.conv2(x, edge_index))
        return self.classifier(x)


def create_model(model_name, input_features=3,
                 hidden_features=64, num_classes=6,
                 dropout=0.3):

    models = {
        "graphsage": GraphSAGE,
        "gcn": GCN,
        "gat": GAT
    }

    model_name = model_name.lower()

    if model_name not in models:
        raise ValueError(
            f"Unknown model: {model_name}. "
            f"Choose from {list(models.keys())}"
        )

    return models[model_name](
        input_features=input_features,
        hidden_features=hidden_features,
        num_classes=num_classes,
        dropout=dropout
    )


if __name__ == "__main__":

    x = torch.randn(12, 3)

    edge_index = torch.tensor([
        [0, 1, 2, 3, 4, 5, 6, 7],
        [1, 0, 3, 2, 5, 4, 7, 6]
    ], dtype=torch.long)

    for name in ["graphsage", "gcn", "gat"]:
        model = create_model(name)
        output = model(x, edge_index)

        print(f"\n{name.upper()} initialized successfully")
        print("Input shape:", x.shape)
        print("Output shape:", output.shape)
        print(
            "Parameters:",
            sum(p.numel() for p in model.parameters())
        )

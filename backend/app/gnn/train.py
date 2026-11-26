
import csv
import json
import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from torch_geometric.data import Data
from torch_geometric.loader import DataLoader

from .models import create_model
from .graph_dataset import prepare_datasets


# ==================================================
# CONFIGURATION
# ==================================================

SEED = 42
EPOCHS = 30
BATCH_SIZE = 32
LEARNING_RATE = 0.001
WEIGHT_DECAY = 1e-4
PATIENCE = 7

NUM_CLASSES = 6
INPUT_FEATURES = 3
HIDDEN_FEATURES = 64
DROPOUT = 0.3

MODEL_NAMES = ["graphsage", "gcn", "gat"]

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
MODEL_DIR = BACKEND_DIR / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

COMPARISON_JSON = MODEL_DIR / "gnn_model_comparison_v1.json"
COMPARISON_CSV = MODEL_DIR / "gnn_model_comparison_v1.csv"


# ==================================================
# REPRODUCIBILITY
# ==================================================

def set_seed(seed):

    random.seed(seed)
    np.random.seed(seed)

    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ==================================================
# DATA CONVERSION
# ==================================================

def convert_to_pyg(dataset):

    pyg_graphs = []

    for index in range(len(dataset)):

        graph = dataset[index]

        data = Data(
            x=graph["x"],
            edge_index=graph["edge_index"],
            y=graph["y"]
        )

        data.plan_id = graph["plan_id"]

        pyg_graphs.append(data)

    return pyg_graphs


# ==================================================
# CLASS WEIGHTS
# ==================================================

def calculate_class_weights(dataset):

    counts = torch.zeros(
        NUM_CLASSES,
        dtype=torch.float32
    )

    for index in range(len(dataset)):

        labels = dataset[index]["y"]

        counts += torch.bincount(
            labels,
            minlength=NUM_CLASSES
        ).float()

    weights = counts.sum() / counts.clamp(min=1)

    weights = torch.sqrt(weights)

    weights = weights / weights.mean()

    print("\nTraining class distribution:")

    for class_id, count in enumerate(counts.tolist()):
        print(f"Class {class_id}: {int(count)} nodes")

    return weights, counts


# ==================================================
# METRICS
# ==================================================

def calculate_metrics(all_labels, all_predictions):

    confusion = torch.bincount(
        all_labels * NUM_CLASSES + all_predictions,
        minlength=NUM_CLASSES * NUM_CLASSES
    ).reshape(NUM_CLASSES, NUM_CLASSES).float()

    true_positive = confusion.diag()

    false_positive = confusion.sum(dim=0) - true_positive

    false_negative = confusion.sum(dim=1) - true_positive

    precision = (
        true_positive /
        (true_positive + false_positive).clamp(min=1)
    )

    recall = (
        true_positive /
        (true_positive + false_negative).clamp(min=1)
    )

    f1 = (
        2 * precision * recall /
        (precision + recall).clamp(min=1e-8)
    )

    accuracy = (
        true_positive.sum() /
        confusion.sum().clamp(min=1)
    )

    return {
        "accuracy": accuracy.item(),
        "macro_precision": precision.mean().item(),
        "macro_recall": recall.mean().item(),
        "macro_f1": f1.mean().item(),
        "class_precision": precision.tolist(),
        "class_recall": recall.tolist(),
        "class_f1": f1.tolist(),
        "confusion_matrix": confusion.int().tolist()
    }


# ==================================================
# TRAINING
# ==================================================

def train_one_epoch(model, loader, optimizer, criterion):

    model.train()

    total_loss = 0
    total_nodes = 0

    all_labels = []
    all_predictions = []

    for batch in loader:

        batch = batch.to(DEVICE)

        optimizer.zero_grad()

        logits = model(
            batch.x,
            batch.edge_index
        )

        loss = criterion(logits, batch.y)

        loss.backward()

        torch.nn.utils.clip_grad_norm_(
            model.parameters(),
            max_norm=2.0
        )

        optimizer.step()

        total_loss += loss.item() * batch.y.numel()
        total_nodes += batch.y.numel()

        predictions = logits.argmax(dim=1)

        all_labels.append(batch.y.detach().cpu())
        all_predictions.append(predictions.detach().cpu())

    labels = torch.cat(all_labels)
    predictions = torch.cat(all_predictions)

    metrics = calculate_metrics(labels, predictions)

    metrics["loss"] = total_loss / max(total_nodes, 1)

    return metrics


# ==================================================
# EVALUATION
# ==================================================

@torch.no_grad()
def evaluate(model, loader, criterion):

    model.eval()

    total_loss = 0
    total_nodes = 0

    all_labels = []
    all_predictions = []

    for batch in loader:

        batch = batch.to(DEVICE)

        logits = model(
            batch.x,
            batch.edge_index
        )

        loss = criterion(logits, batch.y)

        total_loss += loss.item() * batch.y.numel()
        total_nodes += batch.y.numel()

        predictions = logits.argmax(dim=1)

        all_labels.append(batch.y.cpu())
        all_predictions.append(predictions.cpu())

    labels = torch.cat(all_labels)
    predictions = torch.cat(all_predictions)

    metrics = calculate_metrics(labels, predictions)

    metrics["loss"] = total_loss / max(total_nodes, 1)

    return metrics


# ==================================================
# TRAIN ONE MODEL
# ==================================================

def train_model(
    model_name,
    train_graphs,
    validation_graphs,
    test_graphs,
    class_weights,
    class_counts,
    mean,
    std,
    metadata
):

    print("\n" + "=" * 65)
    print(f"TRAINING: {model_name.upper()}")
    print("=" * 65)

    set_seed(SEED)

    # A separate loader with the same seed for each model.
    generator = torch.Generator()
    generator.manual_seed(SEED)

    train_loader = DataLoader(
        train_graphs,
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=generator
    )

    validation_loader = DataLoader(
        validation_graphs,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    test_loader = DataLoader(
        test_graphs,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    model = create_model(
        model_name,
        input_features=INPUT_FEATURES,
        hidden_features=HIDDEN_FEATURES,
        num_classes=NUM_CLASSES,
        dropout=DROPOUT
    ).to(DEVICE)

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY
    )

    criterion = nn.CrossEntropyLoss(
        weight=class_weights.to(DEVICE)
    )

    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer,
        mode="max",
        factor=0.5,
        patience=2
    )

    best_validation_f1 = -1.0
    best_epoch = 0
    epochs_without_improvement = 0

    best_state = None
    history = []

    model_path = MODEL_DIR / f"{model_name}_resplan_v1.pt"

    # --------------------------------------------------
    # EPOCH LOOP
    # --------------------------------------------------

    for epoch in range(1, EPOCHS + 1):

        train_metrics = train_one_epoch(
            model,
            train_loader,
            optimizer,
            criterion
        )

        validation_metrics = evaluate(
            model,
            validation_loader,
            criterion
        )

        scheduler.step(
            validation_metrics["macro_f1"]
        )

        current_lr = optimizer.param_groups[0]["lr"]

        print(f"\nEpoch {epoch}/{EPOCHS}")

        print(
            f"Train Loss: {train_metrics['loss']:.4f} | "
            f"Train F1: {train_metrics['macro_f1']:.4f}"
        )

        print(
            f"Val Loss: {validation_metrics['loss']:.4f} | "
            f"Val Accuracy: {validation_metrics['accuracy']:.4f} | "
            f"Val F1: {validation_metrics['macro_f1']:.4f}"
        )

        print(f"Learning Rate: {current_lr:.6f}")

        history.append({
            "epoch": epoch,
            "train": train_metrics,
            "validation": validation_metrics
        })

        if validation_metrics["macro_f1"] > best_validation_f1:

            best_validation_f1 = validation_metrics["macro_f1"]
            best_epoch = epoch

            epochs_without_improvement = 0

            # Keep the best weights in memory.
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }

            torch.save(
                {
                    "model_name": model_name,
                    "epoch": best_epoch,
                    "model_state_dict": best_state,
                    "best_validation_f1": best_validation_f1,
                    "mean": mean,
                    "std": std,
                    "metadata": metadata,
                    "model_config": {
                        "input_features": INPUT_FEATURES,
                        "hidden_features": HIDDEN_FEATURES,
                        "num_classes": NUM_CLASSES,
                        "dropout": DROPOUT
                    }
                },
                model_path
            )

            print("Best checkpoint saved!")

        else:

            epochs_without_improvement += 1

        if epochs_without_improvement >= PATIENCE:

            print("\nEarly stopping triggered.")
            break

    # --------------------------------------------------
    # TEST THE BEST CHECKPOINT
    # --------------------------------------------------

    if best_state is None:
        raise RuntimeError(
            f"No best checkpoint created for {model_name}"
        )

    model.load_state_dict(best_state)

    test_metrics = evaluate(
        model,
        test_loader,
        criterion
    )

    print("\nFINAL TEST RESULTS")

    print("Model:", model_name.upper())
    print("Best epoch:", best_epoch)

    print(f"Accuracy: {test_metrics['accuracy']:.4f}")
    print(f"Precision: {test_metrics['macro_precision']:.4f}")
    print(f"Recall: {test_metrics['macro_recall']:.4f}")
    print(f"Macro F1: {test_metrics['macro_f1']:.4f}")

    print("\nConfusion Matrix:")

    for row in test_metrics["confusion_matrix"]:
        print(row)

    result = {
        "model": model_name,
        "best_epoch": best_epoch,
        "best_validation_macro_f1": best_validation_f1,
        "test_metrics": test_metrics,
        "class_counts": class_counts.tolist(),
        "training_history": history,
        "checkpoint": str(model_path)
    }

    print("\nCheckpoint:", model_path)

    return result


# ==================================================
# SAVE COMPARISON RESULTS
# ==================================================

def save_comparison(results):

    comparison = {
        "dataset": "ResPlan",
        "experiment": "Graph neural network architecture comparison",
        "seed": SEED,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "learning_rate": LEARNING_RATE,
        "weight_decay": WEIGHT_DECAY,
        "device": str(DEVICE),
        "split_method": "fingerprint_group_aware",
        "models": results
    }

    with open(
        COMPARISON_JSON,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            comparison,
            file,
            indent=2
        )

    with open(
        COMPARISON_CSV,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Model",
            "Best Epoch",
            "Validation Macro F1",
            "Test Accuracy",
            "Test Precision",
            "Test Recall",
            "Test Macro F1"
        ])

        for result in results:

            metrics = result["test_metrics"]

            writer.writerow([
                result["model"],
                result["best_epoch"],
                result["best_validation_macro_f1"],
                metrics["accuracy"],
                metrics["macro_precision"],
                metrics["macro_recall"],
                metrics["macro_f1"]
            ])

    print("\nComparison JSON saved:", COMPARISON_JSON)
    print("Comparison CSV saved:", COMPARISON_CSV)


# ==================================================
# MAIN
# ==================================================

def main():

    set_seed(SEED)

    print("=" * 65)
    print("FORM/SPACE - GNN ARCHITECTURE COMPARISON")
    print("=" * 65)

    print("\nDevice:", DEVICE)

    print("\nLoading ResPlan datasets...")

    (
        train_dataset,
        validation_dataset,
        test_dataset,
        mean,
        std,
        metadata
    ) = prepare_datasets()

    print("\nConverting datasets to PyTorch Geometric...")

    train_graphs = convert_to_pyg(train_dataset)
    validation_graphs = convert_to_pyg(validation_dataset)
    test_graphs = convert_to_pyg(test_dataset)

    print("\nDataset summary:")
    print("Training graphs:", len(train_graphs))
    print("Validation graphs:", len(validation_graphs))
    print("Test graphs:", len(test_graphs))

    class_weights, class_counts = calculate_class_weights(
        train_dataset
    )

    results = []

    for model_name in MODEL_NAMES:

        result = train_model(
            model_name=model_name,
            train_graphs=train_graphs,
            validation_graphs=validation_graphs,
            test_graphs=test_graphs,
            class_weights=class_weights,
            class_counts=class_counts,
            mean=mean,
            std=std,
            metadata=metadata
        )

        results.append(result)

    # --------------------------------------------------
    # FINAL MODEL COMPARISON
    # --------------------------------------------------

    save_comparison(results)

    print("\n" + "=" * 75)
    print("FINAL GNN MODEL COMPARISON")
    print("=" * 75)

    print(
        f"{'Model':<15}"
        f"{'Accuracy':<13}"
        f"{'Precision':<13}"
        f"{'Recall':<13}"
        f"{'Macro F1':<13}"
    )

    for result in results:

        metrics = result["test_metrics"]

        print(
            f"{result['model']:<15}"
            f"{metrics['accuracy']:<13.4f}"
            f"{metrics['macro_precision']:<13.4f}"
            f"{metrics['macro_recall']:<13.4f}"
            f"{metrics['macro_f1']:<13.4f}"
        )

    best_model = max(
        results,
        key=lambda item: item["test_metrics"]["macro_f1"]
    )

    print("\nHighest test Macro F1:", best_model["model"].upper())

    print("\nAll model training runs completed successfully!")


if __name__ == "__main__":
    main()

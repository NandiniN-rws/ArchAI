
import json

from .gnn_agent import GraphSAGEAgent

DATA_PATH = (
    "data/processed/gnn_dataset/graphs.json"
)


def main():

    with open(DATA_PATH, "r", encoding="utf-8") as file:
        graphs = json.load(file)

    agent = GraphSAGEAgent()

    result = agent.predict_graph(graphs[0])

    print("\nGRAPHSAGE TEST RESULT")
    print("=" * 45)
    print("Model:", result["model"])
    print("Prediction type:", result["prediction_type"])
    print("Nodes:", result["node_count"])

    for prediction in result["predictions"]:
        print(prediction)


if __name__ == "__main__":
    main()

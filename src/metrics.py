import pandas as pd


def accuracy_from_logits(logits, labels):
    return float((logits.argmax(dim=1) == labels).float().mean())


def classification_report_rows(report):
    return [
        {"class": cls, "precision": round(m["precision"], 4), "recall": round(m["recall"], 4),
         "f1-score": round(m["f1-score"], 4), "support": int(m["support"])}
        for cls, m in report.items() if cls != "accuracy" and isinstance(m, dict)
    ]


def report_table(report):
    classes = [cls for cls in report if cls not in ("accuracy", "macro avg", "weighted avg")]
    cls_df = pd.DataFrame([{**report[c], "class": c} for c in classes])[["class", "precision", "recall", "f1-score", "support"]]
    cls_df[["precision", "recall", "f1-score"]] = cls_df[["precision", "recall", "f1-score"]].round(2)

    worst5 = cls_df.sort_values("f1-score").head(5).assign(section="Worst 5")
    best5 = cls_df.sort_values("f1-score", ascending=False).head(5).assign(section="Best 5")

    total_support = int(cls_df["support"].sum())
    summary = pd.DataFrame([
        {"section": "Overall", "class": "accuracy", "precision": None, "recall": None,
         "f1-score": round(report["accuracy"], 2), "support": total_support},
        {"section": "Overall", "class": "macro avg", "precision": round(report["macro avg"]["precision"], 2),
         "recall": round(report["macro avg"]["recall"], 2), "f1-score": round(report["macro avg"]["f1-score"], 2),
         "support": total_support},
        {"section": "Overall", "class": "weighted avg", "precision": round(report["weighted avg"]["precision"], 2),
         "recall": round(report["weighted avg"]["recall"], 2), "f1-score": round(report["weighted avg"]["f1-score"], 2),
         "support": total_support},
    ])

    return pd.concat([summary, best5, worst5], ignore_index=True)[["section", "class", "precision", "recall", "f1-score", "support"]]


def print_accuracy_report(report, model_name, confidence=None):
    width = 64
    print("=" * width)
    print(f"{model_name.upper()} ACCURACY: {report['accuracy'] * 100:.2f}%")
    print("=" * width)
    print(report_table(report).to_string(index=False))
    if confidence is not None:
        print("-" * width)
        print("CONFIDENCE CALIBRATION")
        print(f"Correct-prediction avg confidence: {confidence['correct_avg_confidence']:.2f}")
        print(f"Wrong-prediction avg confidence:   {confidence['wrong_avg_confidence']:.2f}")
        print(f"Calibration gap:                   {confidence['calibration_gap']:.2f}")
    print("=" * width)


def model_comparison_table(report_paths, qubits):
    rows = []
    for name, path in report_paths.items():
        df = pd.read_csv(path)
        macro = df[df["class"] == "macro avg"].iloc[0]
        rows.append({
            "Model": name,
            "Precision": round(macro["precision"], 3),
            "Recall": round(macro["recall"], 3),
            "Accuracy": round(macro["recall"], 3),
            "F1-Score": round(macro["f1-score"], 3),
            "Qubits": qubits.get(name, "N/A"),
        })
    return pd.DataFrame(rows)

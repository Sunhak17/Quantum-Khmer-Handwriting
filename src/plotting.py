from pathlib import Path

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay

PREFERRED_KHMER_FONTS = [
    "Noto Sans Khmer",
    "Khmer OS",
    "Khmer UI",
    "Khmer OS System",
    "Khmer OS Content",
    "Khmer OS Battambang-Kh Auto",
    "Leelawadee UI",
    "Noto Serif Khmer",
]

def khmer_font_name():
    available = {f.name for f in fm.fontManager.ttflist}
    for name in PREFERRED_KHMER_FONTS:
        if name in available:
            return name
    for f in fm.fontManager.ttflist:
        if "khmer" in f.name.lower():
            return f.name
    return None


def khmer_font_prop():
    name = khmer_font_name()
    return fm.FontProperties(family=name) if name else None


def plot_confusion_matrix(y_true, y_pred, labels, title, save_path, khmer_prop=None, cmap="Blues"):
    fig, ax = plt.subplots(figsize=(max(6, len(labels) * 0.35), max(6, len(labels) * 0.35)))
    ConfusionMatrixDisplay.from_predictions(
        y_true, y_pred, labels=labels, ax=ax, cmap=cmap, xticks_rotation=90, colorbar=True,
    )
    ax.set_xticklabels(labels, fontproperties=khmer_prop)
    ax.set_yticklabels(labels, fontproperties=khmer_prop)
    ax.set_title(title)
    plt.tight_layout()
    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path, dpi=150)
    plt.show()

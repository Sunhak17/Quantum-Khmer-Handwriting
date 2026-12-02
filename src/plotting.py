from pathlib import Path

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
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
    n = len(labels)
    fig, ax = plt.subplots(figsize=(max(6, n * 0.32), max(6, n * 0.32)))
    disp = ConfusionMatrixDisplay.from_predictions(
        y_true, y_pred, labels=labels, ax=ax, cmap=cmap, xticks_rotation=90, colorbar=False,
    )
    fig.colorbar(disp.im_, ax=ax, fraction=0.046, pad=0.04)
    cm = disp.confusion_matrix
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            if cm[i, j] == 0:
                disp.text_[i, j].set_text("")
            else:
                disp.text_[i, j].set_fontsize(9 if n > 20 else 11)
    accuracy = float(np.mean(np.asarray(y_true) == np.asarray(y_pred)))
    ax.set_xticklabels(labels, fontproperties=khmer_prop)
    ax.set_yticklabels(labels, fontproperties=khmer_prop)
    ax.set_title(f"{title}")
    plt.tight_layout()
    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path, dpi=150)
    plt.show()

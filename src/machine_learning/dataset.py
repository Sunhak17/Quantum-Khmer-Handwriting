import io

import numpy as np
import pandas as pd
import torch
from PIL import Image

from src.config import IMG_HEIGHT, IMG_WIDTH, RAW_DIR

RAW_SPLITS = ["trainset", "valset", "testset"]

def load_raw_splits():
    return {name: pd.read_parquet(RAW_DIR / f"{name}.parquet") for name in RAW_SPLITS}

def to_pil_image(value):
    if isinstance(value, Image.Image):
        return value
    if isinstance(value, dict):
        if value.get("bytes") is not None:
            return Image.open(io.BytesIO(value["bytes"]))
        if value.get("path"):
            return Image.open(value["path"])
    if isinstance(value, (bytes, bytearray)):
        return Image.open(io.BytesIO(value))
    if isinstance(value, np.ndarray):
        return Image.fromarray(value)
    if isinstance(value, str):
        return Image.open(value)
    raise TypeError(f"Unrecognized image cell type: {type(value)}")

def build_tensors(sub_df, label_map):
    flat = np.stack(sub_df["cleaned"].to_numpy())
    images = torch.tensor(flat.reshape(-1, IMG_HEIGHT, IMG_WIDTH), dtype=torch.float32).unsqueeze(1)
    labels = torch.tensor(sub_df["text"].map(label_map).to_numpy(), dtype=torch.long)
    return images, labels
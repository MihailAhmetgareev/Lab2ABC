from __future__ import annotations

from typing import BinaryIO
from zipfile import BadZipFile, ZipFile

import numpy as np
from sklearn.metrics import accuracy_score
from sklearn.tree import DecisionTreeClassifier


ARRAY_NAMES = ("x_train", "y_train", "x_test", "y_test")
MAX_UNPACKED_BYTES = 64 * 1024 * 1024


def load_dataset(source: BinaryIO) -> dict[str, np.ndarray]:
    try:
        with ZipFile(source) as archive:
            if sorted(archive.namelist()) != sorted(name + ".npy" for name in ARRAY_NAMES):
                raise ValueError("NPZ must contain exactly x_train, y_train, x_test, y_test.")
            if sum(member.file_size for member in archive.infolist()) > MAX_UNPACKED_BYTES:
                raise ValueError("Unpacked dataset exceeds 64 MiB.")
        source.seek(0)
        with np.load(source, allow_pickle=False) as archive:
            arrays = {name: archive[name] for name in ARRAY_NAMES}
    except (BadZipFile, EOFError) as exc:
        raise ValueError("Send a valid NPZ dataset file.") from exc

    for name, values in arrays.items():
        if not isinstance(values, np.ndarray) or values.dtype.kind not in "biuf" or not np.isfinite(values).all():
            raise ValueError(f"{name} must contain finite numeric values.")
    for split in ("train", "test"):
        x, y = arrays[f"x_{split}"], arrays[f"y_{split}"]
        if x.ndim != 2 or y.ndim != 1 or len(x) != len(y) or len(y) == 0:
            raise ValueError(f"{split}: expected a nonempty feature matrix and one label per row.")
    if arrays["x_train"].shape[1] == 0 or arrays["x_train"].shape[1] != arrays["x_test"].shape[1]:
        raise ValueError("Train and test must have the same nonzero number of features.")
    if len(np.unique(arrays["y_train"])) < 2:
        raise ValueError("Training data must contain at least two classes.")
    return arrays


def process_dataset(source: BinaryIO, random_state: int = 42) -> dict:
    arrays = load_dataset(source)
    model = DecisionTreeClassifier(random_state=random_state)
    model.fit(arrays["x_train"], arrays["y_train"])
    predicted = model.predict(arrays["x_test"])
    return {
        "status": "success",
        "train_rows": len(arrays["y_train"]),
        "test_rows": len(arrays["y_test"]),
        "features": arrays["x_train"].shape[1],
        "accuracy": round(float(accuracy_score(arrays["y_test"], predicted)), 4),
        "predictions": [
            {"row_index": index, "actual": actual, "prediction": prediction}
            for index, (actual, prediction) in enumerate(zip(arrays["y_test"].tolist(), predicted.tolist()))
        ],
    }

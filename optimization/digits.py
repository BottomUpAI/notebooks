"""The handwritten digits the 0.3 atom notebooks train on (the same slice as 0.2). Plumbing, kept out of the lessons.

A slice of MNIST (LeCun, Cortes and Burges; CC BY-SA 3.0): the first 10,000 training images and the
first 2,000 test images, each 28 by 28 pixels, stored in data/mnist-12k.npz with brightness 0 to 255.
The slice is in the repo, so nothing is downloaded and the numbers in the notebooks repeat.
"""
from pathlib import Path

import numpy as np
import torch

_FILE = Path(__file__).resolve().parent.parent / "data" / "mnist-12k.npz"


def load_digits():
    """x_train (10000, 28, 28), y_train (10000,), x_test (2000, 28, 28), y_test (2000,).

    Brightness is scaled to 0..1 as float32; labels are int64.
    """
    d = np.load(_FILE)
    def images(a):
        return torch.tensor(a, dtype=torch.float32) / 255
    return images(d["x_train"]), torch.tensor(d["y_train"]), images(d["x_test"]), torch.tensor(d["y_test"])

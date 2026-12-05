"""The training loop and evaluation for the 0.3 notebooks. Plumbing, kept out of the lessons.

The loop is the one you wrote in 0.2 · 1, with one change: the optimizer is handed in, so the same
loop runs torch's optimizers and yours. Anything with zero_grad() and step() will do.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


def make_mlp(hidden=100):
    """0.2 · 1's network from torch's own pieces: (N, 28, 28) images in, (N, 10) logits out."""
    return nn.Sequential(nn.Flatten(), nn.Linear(28 * 28, hidden), nn.ReLU(), nn.Linear(hidden, 10))


def fit(model, x, y, optimizer, epochs=1, batch_size=64):
    """Train in place. The loss of every batch comes back, in order."""
    losses = []
    for _ in range(epochs):
        model.train()
        for start in range(0, len(x), batch_size):
            loss = F.cross_entropy(model(x[start:start + batch_size]), y[start:start + batch_size])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
    return losses


def evaluate(model, x, y, batch_size=500):
    """The fraction of x the model labels as y says, with nothing recorded."""
    model.eval()
    right = 0
    with torch.no_grad():
        for start in range(0, len(x), batch_size):
            guesses = model(x[start:start + batch_size]).argmax(dim=-1)
            right += (guesses == y[start:start + batch_size]).sum().item()
    return right / len(x)

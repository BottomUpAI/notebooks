"""Notebook 1's training loop and evaluation, for notebooks 2 and 3. Plumbing, kept out of the lessons.

The same steps you wrote there, with torch's own pieces: F.cross_entropy for the loss and
torch.optim.SGD for the step and for clearing gradients. Two lines are new, and notebook 3 explains them:
fit() calls model.train() and evaluate() calls model.eval().
"""
import torch
import torch.nn.functional as F


def fit(model, x, y, epochs, lr, batch_size):
    """Train in place. One number per epoch comes back: the mean of that epoch's batch losses."""
    optimizer = torch.optim.SGD(model.parameters(), lr=lr)
    history = []
    for _ in range(epochs):
        model.train()
        losses = []
        for start in range(0, len(x), batch_size):
            loss = F.cross_entropy(model(x[start:start + batch_size]), y[start:start + batch_size])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
        history.append(sum(losses) / len(losses))
    return history


def evaluate(model, x, y, batch_size=500):
    """The fraction of x the model labels as y says, with nothing recorded."""
    model.eval()
    right = 0
    with torch.no_grad():
        for start in range(0, len(x), batch_size):
            guesses = model(x[start:start + batch_size]).argmax(dim=-1)
            right += (guesses == y[start:start + batch_size]).sum().item()
    return right / len(x)

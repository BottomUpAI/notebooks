# Cards: *What is torch.nn really?* (ARENA 0.0)

All in `Boot Camp::Tensors` (moved from `Boot Camp::ML` on Dec 8, 2026) on `exec-python-v1`, tagged `exec::python` `topic::torch` `use::interview` `how::requested` `src::arena::0.0`. Drawn only from Nathan's notebook (`~/Projects/BottomUpLabs/notebooks/arena-preparation/torch-nn-really`). Pushed 2026-11-07; every answer and one alternative per card was run after reading it back from Anki.

1. Log-softmax by hand: `x - x.exp().sum(-1).log().unsqueeze(-1)` (allclose).
2. NLL by hand: `-logp[range(y.shape[0]), y].mean()` (allclose).
3. Accuracy: `(out.argmax(dim=1) == y).float().mean()`.
4. Cross-entropy from parts: `F.nll_loss(F.log_softmax(x, -1), y)` (allclose).
5. `nn.Linear(784, 10).weight.shape` is `(10, 784)`, out × in.
6. `nn.Linear(784, 10)` parameter count: 7850.
7. Flat MNIST to conv input: `xb.view(-1, 1, 28, 28)`.
8. `Conv2d(1, 16, kernel_size=3, stride=2, padding=1)` on 28×28 gives `(64, 16, 14, 14)`.
9. Global average pool: `x.mean((2, 3))` (allclose). Changed Nov 13: the reference was the tutorial's `F.adaptive_avg_pool2d(x, 1).view(x.size(0), -1)`, which was pure memorization; that form now sits in the notes, to recognize only.
10. Batches per epoch: `(n - 1) // bs + 1`.
11. `len(DataLoader(100 items, batch_size=32))` is 4.

Six conceptual cards (no_grad on updates, zeroing grads, train/eval, validation batch size, nn.Parameter, logits into cross-entropy) were drafted and dropped: Nathan wants only cards whose answers get checked.

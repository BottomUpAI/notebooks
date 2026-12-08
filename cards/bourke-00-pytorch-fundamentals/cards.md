# Cards: Bourke 00 *PyTorch Fundamentals*

All in `Boot Camp::Tensors` (moved from `Boot Camp::ML` on Dec 8, 2026) on `exec-python-v1`, tagged `exec::python` `topic::torch` `topic::indexing` `use::interview` `how::requested` `src::bourke::00`. Full fields in [`cards.json`](cards.json).

## Indexing (requested Nov 12)

Approved as drafted and pushed to Anki on 2026-11-12 (16 notes). The first four are the section's own examples on a (2, 3, 4) tensor (distinct sizes, so a wrong dim can't pass by accident); the rest change one thing at a time: the shape, negative indices, `...`, keeping a dim, slices and steps, and named axes (images, sequences). The drill compares values, so any spelling that gives the same tensor passes.

1. `x: (2, 3, 4)`. All of dim 0, index 0 of dim 1. Shape (2, 4). `x[:, 0]`
2. `x: (2, 3, 4)`. All of dims 0 and 1, index 1 of dim 2. Shape (2, 3). `x[:, :, 1]`
3. `x: (2, 3, 4)`. All of dim 0, index 1 of dim 1 and index 1 of dim 2. Shape (2,). `x[:, 1, 1]`
4. `x: (2, 3, 4)`. Index 0 of dim 0 and index 0 of dim 1, all of dim 2. Shape (4,). `x[0, 0, :]`
5. `x: (2, 3, 4)`. The single value at index 1 of dim 0, index 2 of dim 1, index 3 of dim 2. `x[1, 2, 3]`
6. `v: (5, 3, 2)`. Index 2 of dim 1, everything else kept. Shape (5, 2). `v[:, 2]`
7. `b: (4, 2, 5)`. The last index of the last dim, everything else kept. Shape (4, 2). `b[..., -1]`
8. `imgs: (batch 3, height 4, width 5)`. The top row of every image. Shape (3, 5). `imgs[:, 0]`
9. `imgs: (batch 3, height 4, width 5)`. The left column of every image. Shape (3, 4). `imgs[:, :, 0]`
10. `imgs: (batch 3, height 4, width 5)`. The last image. Shape (4, 5). `imgs[-1]`
11. `x: (2, 3, 4)`. Index 0 of dim 1, but keep that dim. Shape (2, 1, 4). `x[:, 0:1]`
12. `x: (2, 3, 4)`. All of dim 0, indices 1 and 2 of dim 1. Shape (2, 2, 4). `x[:, 1:]`
13. `seq: (batch 2, position 6, d 3)`. The vector at the final position of every sequence. Shape (2, 3). `seq[:, -1]`
14. `seq: (batch 2, position 6, d 3)`. The first two positions of every sequence. Shape (2, 2, 3). `seq[:, :2]`
15. `seq: (batch 2, position 6, d 3)`. Every other position, starting from position 0. Shape (2, 3, 3). `seq[:, ::2]`
16. `logits: (batch 2, position 6, vocab 3)`. For every sequence, the value for vocab index 0 at the final position. Shape (2,). `logits[:, -1, 0]`

## The rest of the notebook (drafted Nov 12)

Approved and pushed to Anki on 2026-11-12 (17 notes). From his finished cells: creation, dtypes, matmul and shape errors, aggregation, reshaping, NumPy. Concepts and translations, with the einops form accepted wherever one exists. Tagged as above without `topic::indexing`. Full fields in [`cards-rest.json`](cards-rest.json).

17. `x: (3, 4)` of ints. A tensor of zeros with x's shape. `t.zeros_like(x)`
18. The tensor [0, 10, 20, ..., 90]. `t.arange(0, 100, 10)`
19. `x: (6,)`, dtype int64. Its mean. (`x.mean()` raises: mean needs a float dtype.) `x.float().mean()` (allclose)
20. `a: (3, 2)`, `b: (3, 2)`. `a @ b` raises a shape error. The matrix product that comes out (3, 3). `a @ b.T`
21. `a: (3, 2)`, `b: (3, 2)`. The matrix product that comes out (2, 2). `a.T @ b`
22. `a: (4, 3)`, `b: (3, 5)`. Write the shape of `a @ b` as a tuple, without computing it. `(4, 5)`
23. `v: (4,)`. Its dot product with itself, a single number. `v @ v`
24. `x: (9,)`. The position of its smallest value. `x.argmin()`
25. `x: (8,)`. The same values as 2 rows of 4. `x.reshape(2, 4)`
26. `x: (7,)`; `z = x.view(1, 7)`; then `z[:, 0] = 5`. Did `x[0]` change too? Answer True or False. `True`
27. `x: (1, 7)`. Drop the size-1 dim. Shape (7,). `x.squeeze()`
28. `x: (2, 3)`. Add a size-1 dim in the middle. Shape (2, 1, 3). `x.unsqueeze(1)`
29. `img: (height 4, width 5, channels 3)`. Channels first. Shape (3, 4, 5). `img.permute(2, 0, 1)`
30. `x: (4,)`. Three copies of x as rows. Shape (3, 4). `t.stack([x, x, x])`
31. `x: (4,)`. Three copies of x as columns. Shape (4, 3). `t.stack([x, x, x], dim=1)`
32. `x` is a tensor that may be on the GPU. As a NumPy array, wherever it is. `x.cpu().numpy()`
33. `arr`: a NumPy array made by `np.arange(1.0, 8.0)`. As a tensor a float32 model can take. `t.from_numpy(arr).float()` (dtype checked; reworded 2026-11-14 from "write the dtype", which tested the fact and not the reflex)

## Harder combinations (Nov 12)

Nathan asked for more varieties at higher complexity ("I hardly imagine we'll have too many cards on PyTorch fundamentals"). Pushed to Anki on 2026-11-12 (26 notes) on that go-ahead; he strikes any he doesn't want. Each chains two or three of the notebook's moves, or steps just past it: multi-dim slices, masks, `where`, per-dim aggregation, `-1` in reshape, `cat` against `stack`, a linear layer by hand. Full fields in [`cards-more.json`](cards-more.json).

34. `imgs: (batch 3, height 4, width 5)`. The top-left 2×2 corner of every image. Shape (3, 2, 2). `imgs[:, :2, :2]`
35. `imgs: (batch 3, height 4, width 5)`. The bottom-right pixel of every image. Shape (3,). `imgs[:, -1, -1]`
36. `imgs: (batch 3, height 4, width 5)`. Trim a 1-pixel border off every image. Shape (3, 2, 3). `imgs[:, 1:-1, 1:-1]`
37. `imgs: (batch 3, height 4, width 5)`. Every second row and every second column of every image. Shape (3, 2, 3). `imgs[:, ::2, ::2]`
38. `imgs: (batch 3, height 4, width 5)`. Every image mirrored left to right. (`imgs[..., ::-1]` raises: torch has no negative steps.) `imgs.flip(-1)`
39. `seq: (batch 2, position 6)` of token ids. Everything except the last position. Shape (2, 5). `seq[:, :-1]`
40. `seq: (batch 2, position 6)` of token ids. Everything except the first position. Shape (2, 5). `seq[:, 1:]`
41. `x: (3, 4)`. All of its values greater than 5, as a 1-D tensor. `x[x > 5]`
42. `x: (3, 4)`. How many of its values are greater than 5. `(x > 5).sum()`
43. `x: (3, 4)`. The same tensor with every value of 5 or less replaced by 0. `t.where(x > 5, x, 0)`
44. `m: (4, 3)`. The rows whose first entry is even. Shape (2, 3). `m[m[:, 0] % 2 == 0]`
45. `scores: (students 4, tests 3)`. Each student's best score. Shape (4,). `scores.max(dim=1).values`
46. `scores: (students 4, tests 3)`. Which test (0, 1 or 2) was each student's best. Shape (4,). `scores.argmax(dim=1)`
47. `scores: (students 4, tests 3)`. The row of scores for the student with the highest total. Shape (3,). `scores[scores.sum(dim=1).argmax()]`
48. `x: (2, 3, 4)`. Flatten everything except dim 0. Shape (2, 12). `x.reshape(2, -1)`
49. `x: (12,)`. As 3 columns, with the number of rows worked out for you. Shape (4, 3). `x.reshape(-1, 3)`
50. `x: (3, 4)`. Its values read column by column, as a 1-D tensor of 12. (`x.T.view(-1)` raises.) `x.T.flatten()`
51. `x: (1, 3, 1, 4)`. Drop only the first size-1 dim. Shape (3, 1, 4). `x.squeeze(0)`
52. `a: (2, 3)`, `b: (2, 3)`. b's rows placed under a's rows. Shape (4, 3). `t.cat([a, b])`
53. `a: (2, 3)`, `b: (2, 3)`. b's columns placed to the right of a's. Shape (2, 6). `t.cat([a, b], dim=1)`
54. `a: (2, 3)`, `b: (2, 3)`. Pair them up along a new last dim, so out[i, j] = [a[i, j], b[i, j]]. Shape (2, 3, 2). `t.stack([a, b], dim=-1)`
55. `imgs: (batch 2, height 3, width 4, channels 3)`. Channels moved to just after batch. Shape (2, 3, 3, 4). `imgs.permute(0, 3, 1, 2)`
56. `X: (samples 5, features 3)`, `w: (3,)`, `b`: a number. The linear model's prediction for every sample. Shape (5,). `X @ w + b`
57. `X: (samples 5, in 3)`, `W: (out 2, in 3)` (the layout `nn.Linear` stores), `b: (2,)`. The layer's output. Shape (5, 2). `X @ W.T + b`
58. `a: (2, 3)`. Write the shape of `(a @ a.T) @ a` as a tuple, without computing it. `(2, 3)`
59. `x`: float32 values [1.9, 2.5, -0.5]. As int64. `x.long()`

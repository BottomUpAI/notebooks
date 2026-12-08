# Cards: ARENA 0.0 tensor exercises (broadcasting, indexing, einsum)

All in `Boot Camp::Tensors` (moved from `Boot Camp::ML` on Dec 8, 2026) on `exec-python-v1`, tagged `exec::python` `topic::torch` `use::interview` `how::requested` `src::arena::0.0`. Building blocks for the einops-and-broadcasting and einsum exercises, done and not yet done: each card is one piece a step below an exercise, posed differently (another axis, 1D instead of batched), so the exercise itself stays Nathan's to compose. Drafted from the exercise docstrings, never their solutions. Full fields in [`cards.json`](cards.json). Pushed 2026-11-10; each answer and its alternatives were run after reading it back from Anki.

1. `m: (4, 3)`. Divide each row by its L2 norm. `m / m.norm(dim=1, keepdim=True)` (allclose).
2. `m: (4, 3)`. Divide each column by its L2 norm. `m / m.norm(dim=0, keepdim=True)` (allclose).
3. `m: (4, 3)`. Subtract each row's mean from that row. `m - m.mean(dim=1, keepdim=True)` (allclose).
4. `a: (4, 3)`. The (4, 4) matrix of dot products between every pair of rows. `a @ a.T`.
5. `a: (4, 3)`. The (3, 3) matrix of dot products between every pair of columns. `a.T @ a`.
6. `x: (5, 3)`, `y: (4, 3)`. The (5, 4) matrix of dot products of each row of x with each row of y. `x @ y.T`.
7. `x: (5,)`, `y: (3,)`. The (5, 3) table out[i, j] = x[i] + y[j], no loops. `x[:, None] + y`.
8. `temps: (21,)`, three weeks of days. Subtract each week's mean from each day in it. `temps - repeat(reduce(temps, "(w 7) -> w", "mean"), "w -> (w 7)")` (allclose).
9. `probs: (4,)` sums to 1; `u: (6,)` uniform in [0, 1). For each u, the index of the event it picks, no loops. `(u[:, None] > probs.cumsum(0)).sum(-1)`.
10. `s: (3, 5)`. The index of the largest value in each column. `s.argmax(dim=0)`.
11. `v: (6,)` bools. The fraction that are True. `v.float().mean()` (allclose).
12. `letters: (5,)`, `idx: (7,)` ints in [0, 5). The (7,) tensor whose k-th entry is letters[idx[k]]. `letters[idx]`.
13. `m: (3, 4)`, `rows: (5,)`, `cols: (5,)`. The (5,) values m[rows[k], cols[k]]. `m[rows, cols]`.
14. `m: (3, 4, 5)`, `c: (3,)` an int tensor holding one coordinate. The single value at that coordinate. `m[tuple(c)]`.
15. `m: (3, 4)`, `idx: (2, 4)` ints in [0, 3). out[i][j] = m[idx[i][j]][j]. `m.gather(0, idx)`.
16. `m: (3, 4)`, values near 1000. Each row's max, shape (3, 1). `m.max(dim=1, keepdim=True).values`.
17. `x: (4,)`, values near 1000. log(sum(exp(x))) without getting inf, and without t.logsumexp. `x.max() + (x - x.max()).exp().sum().log()` (allclose).
18. `m: (3, 4)`, positive. Divide each row by its sum, so each row sums to 1. `m / m.sum(dim=1, keepdim=True)` (allclose).
19. `a: (3, 3)`. Its diagonal as (3,), with einsum. `einsum(a, 'i i -> i')`.
20. `a: (3, 4)`. Each column's sum, with einsum. `einsum(a, 'i j -> j')`.
21. `a: (2, 3, 4)`, `b: (2, 4, 5)`. Batched matmul, (2, 3, 5), with einsum. `einsum(a, b, 'b i k, b k j -> b i j')`.
22. `a: (5, 1)`, `b: (3,)`. Write the shape of a + b as a tuple, without computing it. `(5, 3)`.
23. `a: (2, 1, 4)`, `b: (3, 1)`. Write the shape of a * b as a tuple, without computing it. `(2, 3, 4)`.
24. `x: (5,)`. Make it a column, (5, 1). `x[:, None]`.
25. `x: (5,)`. Make it a row, (1, 5). `x[None, :]`.
26. `a: (3, 4)`. The sum of every element, with einsum. `einsum(a, 'i j ->')`.
27. `x, y: (5,)`. Their elementwise product, (5,), with einsum. `einsum(x, y, 'i, i -> i')`.
28. `a: (2, 3)`, `v: (4,)`. out[i, j, k] = a[i, j] * v[k], with einsum. `einsum(a, v, 'i j, k -> i j k')`.
29. `v: (3,)`, `a: (3, 4)`. vᵀa, shape (4,), with einsum. `einsum(v, a, 'i, i j -> j')`.
30. `a: (3, 4)`. Each column's sum, with torch.einsum (not einops). `t.einsum('ij->j', a)`.

Added 2026-11-10, also tagged `topic::einops`: einops and torch side by side, image shapes, and a look ahead to transformers (cards 41–43).
31. `m: (3, 4)`. Each row's standard deviation, (3,), with einops reduce. `reduce(m, "r c -> r", t.std)` (allclose).
32. `m: (3, 4)`. Each column's max, kept as shape (1, 4), with einops. `reduce(m, "r c -> 1 c", "max")`.
33. `x: (24,)`, 4 days of 6 readings each, day by day. The index (0–5) of each day's highest reading. `rearrange(x, "(d h) -> d h", h=6).argmax(dim=1)`.
34. `w: (3,)`, one value per week. Give each of 21 days its week's value: [a a a a a a a b b ...]. `repeat(w, "w -> (w 7)")`.
35. `w: (3,)`. Tile it 4 times: [a b c a b c ...], (12,). `repeat(w, "w -> (4 w)")`.
36. `m: (3, 4)`. Rescale each row to run from 0 to 1 (min → 0, max → 1). `(m - m.amin(1, keepdim=True)) / (m.amax(1, keepdim=True) - m.amin(1, keepdim=True))` (allclose).
37. `ims: (b, c, h, w)`. The mean of each channel over the whole batch, shape (c,). `reduce(ims, "b c h w -> c", "mean")` (allclose).
38. `ims: (b, c, h, w)`. Subtract each channel's mean (over batch, height, width) from that channel. `ims - reduce(ims, "b c h w -> 1 c 1 1", "mean")` (allclose).
39. `x: (b, c, h, w)`. Flatten each example for a linear layer: (b, c·h·w). `rearrange(x, "b c h w -> b (c h w)")`.
40. `img: (c, 4, 6)`. Cut it into 2×2 patches: (number of patches, c·2·2), patches in row order. `rearrange(img, "c (h p1) (w p2) -> (h w) (c p1 p2)", p1=2, p2=2)`.
41. `x: (b, s, 12)`. Split the last axis into 3 heads of 4 and move heads before s: (b, 3, s, 4). `rearrange(x, "b s (h d) -> b h s d", h=3)`.
42. `y: (b, h, s, d)`. Merge the heads back: (b, s, h·d). `rearrange(y, "b h s d -> b s (h d)")`.
43. `q, k: (b, h, s, d)`. Attention scores (b, h, s, s): every query dotted with every key, per head, with einsum. `einsum(q, k, "b h sq d, b h sk d -> b h sq sk")`.

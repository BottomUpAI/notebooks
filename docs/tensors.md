# Tensors

**Draft for Nathan's review (Dec 5, 2026).** The outline of the `tensors` notebook family: what it teaches, in what order, under which names, and which existing cards each notebook gives a home to. Notebook 01 is built; 02 to 14 are planned here and not built. Notebook and exercise names become URLs and card tags and never change once used, so the names below are the thing to read most carefully.

**Pace:** notebooks 02 onward are built one at a time, each after Nathan finishes the one before, so what he trips on shapes the next.

The family exists because about 230 one-line code cards were added to Anki with no notebook behind them, and the rule since Dec 5 is that every card has a notebook ([`decks.md`](decks.md)). It follows the ML atom format ([`ml.md`](ml.md)): numbered sections that change one thing, a worked instance before each general statement, `# Exercise N` cells with a `check` cell and a collapsed solution, a closing *Vary it*. It reports through `tools/lesson.py` and is listed under `ML` in `tracker.SUBJECTS`.

## The hub: the index sentence

An **index sentence** says what one cell of a result is:

```
out[n] = logp[n, y[n]]                 one log-probability per row
out[i, k] = sum over j of A[i, j] * B[j, k]     the matrix product
out[n, i, j] = u[n, i] if j == 0 else v[n, i]   two vectors side by side, for every n
```

Every other way of writing an operation (a plain loop, NumPy, PyTorch, an einsum pattern, an einops pattern, linear algebra notation) translates to the sentence and back. With the sentence as a hub, n forms cost 2n translations instead of n². Each notebook teaches a few sentences and, for each, the forms that say it.

Three rules for reading a sentence, used everywhere below:

1. The letters on the left are the result's axes, in order. A letter's range is the length of the axis it indexes on the right.
2. A letter that appears only on the right is summed (or maxed, or whatever the sentence says) away.
3. A loop is the sentence read out: one `for` per letter, the sentence as the body.

## The table: one row per concept, one column per form

Each row is a concept; each column is a form. A blank cell means the form has no way to say it. The loop column gives the loop's header and body on one line. `R`, `C`, `N` are lengths; `m` is 2-D, `x` is whatever the row needs. The einsum column is the pattern, as `einops.einsum(..., pattern)` takes it; `torch.einsum` takes the same letters without spaces (`"ij,jk->ik"`).

Later cards will be "this concept, given in form A: write it in form B", with the pair changing from review to review. They are not built yet.

### Notebook 01: cells, sentences and storage

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| one cell | `out = m[i, j]` | | `m[i, j]` | `m[i, j]` | | | $M_{ij}$ |
| entry by entry | `out[i] = 2 * x[i]` | `for i: out[i] = 2 * x[i]` | `2 * x` | `2 * x` | | | $2\mathbf{x}$ |
| one row | `out[j] = m[r, j]` | `for j: out[j] = m[r, j]` | `m[r]` | `m[r]` | | | |
| one column | `out[i] = m[i, c]` | `for i: out[i] = m[i, c]` | `m[:, c]` | `m[:, c]` | | | |
| transpose | `out[i, j] = m[j, i]` | `for i: for j: out[i, j] = m[j, i]` | `m.T` | `m.T` | `"i j -> j i"` | `rearrange(m, "i j -> j i")` | $M^\top$ |
| read a flat run as rows (reshape) | `out[i, j] = v[i * C + j]` | `for i: for j: out[i, j] = v[i * C + j]` | `v.reshape(R, C)` | `v.reshape(R, C)` | | `rearrange(v, "(r c) -> r c", c=C)` | |
| read rows as a flat run (flatten) | `out[i * C + j] = m[i, j]` | `for i: for j: out[i * C + j] = m[i, j]` | `m.reshape(-1)` | `m.flatten()` | | `rearrange(m, "r c -> (r c)")` | |

### Notebook 02: making tensors

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| count in steps | `out[i] = start + i * step` | `for i: out[i] = start + i * step` | `np.arange(start, stop, step)` | `torch.arange(start, stop, step)` | | | |
| evenly spaced, both ends kept | `out[i] = lo + i * (hi - lo) / (n - 1)` | `for i: out[i] = lo + i * (hi - lo) / (n - 1)` | `np.linspace(lo, hi, n)` | `torch.linspace(lo, hi, n)` | | | |
| one value everywhere | `out[i, j] = c` | `for i: for j: out[i, j] = c` | `np.full((R, C), c)` | `torch.full((R, C), c)` | | | |
| identity | `out[i, j] = 1 if i == j else 0` | `for i: out[i, i] = 1` | `np.eye(n)` | `torch.eye(n)` | | | $I$ |
| a vector on the diagonal | `out[i, j] = v[i] if i == j else 0` | `for i: out[i, i] = v[i]` | `np.diag(v)` | `torch.diag(v)` | | | $\mathrm{diag}(\mathbf{v})$ |
| upper triangle | `out[i, j] = m[i, j] if j >= i else 0` | `for i: for j: out[i, j] = m[i, j] if j >= i else 0` | `np.triu(m)` | `torch.triu(m)` | | | |

### Notebook 03: slices

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| hold one index still (the axis goes) | `out[i, k] = x[i, c, k]` | `for i: for k: out[i, k] = x[i, c, k]` | `x[:, c]` | `x[:, c]` | | | |
| hold the last index still | `out[i, j] = x[i, j, c]` | `for i: for j: out[i, j] = x[i, j, c]` | `x[..., c]` | `x[..., c]` | | | |
| keep a range | `out[i, j] = x[i, a + j]` | `for i: for j: out[i, j] = x[i, a + j]` | `x[:, a:b]` | `x[:, a:b]` | | | |
| every s-th | `out[i, j] = x[i, s * j]` | `for i: for j: out[i, j] = x[i, s * j]` | `x[:, ::s]` | `x[:, ::s]` | | | |
| hold one index still, keep the axis | `out[i, 0, k] = x[i, c, k]` | `for i: for k: out[i, 0, k] = x[i, c, k]` | `x[:, c:c+1]` | `x[:, c:c+1]` | | | |
| reverse an axis | `out[i, j] = x[i, C - 1 - j]` | `for i: for j: out[i, j] = x[i, C - 1 - j]` | `x[:, ::-1]` | `x.flip(1)` | | | |

### Notebook 04: sum out an axis

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| sum everything | `out = sum over i, j of m[i, j]` | `for i: for j: out += m[i, j]` | `m.sum()` | `m.sum()` | `"i j ->"` | `reduce(m, "i j ->", "sum")` | |
| sum out an axis | `out[i] = sum over j of m[i, j]` | `for i: for j: out[i] += m[i, j]` | `m.sum(axis=1)` | `m.sum(dim=1)` | `"i j -> i"` | `reduce(m, "i j -> i", "sum")` | $M\mathbf{1}$ |
| the largest along an axis | `out[i] = max over j of m[i, j]` | `for i: for j: out[i] = max(out[i], m[i, j])` | `m.max(axis=1)` | `m.max(dim=1).values`, `m.amax(1)` | | `reduce(m, "i j -> i", "max")` | |
| where the largest is | `out[i] = the j whose m[i, j] is largest` | `for i: for j: if m[i, j] > m[i, out[i]]: out[i] = j` | `m.argmax(axis=1)` | `m.argmax(dim=1)` | | | |
| sum out an axis, keep it at length 1 | `out[i, 0] = sum over j of m[i, j]` | `for i: for j: out[i, 0] += m[i, j]` | `m.sum(axis=1, keepdims=True)` | `m.sum(dim=1, keepdim=True)` | | `reduce(m, "i j -> i 1", "sum")` | |
| running sum | `out[i] = sum over k <= i of x[k]` | `for i: out[i] = out[i - 1] + x[i]` | `np.cumsum(x)` | `x.cumsum(0)` | | | |
| sum out an axis in log space | `out[i] = log(sum over j of exp(m[i, j]))` | `for i: for j: total[i] += exp(m[i, j] - top[i])`, then `out[i] = top[i] + log(total[i])` | `np.logaddexp.reduce(m, axis=1)` | `m.logsumexp(dim=1)` | | | |

### Notebook 05: lists and masks

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| look up a list of positions | `out[k] = x[idx[k]]` | `for k: out[k] = x[idx[k]]` | `x[idx]` | `x[idx]` | | | |
| pick one item per row (two index lists pair up) | `out[n] = m[n, y[n]]` | `for n: out[n] = m[n, y[n]]` | `m[np.arange(N), y]` | `m[torch.arange(N), y]` | | | |
| the same columns from every row (a slice crosses) | `out[i, k] = m[i, cols[k]]` | `for i: for k: out[i, k] = m[i, cols[k]]` | `m[:, cols]` | `m[:, cols]` | | | |
| keep where a test holds | `out = the x[i, j] above 5, in reading order` | `for i: for j: if x[i, j] > 5: out.append(x[i, j])` | `x[x > 5]` | `x[x > 5]` | | | |
| choose entry by entry | `out[i, j] = a[i, j] if c[i, j] else b[i, j]` | `for i: for j: out[i, j] = a[i, j] if c[i, j] else b[i, j]` | `np.where(c, a, b)` | `torch.where(c, a, b)` | | | |

### Notebook 06: broadcasting

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| a table from two vectors | `out[i, j] = x[i] + y[j]` | `for i: for j: out[i, j] = x[i] + y[j]` | `x[:, None] + y` | `x[:, None] + y` | | | |
| a vector against every row | `out[i, j] = m[i, j] * v[j]` | `for i: for j: out[i, j] = m[i, j] * v[j]` | `m * v` | `m * v` | `"i j, j -> i j"` | | $M\,\mathrm{diag}(\mathbf{v})$ |
| a vector against every column | `out[i, j] = m[i, j] * v[i]` | `for i: for j: out[i, j] = m[i, j] * v[i]` | `m * v[:, None]` | `m * v[:, None]` | `"i j, i -> i j"` | | $\mathrm{diag}(\mathbf{v})\,M$ |
| add an axis of length 1 | `out[i, 0] = x[i]` | `for i: out[i, 0] = x[i]` | `x[:, None]` | `x[:, None]`, `x.unsqueeze(1)` | | `rearrange(x, "i -> i 1")` | |
| drop an axis of length 1 | `out[i] = x[i, 0]` | `for i: out[i] = x[i, 0]` | `x.squeeze(1)` | `x.squeeze(1)` | | `rearrange(x, "i 1 -> i")` | |
| the same row, R times | `out[i, j] = x[j]` | `for i: for j: out[i, j] = x[j]` | `np.broadcast_to(x, (R, C))` | `x.expand(R, C)` | | `repeat(x, "j -> i j", i=R)` | |

### Notebooks 07 and 08: gather

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| pick within each row, the column stored per cell | `out[i, j] = m[i, idx[i, j]]` | `for i: for j: out[i, j] = m[i, idx[i, j]]` | `np.take_along_axis(m, idx, axis=1)` | `m.gather(1, idx)` | | | |
| pick within each column, the row stored per cell | `out[i, j] = m[idx[i, j], j]` | `for i: for j: out[i, j] = m[idx[i, j], j]` | `np.take_along_axis(m, idx, axis=0)` | `m.gather(0, idx)` | | | |
| write to stored positions | `out[i, idx[i, j]] = src[i, j]` | `for i: for j: out[i, idx[i, j]] = src[i, j]` | `np.put_along_axis(out, idx, src, axis=1)` | `out.scatter(1, idx, src)` | | | |

### Notebook 09: stack and split

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| stack along a new first axis | `out[k, i] = parts[k][i]` | `for k: for i: out[k, i] = parts[k][i]` | `np.stack(parts)` | `torch.stack(parts)` | | `rearrange(parts, "k i -> k i")` | |
| stack along a new axis in slot 1 | `out[i, k] = parts[k][i]` | `for k: for i: out[i, k] = parts[k][i]` | `np.stack(parts, axis=1)` | `torch.stack(parts, dim=1)` | | `rearrange(parts, "k i -> i k")` | $[\mathbf{u}\;\mathbf{v}]$ |
| join along an axis that exists | `out[i, j] = a[i, j] if i < A else b[i - A, j]` | `for i: for j: out[i, j] = a[i, j] if i < A else b[i - A, j]` | `np.concatenate([a, b])` | `torch.cat([a, b])` | | | |
| take an axis apart | `parts[k][i] = x[i, k]` | `for k: for i: parts[k][i] = x[i, k]` | `tuple(np.moveaxis(x, 1, 0))` | `x.unbind(1)` | | | |
| cut an axis into pieces of s | `parts[p][i, j] = x[p * s + i, j]` | `for p: for i: for j: parts[p][i, j] = x[p * s + i, j]` | `np.split(x, range(s, len(x), s))` | `x.split(s)` | | | |

### Notebook 10: einsum patterns

The patterns already in the einsum column above (transpose, the sums of notebook 04, a vector against every row or column) come back here, read as patterns. These rows are new:

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| entry by entry, two tensors | `out[i] = x[i] * y[i]` | `for i: out[i] = x[i] * y[i]` | `x * y` | `x * y` | `"i, i -> i"` | | $\mathbf{x}\odot\mathbf{y}$ |
| every product, one total | `out = sum over i, j of x[i] * y[j]` | `for i: for j: out += x[i] * y[j]` | `x.sum() * y.sum()` | `x.sum() * y.sum()` | `"i, j ->"` | | |
| a shared letter, kept | `out[i, j, k] = a[i, j] * b[j, k]` | `for i: for j: for k: out[i, j, k] = a[i, j] * b[j, k]` | `a[:, :, None] * b` | `a[:, :, None] * b` | `"i j, j k -> i j k"` | | |

### Notebook 11: the products

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| dot product | `out = sum over i of u[i] * v[i]` | `for i: out += u[i] * v[i]` | `u @ v` | `u @ v`, `torch.dot(u, v)` | `"i, i ->"` | | $\mathbf{u}\cdot\mathbf{v}$ |
| outer product | `out[i, j] = u[i] * v[j]` | `for i: for j: out[i, j] = u[i] * v[j]` | `np.outer(u, v)` | `torch.outer(u, v)`, `u[:, None] * v` | `"i, j -> i j"` | | $\mathbf{u}\mathbf{v}^\top$ |
| matrix times vector | `out[i] = sum over j of A[i, j] * x[j]` | `for i: for j: out[i] += A[i, j] * x[j]` | `A @ x` | `A @ x` | `"i j, j -> i"` | | $A\mathbf{x}$ |
| vector times matrix | `out[j] = sum over i of v[i] * A[i, j]` | `for i: for j: out[j] += v[i] * A[i, j]` | `v @ A` | `v @ A` | `"i, i j -> j"` | | $\mathbf{v}^\top A$ |
| matrix product | `out[i, k] = sum over j of A[i, j] * B[j, k]` | `for i: for j: for k: out[i, k] += A[i, j] * B[j, k]` | `A @ B` | `A @ B` | `"i j, j k -> i k"` | | $AB$ |
| every row of A against every row of B | `out[i, k] = sum over j of A[i, j] * B[k, j]` | `for i: for j: for k: out[i, k] += A[i, j] * B[k, j]` | `A @ B.T` | `A @ B.T` | `"i j, k j -> i k"` | | $AB^\top$ |
| trace | `out = sum over i of A[i, i]` | `for i: out += A[i, i]` | `np.trace(A)` | `torch.trace(A)` | `"i i ->"` | | $\mathrm{tr}\,A$ |
| diagonal | `out[i] = A[i, i]` | `for i: out[i] = A[i, i]` | `np.diagonal(A)` | `torch.diagonal(A)` | `"i i -> i"` | | |

### Notebook 12: rearrange axes

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| reorder axes | `out[c, h, w] = x[h, w, c]` | `for h: for w: for c: out[c, h, w] = x[h, w, c]` | `x.transpose(2, 0, 1)` | `x.permute(2, 0, 1)` | `"h w c -> c h w"` | `rearrange(x, "h w c -> c h w")` | |
| merge two axes | `out[b, h * W + w] = x[b, h, w]` | `for b: for h: for w: out[b, h * W + w] = x[b, h, w]` | `x.reshape(B, H * W)` | `x.reshape(B, -1)`, `x.flatten(1)` | | `rearrange(x, "b h w -> b (h w)")` | |
| split an axis | `out[d, h] = x[d * H + h]` | `for d: for h: out[d, h] = x[d * H + h]` | `x.reshape(-1, H)` | `x.reshape(-1, H)` | | `rearrange(x, "(d h) -> d h", h=H)` | |
| reorder, then merge | `out[h, b * W + w] = x[b, h, w]` | `for b: for h: for w: out[h, b * W + w] = x[b, h, w]` | `x.transpose(1, 0, 2).reshape(H, B * W)` | `x.permute(1, 0, 2).reshape(H, B * W)` | | `rearrange(x, "b h w -> h (b w)")` | |

### Notebook 13: repeat and reduce

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| tile (the whole thing, R times) | `out[r * W + w] = x[w]` | `for r: for w: out[r * W + w] = x[w]` | `np.tile(x, R)` | `x.repeat(R)` | | `repeat(x, "w -> (r w)", r=R)` | |
| stretch (each entry, R times) | `out[w * R + r] = x[w]` | `for w: for r: out[w * R + r] = x[w]` | `np.repeat(x, R)` | `x.repeat_interleave(R)` | | `repeat(x, "w -> (w r)", r=R)` | |
| copies along a new axis | `out[p, n, d] = x[p, d]` | `for p: for n: for d: out[p, n, d] = x[p, d]` | `np.repeat(x[:, None], N, axis=1)` | `x[:, None].expand(-1, N, -1)` | | `repeat(x, "p d -> p n d", n=N)` | |
| reduce in blocks (pooling) | `out[h, w] = max over a, b of x[2 * h + a, 2 * w + b]` | `for h: for w: for a: for b: out[h, w] = max(out[h, w], x[2 * h + a, 2 * w + b])` | `x.reshape(H // 2, 2, W // 2, 2).max(axis=(1, 3))` | `x.reshape(H // 2, 2, W // 2, 2).amax((1, 3))` | | `reduce(x, "(h 2) (w 2) -> h w", "max")` | |

### Notebook 14: batches

| Concept | Index sentence | Loop | NumPy | PyTorch | einsum | einops | Notation |
|---|---|---|---|---|---|---|---|
| a dot product for every n | `out[n] = sum over i of u[n, i] * v[n, i]` | `for n: for i: out[n] += u[n, i] * v[n, i]` | `(u * v).sum(-1)` | `(u * v).sum(-1)` | `"n i, n i -> n"` | | $\mathbf{u}_n\cdot\mathbf{v}_n$ |
| an outer product for every n | `out[n, i, j] = u[n, i] * v[n, j]` | `for n: for i: for j: out[n, i, j] = u[n, i] * v[n, j]` | `u[:, :, None] * v[:, None, :]` | `u[:, :, None] * v[:, None, :]` | `"n i, n j -> n i j"` | | $\mathbf{u}_n\mathbf{v}_n^\top$ |
| a matrix product for every n | `out[n, i, k] = sum over j of A[n, i, j] * B[n, j, k]` | `for n: for i: for j: for k: out[n, i, k] += A[n, i, j] * B[n, j, k]` | `A @ B` | `A @ B` | `"n i j, n j k -> n i k"` | | $A_nB_n$ |
| one matrix applied to every row | `out[n, i] = sum over j of A[i, j] * x[n, j]` | `for n: for i: for j: out[n, i] += A[i, j] * x[n, j]` | `x @ A.T` | `x @ A.T` | `"i j, n j -> n i"` | | $XA^\top$ |
| the transpose of each | `out[n, i, j] = A[n, j, i]` | `for n: for i: for j: out[n, i, j] = A[n, j, i]` | `A.swapaxes(-1, -2)` | `A.mT` | `"n i j -> n j i"` | `rearrange(A, "n i j -> n j i")` | $A_n^\top$ |
| every row of p with every row of q | `out[i, j, d] = p[i, d] - q[j, d]` | `for i: for j: for d: out[i, j, d] = p[i, d] - q[j, d]` | `p[:, None] - q` | `p[:, None] - q` | | | |

## The notebooks

Fourteen notebooks, `tensors/NN-name.ipynb`. A notebook is a group of the table's rows that share one sentence pattern, and a group is about as much as fits in one or two 45-minute sittings: 10 to 14 small exercises each, 178 in all. Gather is split in two (the idea, then its uses) because its cards were the ones missed most and the uses each lean on something else (`argmax`, `argsort`, `topk`). Einsum is split in two (reading and writing patterns, then the named products) because one notebook would have carried 29 cards. Each notebook needs only earlier ones.

Rungs, after each exercise name: **E** an expression, **C** a combination of two or three, **F** a function, **K** a class, **A** an assembly that puts the notebook's pieces together. Only notebook 01 has a class (a tensor as storage, shape and strides); in the others the ladder runs loop function, expression, combination, assembly, because the things being learned are expressions.

A loop exercise comes first wherever a form is new: he writes the sentence as a loop, then the form, and the check compares the two.

### `01-index-sentences` (built)

What a shape is, what one cell of a result is, a loop as the sentence read out, and flat storage with strides as the reason reshape and transpose move no numbers.

Rows: one cell; entry by entry; one row, one column; transpose; reshape; flatten.

1. `shape-from-brackets` E: a (2, 3) tensor typed as nested brackets.
2. `one-cell` E: words to an index, "the last entry of the first row".
3. `read-sentence` E: one cell of `out[i, j] = m[i, j] + m[0, j]`, written with `m`.
4. `loop-one-letter` F: `out[i] = v[i] + i` as a loop.
5. `loop-two-letters` F: `out[i, j] = 10 * x[i] + y[j]` as two loops.
6. `column` E: `out[i] = m[i, 1]` as one expression.
7. `transpose-loop` F: `out[i, j] = m[j, i]` as two loops, for any 2-D tensor.
8. `offset` F: where cell (i, j) sits in flat storage.
9. `at` C: read a cell from flat storage through strides.
10. `reshape-rows` E: twelve numbers as 4 rows of 3.
11. `strided` K: a class holding storage, shape and strides, with `at`.
12. `transposed` A: the transpose of a `Strided`, with the storage untouched.
13. `shared-cell` E: which cell of `m` a write through `m.T` lands in.
14. `column-order` E: the values read down the columns, where a view is not enough.

### `02-making-tensors`

The constructors every later notebook uses, each as the sentence it fills in.

Rows: count in steps; evenly spaced; one value everywhere; identity; diagonal; upper triangle.

1. `arange-step` E: `out[i] = 10 * i`, stopping before 100.
2. `linspace-ends` E: five values from 0 to 1 with both ends kept.
3. `spaced` F: `n` values from `-lim` to `lim`; why `arange` with a float step is the wrong tool.
4. `full` E: a (4, 3) of sevens; `zeros` and `ones` as the same thing.
5. `like` E: zeros with another tensor's shape, dtype and device.
6. `eye` E: `out[i, j] = 1 if i == j else 0`.
7. `diag` E: a vector on the diagonal.
8. `triu` E: ones on and above the diagonal.
9. `cast` E: float to int64 and back; what `.long()` does to 1.9 and to -0.5.
10. `from-numpy` C: a float64 array to a float32 tensor.
11. `to-numpy` C: a tensor to an array, wherever it lives.
12. `plain-numbers` E: `.item()` for one number, `.tolist()` for several.

### `03-slices`

An index held still removes an axis and a range keeps it, in any number of axes; and reading which axis the words of a problem name.

Rows: hold an index still; hold the last index still; keep a range; every s-th; keep the axis; reverse.

1. `three-axes-cell` E: one cell of a (2, 3, 4), drawn as two slices.
2. `fix-first` E: the last image of a batch.
3. `fix-middle` E: `out[i, k] = x[i, 0, k]`.
4. `fix-last` E: `out[i, j] = x[i, j, 1]`.
5. `fix-two` E: two indexes held still, one letter left.
6. `ellipsis` E: the last index of the last axis, whatever comes before.
7. `whose-axis` E: "the top row of every image", "the left column of every image": from words to the axis.
8. `range` E: a range in one axis, everything in the others.
9. `from-the-end` E: negative positions; all but the last.
10. `step` E: every other position.
11. `keep-the-axis` E: index 0 of an axis, kept at length 1.
12. `crop` F: trim a border of `k` from every image.
13. `flip` E: mirror every image; torch has no negative step.
14. `shifted-pair` A: inputs and next-token targets from one batch of sequences.

### `04-sum-out-an-axis`

A letter that is on the right and not on the left is summed away, and `dim` names that letter's slot.

Rows: sum everything; sum out an axis; largest along an axis; where the largest is; keep the axis; running sum; sum out an axis in log space.

1. `sum-all-loop` F: every entry, two loops, one total.
2. `row-sums-loop` F: `out[i] = sum over j of m[i, j]` as loops.
3. `sum-dim` E: the same with `sum(dim=1)`: `dim` is the axis that goes.
4. `column-sums` E: the other letter.
5. `whose-axis` E: "each student's best score" on a (students, tests) table: which axis goes.
6. `max-values` E: `max(dim=1)` returns two things; take the values.
7. `argmax-along` E: which test was each student's best.
8. `keepdim` E: each row's max as a (3, 1).
9. `mean-needs-float` E: the mean of an int tensor; the fraction of a bool tensor that is True.
10. `two-axes` E: sum out two axes at once.
11. `argmin-flat` E: the position of the smallest value of a vector.
12. `running-sum` F: `out[i] = sum over k <= i of x[k]`, then `cumsum`.
13. `best-row` A: the row with the largest total.
14. `log-sum-exp` C: sum an axis out in log space: subtract the max, sum the exps, add the max back. The likely wrong move is `exp` overflowing to `inf`.

### `05-lists-and-masks`

An index can be a list of positions; two lists pair up, a list beside a slice crosses.

Rows: look up a list of positions; pick one item per row; the same columns from every row; keep where a test holds; choose entry by entry.

1. `lookup-loop` F: `out[k] = x[idx[k]]` as a loop.
2. `lookup` E: the same as `x[idx]`.
3. `one-hot-rows` E: rows looked up from the identity.
4. `pairs-loop` F: `out[k] = m[rows[k], cols[k]]` as a loop.
5. `pairs` E: the same as `m[rows, cols]`.
6. `one-per-row` E: `out[n] = logp[n, y[n]]`, with `arange` supplying the row.
7. `crossed` E: `out[i, k] = m[i, cols[k]]`; why `logp[:, y]` is (4, 4).
8. `one-coordinate` E: a coordinate held in a tensor, as an index.
9. `mask` E: a test on every entry, and the entries that pass.
10. `mask-count` E: how many pass.
11. `mask-rows` E: the rows that pass a test on their first entry.
12. `where` E: keep an entry or replace it.
13. `picked-log-probs` A: the mean negative log-probability of the correct class.

### `06-broadcasting`

A length-1 axis stretches to match, which is how a vector meets a matrix and how two vectors make a table.

Rows: a table from two vectors; a vector against every row; against every column; add an axis; drop an axis; the same row R times.

1. `as-column` E: a (5,) as a (5, 1).
2. `as-row` E: a (5,) as a (1, 5).
3. `squeeze-one` E: drop one length-1 axis, and only that one.
4. `unsqueeze-middle` E: a length-1 axis in the middle.
5. `table-loop` F: `out[i, j] = x[i] + y[j]` as loops.
6. `table` E: the same as a column plus a row.
7. `table-swapped` E: `out[j, i] = x[i] + y[j]`.
8. `broadcast-shape` F: the shape two shapes broadcast to, lined up from the right.
9. `matrix-times-row` E: `out[i, j] = m[i, j] * v[j]`.
10. `matrix-times-column` E: `out[i, j] = m[i, j] * v[i]`.
11. `center-rows` C: subtract each row's mean from that row.
12. `normalize-rows` C: divide each row by its sum.
13. `expand` E: `out[i, j] = x[j]` with no copy: a stride of 0.
14. `index-grid` A: a table of `|i - j|` from two `arange`s.

### `07-gather`

*Whose coordinate is it?* In `gather`, one coordinate of the source comes from where you are in the result and the other is the number stored there. (This is the "Atom notebook 0" sketched in the private queue on Nov 19.)

Rows: pick within each row; pick within each column.

1. `pick-per-row-loop` F: `out[i] = m[i, idx[i]]` as a loop.
2. `pick-per-column-loop` F: `out[j] = m[idx[j], j]` as a loop.
3. `diagonal-loop` F: `out[i] = m[i, i]` as a loop.
4. `whose-coordinate` E: for each of the three, which coordinate is the position and which is the stored number.
5. `gather-1d` E: `out[k] = x[idx[k]]` with `gather`.
6. `gather-dim-1` E: `out[i, j] = m[i, idx[i, j]]`.
7. `gather-dim-0` E: `out[i, j] = m[idx[i, j], j]`.
8. `gather-shape` E: the result has the index's shape.
9. `gather-loop` F: `gather` for a 2-D tensor and either `dim`, as loops, checked against torch's.
10. `one-per-row` C: one pick per row from a (4,) index: a column in, a column out.
11. `one-per-column` C: one pick per column.
12. `diagonal-gather` A: the diagonal, with `gather`.

### `08-argmax-topk-scatter`

Where the index tensor comes from: `argmax`, `argsort`, `topk`, lengths, arithmetic.

Rows: pick within each row (index computed); write to stored positions.

1. `row-max-from-argmax` C: each row's max from `argmax(keepdim=True)`.
2. `sort-by-keys` C: reorder one tensor's rows by another's order.
3. `top-k-ids` C: the ids of each row's two highest scores.
4. `undo-a-sort` C: rebuild a tensor from its sorted values and the sort's indices.
5. `last-real-entry` C: each padded row's last real element.
6. `rotate-rows` C: an index table built with arithmetic.
7. `last-axis-pick` C: the logit each position gave its own token, on a (batch, seq, vocab).
8. `whole-vector-pick` C: a whole vector per batch entry: the index must be expanded.
9. `cross-entropy-with-gather` A: notebook 05's assembly again, with `gather`.
10. `scatter-one-hot` C: `gather` run backward: write 1s at stored positions.

### `09-stack-and-split`

`stack` adds an axis and `dim` says which slot the "which of the list" index lands in; `cat` lengthens an axis; `unbind`, `split` and `chunk` go the other way.

Rows: stack along a new axis; join along an axis that exists; take an axis apart; cut an axis into pieces.

1. `stack-loop` F: `out[k, i] = parts[k][i]` as loops.
2. `stack-rows` E: three vectors as rows.
3. `stack-columns` E: three vectors as columns: `k` lands in slot 1.
4. `stack-slot` E: 2-D parts, `k` in the last slot; a batch of matrices from their columns, then from their rows.
5. `points` C: the rows `(x, x²)` from one vector.
6. `cat-rows` E: one tensor's rows under another's.
7. `cat-columns` E: side by side.
8. `stack-or-cat` E: which of the two gives which shape.
9. `unbind-rows` E: the rows as a tuple; unpacking is `unbind(0)`.
10. `unbind-along` E: the columns, or the last axis.
11. `unbind-undoes-stack` E: rebuild a tensor from its `unbind`.
12. `split-by-size` E: pieces of two rows; the short last piece.
13. `chunk-by-count` E: two halves.
14. `split-keeps-the-axis` E: `split(1)` against `unbind`.

### `10-einsum-patterns`

An einsum pattern is an index sentence with the multiplication and the sum left unsaid: reading a pattern as its sentence, and writing a sentence as its pattern.

Rows: entry by entry, two tensors; every product, one total; a shared letter, kept; and, again as patterns, transpose, sum out an axis, sum everything, a vector against every row.

1. `letters-name-axes` E: `out[j, i] = m[i, j]` as a pattern: one letter per axis, the arrow, then the result's letters.
2. `missing-letter-loop` F: `"i j -> i"` as loops: one `for` per letter, and `+=` because `j` is not after the arrow.
3. `missing-letter` E: a letter left out of the output is summed.
4. `two-tensors-loop` F: `"i, j -> i j"` as loops: two tensors are multiplied.
5. `pattern-to-cell` E: one cell of `"i, j -> i j"`, written without einsum.
6. `no-shared-letter` E: `"i, j ->"` as two sums multiplied.
7. `shared-letter` E: `"i, i -> i"`: a letter both tensors use walks them together.
8. `keep-the-letter` E: `"i j, j -> i j"` is broadcasting, with no sum.
9. `sentence-to-pattern` E: `out[i, j, k] = a[i, j] * b[j, k]` written as a pattern.
10. `pattern-shape` F: the shape a pattern gives, from the shapes that go in, without running it.
11. `torch-einsum-string` E: the same pattern as `torch.einsum` spells it.
12. `exp-adds` E: `t.exp(a) * t.exp(b)` written as one `exp`: multiplying powers of e adds the exponents (10² · 10³ = 10⁵). Likely wrong move: `t.exp(a * b)`.
13. `log-of-exp-product` C: `t.log(t.exp(a) * t.exp(b))` with no `exp` or `log`: 12, then `log` takes the `exp` back off.
14. `sum-through-exp` C: `t.log(einsum(t.exp(x), t.exp(y), "i, j -> i j"))` without einsum, `exp` or `log`: 5 (one cell of the pattern), then 13 cell by cell, then the all-pairs sum of `06#table`. Why it's roundabout comes last: einsum can only multiply and sum, so a table of sums has to go through `exp` and `log`. The ladder under an early card that chained all of this in one step (Dec 16; `docs/predictions.md`, "Repeated misses").

### `11-einsum-products`

The named products are patterns: dot, outer, matrix times vector, the matrix product, trace and diagonal, and each of them once for every n. Stands on `linear-algebra/01-names-as-one-query`, which builds the same names as a database query.

Rows: dot; outer; matrix times vector; vector times matrix; matrix product; rows against rows; trace; diagonal.

1. `dot-loop` F: `out = sum over i of u[i] * v[i]` as a loop.
2. `dot` E: the pattern, and `@` on two vectors.
3. `outer` E: the pattern, and with three letters.
4. `matrix-times-vector` E: the pattern, and `@`.
5. `vector-times-matrix` E: the vector on the left.
6. `matrix-product-cell` E: one cell, from a row of `a` and a column of `b`.
7. `matrix-product-loop` F: three loops, one per letter, with `j` summed.
8. `matrix-product` E: the pattern, `@`, and the shape rule.
9. `rows-against-rows` E: `a @ b.T`: which letters are shared when both tensors store vectors as rows.
10. `trace-and-diagonal` E: a letter used twice in one tensor.
11. `one-for-every-n` E: the batched forms, as patterns only: a leading letter both tensors share and the output keeps, `"n i, n i -> n"` and `"n i j, n j k -> n i k"`. Notebook 14 builds them as loops and with `@`.
12. `linear-layer` A: `X @ W.T + b`, with `W` laid out as `nn.Linear` stores it.

### `12-rearrange-axes`

Reordering axes, merging two into one and splitting one into two, with `permute`, `reshape` and `rearrange`; the order inside a merged group is notebook 01's storage order.

Rows: reorder axes; merge two axes; split an axis; reorder, then merge.

1. `reorder-loop` F: `out[c, h, w] = img[h, w, c]` as loops.
2. `permute` E: the same with `permute`: slot k of the result takes the axis `permute` names there.
3. `permute-with-batch` E: channels moved to just after the batch.
4. `rearrange-reorder` E: the same as an einops pattern.
5. `merge-axes` E: flatten each example.
6. `merge-order` E: `(b w)` against `(w b)`: side by side, or interleaved.
7. `merge-everything` E: one axis.
8. `merge-after-reorder` E: images stacked vertically; channels side by side.
9. `split-an-axis` E: 24 readings as 4 days of 6.
10. `split-then-reorder` E: heads split off the last axis and moved forward.
11. `merge-back` E: the heads merged again.
12. `image-grid` C: six images as 2 rows of 3.
13. `list-as-an-axis` E: a list of arrays is an axis: `np.stack` and `np.concatenate` as patterns.
14. `patches` A: an image cut into 2 by 2 patches, in row order.

### `13-repeat-and-reduce`

einops `repeat` and `reduce`: a new letter on the right is copied, a letter missing on the right is reduced, and a group does either in blocks.

Rows: tile; stretch; copies along a new axis; reduce in blocks; sum out an axis (again, as a pattern).

1. `unit-axis` E: `"n -> n 1"` and back.
2. `repeat-new-axis` E: five copies along a new axis.
3. `tile` E: the whole image twice.
4. `stretch` E: each pixel twice.
5. `tile-or-stretch` E: on a vector: `(4 w)` against `(w 7)`.
6. `reduce-an-axis` E: the mean image of a batch; the mean of each channel.
7. `reduce-keep` E: the reduced axes kept at length 1, ready to broadcast.
8. `reduce-with-a-function` E: a reduction einops has no name for.
9. `pool` E: 2 by 2 max pooling.
10. `group-means` E: weekly means of daily readings.
11. `center-groups` A: subtract each week's mean from its days.
12. `center-channels` A: subtract each channel's mean from that channel.

### `14-batches`

A leading letter that every tensor shares and the result keeps: the same operation, once for every n. Notebook 11 ends with two of these as patterns; here each is built as a loop first, and with `*`, `sum` and `@`.

Rows: a dot product for every n; an outer product for every n; a matrix product for every n; one matrix applied to every row; the transpose of each; every row with every row.

1. `per-row-dot-loop` F: `out[n] = sum over i of u[n, i] * v[n, i]` as loops.
2. `per-row-dot` E: the same with `*` and `sum(-1)`, and as a pattern.
3. `per-row-scale` E: `out[n, i] = o[n, i] + s[n] * d[n, i]`.
4. `per-row-outer` E: an outer product for every n.
5. `per-row-matrix-times-vector` E: `A[n]` times `x[n]`.
6. `one-matrix-every-row` E: one `A`, every row of `x`.
7. `transpose-each` E: `.mT`.
8. `batched-matrix-product` E: the pattern, and `@`.
9. `unit-rows` C: each row divided by its own length.
10. `every-pair-difference` E: `out[i, j, d] = p[i, d] - q[j, d]`.
11. `pairwise-distances` C: squared distance from every p to every q.
12. `attention-scores` A: every query against every key, per batch and per head.

## Sources to acknowledge

The notebooks cover the same ground in their own words with their own exercises; no text or exercise is copied. Each notebook names its sources in a line near the top.

| Notebooks | Source |
|---|---|
| 01, 04 to 08, 10 to 14 | ARENA 0.0, Prerequisites: [learn.arena.education](https://learn.arena.education/), [ARENA_materials](https://github.com/ARENA-education/ARENA_materials) |
| 01 to 04, 06, 09 | Daniel Bourke, *PyTorch Fundamentals*: [00_pytorch_fundamentals.ipynb](https://github.com/mrdbourke/pytorch-deep-learning/blob/main/00_pytorch_fundamentals.ipynb) |
| 12, 13 | The einops tutorial, part 1: [einops/docs](https://github.com/arogozhnikov/einops/tree/main/docs) |
| 02, 09, 14 | ARENA 0.1, Ray Tracing (the constructors, `unbind` and the batched products its exercises lean on): same links as 0.0 |
| 07, 08 | The PyTorch documentation for [`torch.gather`](https://pytorch.org/docs/stable/generated/torch.gather.html) |

## Coverage: every unlinked code card

Read from Anki on Dec 5, 2026: `note:exec-python-v1 -tag:nb::*` gives **230** notes (of 261 code cards; the other 31 carry `nb::cnns/…`). Each is mapped to the exercise that introduces what it asks.

| Home | Cards | ARENA 0.0 | ARENA 0.1 | Bourke 00 | einops basics | MathAcademy | ARENA 0.2 |
|---|---|---|---|---|---|---|---|
| `01-index-sentences` | 4 |  |  | 4 |  |  |  |
| `02-making-tensors` | 15 |  | 9 | 5 |  |  | 1 |
| `03-slices` | 23 |  |  | 23 |  |  |  |
| `04-sum-out-an-axis` | 10 | 5 |  | 5 |  |  |  |
| `05-lists-and-masks` | 11 | 5 | 2 | 4 |  |  |  |
| `06-broadcasting` | 22 | 13 | 6 | 3 |  |  |  |
| `07-gather` | 7 | 7 |  |  |  |  |  |
| `08-argmax-topk-scatter` | 10 | 10 |  |  |  |  |  |
| `09-stack-and-split` | 23 |  | 17 | 5 |  | 1 |  |
| `10-einsum-patterns` | 9 | 9 |  |  |  |  |  |
| `11-einsum-products` | 20 | 13 |  | 7 |  |  |  |
| `12-rearrange-axes` | 17 | 9 |  | 3 | 5 |  |  |
| `13-repeat-and-reduce` | 17 | 12 | 2 |  | 3 |  |  |
| `14-batches` | 12 | 6 | 6 |  |  |  |  |
| linear-algebra | 15 |  | 2 |  |  | 13 |  |
| cnns | 14 | 8 |  |  |  |  | 6 |
| retired | 1 | 1 |  |  |  |  |  |
| **Total** | **230** | 98 | 44 | 59 | 8 | 14 | 7 |

- **200** have a home in this family.
- **15** are plain linear algebra in torch (solve, determinant, inverse, norm, projection, cross product) and belong to the `linear-algebra` subject. They wait for a second `linear-algebra` notebook (geometry: dot, length, unit vector, cosine, projection, solve, determinant, inverse), to be built after this family's first notebooks.
- **14** belong to `cnns`: 8 from the `torch.nn` walkthrough that carry the 0.0 tag (accuracy, cross-entropy, parameter counts, convolution shapes), which existing `cnns` exercises already introduce and which only need their `nb::cnns/NN` tag; and 6 of the 7 that [`decks.md`](decks.md) already lists as waiting for a rung there.
- **1** is retired: `len(dl)` for a `DataLoader`, retired Dec 5, 2026 (no notebook uses a DataLoader).

No card is left without a home. The stable log-sum-exp card, which had none, has a rung of its own at the end of notebook 04 (`tensors/04#log-sum-exp`).

The card files under `cards/` that these came from: `arena-0.0-tensors`, `einsum-meaning`, `torch-gather`, `einops-basics` (ARENA 0.0 and einops tags), `torch-construction`, `torch-unbind`, `batched-linear-algebra` (ARENA 0.1 tag), `bourke-00-pytorch-fundamentals` (Bourke tag), `linear-algebra-in-torch` (MathAcademy tag).

### Cards notebook 01 now covers

When `tensors/01` is finished, these four notes get the tag `nb::tensors/01` (nothing has been changed in Anki):

| Note id | Front | Exercise |
|---|---|---|
| 1794513469893 | x: (8,). The same values as 2 rows of 4. | `reshape-rows` |
| 1794513469917 | x: (12,). As 3 columns, with the number of rows worked out for you. Shape (4, 3). | `reshape-rows` (the `-1` note) |
| 1794513469894 | x: (7,); z = x.view(1, 7); then z[:, 0] = 5. Did x[0] change too? | `shared-cell` |
| 1794513469918 | x: (3, 4). Its values read column by column, as a 1-D tensor of 12. | `column-order` |

New cards drafted from notebook 01 are in `tensors/cards01.json`: 12 cards with 2 variants each, every setup, answer and alternative run through the drill's own comparison (`exec_cards.same`). They were added on Dec 10, 2026 with `uv run tools/add_code_cards.py tensors/cards01.json`, and the test suite runs the same validation on the file.

### The full list

"Home" is `tensors/NN#exercise`. The last column says what else a card leans on.

### ARENA 0.0 (`src::arena::0.0`): 98 cards

| Note id | Front | Home | |
|---|---|---|---|
| 1793882457660 | arr: b c h w. Stack all the images vertically. | `tensors/12#merge-after-reorder` |  |
| 1793882457661 | arr: b c h w, 6 images. Lay them out as a grid of 2 rows × 3 columns. | `tensors/12#image-grid` |  |
| 1793882457662 | img: c h w. Transpose the image (swap height and width). | `tensors/12#rearrange-reorder` |  |
| 1793882457663 | img: c h w. Show the three colour channels side by side as one greyscale image. | `tensors/12#merge-after-reorder` |  |
| 1793882457667 | img: c h w. Max-pool 2×2. | `tensors/13#pool` |  |
| 1793883958910 | img: c h w. Tile the image twice horizontally. | `tensors/13#tile` |  |
| 1793883958911 | img: c h w. Stretch each pixel to twice its width. | `tensors/13#stretch` |  |
| 1793883958912 | labels: (n,). Add a trailing axis of size 1. | `tensors/13#unit-axis` |  |
| 1793883958913 | x: (n, 1). Remove the trailing axis. | `tensors/13#unit-axis` |  |
| 1793883958917 | mat: (n, n). Its trace, with einops.einsum. | `tensors/11#trace-and-diagonal` |  |
| 1793883958918 | vec1, vec2: (n,). Their inner product, with einops.einsum. | `tensors/11#dot` |  |
| 1793883958919 | vec1: (m,), vec2: (n,). Their outer product, with einops.einsum. | `tensors/11#outer` |  |
| 1793883958920 | mat: (m, n), vec: (n,). Matrix-vector product, with einops.einsum. | `tensors/11#matrix-times-vector` |  |
| 1793883958921 | mat1: (m, n), mat2: (n, k). Matrix product, with einops.einsum. | `tensors/11#matrix-product` |  |
| 1794061682988 | x: (4, 10) logits. Log-softmax over the classes, by hand (no F). | cnns | log-softmax: cnns/01 has `softmax` and `cross-entropy`, no log-softmax rung yet; its stability argument (subtract the max) is introduced in `tensors/04#log-sum-exp` |
| 1794061682990 | logp: (4, 10) log-probs, y: (4,) labels. Negative log-likelihood, by hand. | `tensors/05#picked-log-probs` |  |
| 1794061682991 | out: (4, 10) scores, y: (4,) labels. Accuracy. | cnns | cnns/01#accuracy |
| 1794061682992 | x: (4, 10) logits, y: (4,) labels. Cross-entropy, built from F.log_softmax and F.nll_loss. | cnns | cnns/01#cross-entropy |
| 1794061682993 | lin = nn.Linear(784, 10). The shape of lin.weight. | cnns | cnns/01#linear-module |
| 1794061682994 | lin = nn.Linear(784, 10). Its total parameter count. | cnns | cnns/01#count-parameters |
| 1794061682995 | xb: (64, 784) flattened MNIST. Reshape it to what Conv2d expects. | cnns | cnns/02#conv-batch (the reshape itself is 01#reshape-rows) |
| 1794061682996 | x: (64, 1, 28, 28). The output shape after nn.Conv2d(1, 16, kernel_size=3, stride=2, padding=1). | cnns | cnns/02#out-size |
| 1794061682997 | x: (64, 10, 4, 4). Global average pool down to (64, 10). | `tensors/04#two-axes` |  |
| 1794061682998 | n = 50000 examples, bs = 64. Batches per epoch, by hand. | cnns | cnns/01#batches |
| 1794061682999 | dl = DataLoader(ds, batch_size=32) over 100 examples. How many batches? | retired Dec 5, 2026 (no notebook uses a DataLoader) | cnns/01#batches counts batches by hand |
| 1794364109189 | m: (4, 3). Divide each row by its L2 norm. | `tensors/14#unit-rows` |  |
| 1794364109191 | m: (4, 3). Divide each column by its L2 norm. | `tensors/14#unit-rows` |  |
| 1794364109192 | m: (4, 3). Subtract each row's mean from that row. | `tensors/06#center-rows` |  |
| 1794364109193 | a: (4, 3). The (4, 4) matrix of dot products between every pair of rows. | `tensors/11#rows-against-rows` |  |
| 1794364109194 | a: (4, 3). The (3, 3) matrix of dot products between every pair of columns. | `tensors/11#rows-against-rows` |  |
| 1794364109195 | x: (5, 3), y: (4, 3). The (5, 4) matrix of dot products of each row of x with each row of y. | `tensors/11#rows-against-rows` |  |
| 1794364109196 | x: (5,), y: (3,). The (5, 3) table out[i, j] = x[i] + y[j], no loops. | `tensors/06#table` |  |
| 1794364109197 | temps: (21,), three weeks of days. Subtract each week's mean from each day in it. | `tensors/13#center-groups` |  |
| 1794364109198 | probs: (4,) sums to 1; u: (6,) uniform in [0, 1). For each u, the index of the event it picks, no loops. | `tensors/06#table` | also needs 04#running-sum (`cumsum`) |
| 1794364109199 | s: (3, 5). The index of the largest value in each column. | `tensors/04#argmax-along` |  |
| 1794364109200 | v: (6,) bools. The fraction that are True. | `tensors/04#mean-needs-float` |  |
| 1794364109201 | letters: (5,), idx: (7,) ints in [0, 5). The (7,) tensor whose k-th entry is letters[idx[k]]. | `tensors/05#lookup` |  |
| 1794364109202 | m: (3, 4), rows: (5,), cols: (5,). The (5,) values m[rows[k], cols[k]]. | `tensors/05#pairs` |  |
| 1794364109203 | m: (3, 4, 5), c: (3,) an int tensor holding one coordinate. The single value at that coordinate. | `tensors/05#one-coordinate` |  |
| 1794364109204 | m: (3, 4), idx: (2, 4) ints in [0, 3). out[i][j] = m[idx[i][j]][j]. | `tensors/07#gather-dim-0` |  |
| 1794364109205 | m: (3, 4), values near 1000. Each row's max, shape (3, 1). | `tensors/04#keepdim` |  |
| 1794364109206 | x: (4,), values near 1000. log(sum(exp(x))) without getting inf, and without t.logsumexp. | `tensors/04#log-sum-exp` |  |
| 1794364109207 | m: (3, 4), positive. Divide each row by its sum, so each row sums to 1. | `tensors/06#normalize-rows` |  |
| 1794364109208 | a: (3, 3). Its diagonal as (3,), with einsum. | `tensors/11#trace-and-diagonal` |  |
| 1794364109209 | a: (3, 4). Each column's sum, with einsum. | `tensors/10#missing-letter` |  |
| 1794364109210 | a: (2, 3, 4), b: (2, 4, 5). Batched matmul, (2, 3, 5), with einsum. | `tensors/14#batched-matrix-product` |  |
| 1794364109211 | a: (5, 1), b: (3,). Write the shape of a + b as a tuple, without computing it. | `tensors/06#broadcast-shape` |  |
| 1794364109212 | a: (2, 1, 4), b: (3, 1). Write the shape of a * b as a tuple, without computing it. | `tensors/06#broadcast-shape` |  |
| 1794364109213 | x: (5,). Make it a column, (5, 1). | `tensors/06#as-column` |  |
| 1794364109214 | x: (5,). Make it a row, (1, 5). | `tensors/06#as-row` |  |
| 1794364109215 | a: (3, 4). The sum of every element, with einsum. | `tensors/10#missing-letter` |  |
| 1794364109216 | x, y: (5,). Their elementwise product, (5,), with einsum. | `tensors/10#shared-letter` |  |
| 1794364109217 | a: (2, 3), v: (4,). out[i, j, k] = a[i, j] * v[k], with einsum. | `tensors/11#outer` |  |
| 1794364109218 | v: (3,), a: (3, 4). vᵀa, shape (4,), with einsum. | `tensors/11#vector-times-matrix` |  |
| 1794364109219 | a: (3, 4). Each column's sum, with torch.einsum (not einops). | `tensors/10#torch-einsum-string` |  |
| 1794364861581 | m: (3, 4). Each row's standard deviation, (3,), with einops reduce. | `tensors/13#reduce-with-a-function` |  |
| 1794364861582 | m: (3, 4). Each column's max, kept as shape (1, 4), with einops. | `tensors/13#reduce-keep` |  |
| 1794364861583 | x: (24,), 4 days of 6 readings each, day by day. The index (0–5) of each day's highest reading. | `tensors/12#split-an-axis` |  |
| 1794364861584 | w: (3,), one value per week. Give each of 21 days its week's value: [a a a a a a a b b ...]. | `tensors/13#tile-or-stretch` |  |
| 1794364861585 | w: (3,). Tile it 4 times: [a b c a b c ...], (12,). | `tensors/13#tile-or-stretch` |  |
| 1794364861586 | m: (3, 4). Rescale each row to run from 0 to 1 (min → 0, max → 1). | `tensors/06#normalize-rows` | `amin`/`amax` with keepdim from 04#keepdim |
| 1794364861587 | ims: (b, c, h, w). The mean of each channel over the whole batch, shape (c,). | `tensors/13#reduce-an-axis` |  |
| 1794364861588 | ims: (b, c, h, w). Subtract each channel's mean (over batch, height, width) from that channel. | `tensors/13#center-channels` |  |
| 1794364861589 | x: (b, c, h, w). Flatten each example for a linear layer: (b, c·h·w). | `tensors/12#merge-axes` |  |
| 1794364861590 | img: (c, 4, 6). Cut it into 2×2 patches: (number of patches, c·2·2), patches in row order. | `tensors/12#patches` |  |
| 1794364861591 | x: (b, s, 12). Split the last axis into 3 heads of 4 and move heads before s: (b, 3, s, 4). | `tensors/12#split-then-reorder` |  |
| 1794364861592 | y: (b, h, s, d). Merge the heads back: (b, s, h·d). | `tensors/12#merge-back` |  |
| 1794364861593 | q, k: (b, h, s, d). Attention scores (b, h, s, s): every query dotted with every key, per head, with einsum. | `tensors/14#attention-scores` |  |
| 1794679503546 | x: (5,), idx: (3,) ints in [0, 5). x[idx], written with gather. | `tensors/07#gather-1d` |  |
| 1794679503548 | m: (3, 4), idx: (3, 2) ints in [0, 4). out[i][j] = m[i][idx[i][j]]. | `tensors/07#gather-dim-1` |  |
| 1794679503549 | m: (3, 5), idx: (3, 2). Write the shape of m.gather(1, idx) as a tuple, without computing it. | `tensors/07#gather-shape` |  |
| 1794679503550 | m: (4, 3), idx: (4,) ints in [0, 3). One pick per row: the (4,) values m[i][idx[i]], with gather. | `tensors/07#one-per-row` |  |
| 1794679503551 | m: (3, 4), idx: (4,) ints in [0, 3). One pick per column: the (4,) values m[idx[j]][j], with gather. | `tensors/07#one-per-column` |  |
| 1794679503552 | a: (4, 4). Its diagonal, (4,), with gather. | `tensors/07#diagonal-gather` |  |
| 1794679503553 | m: (3, 4), cols: (2,) ints in [0, 4). Those same two columns from every row, (3, 2). | `tensors/05#crossed` |  |
| 1794679503554 | m: (4, 3), i = m.argmax(dim=1, keepdim=True), shape (4, 1). Each row's max, (4, 1), from m and i. | `tensors/08#row-max-from-argmax` |  |
| 1794679503555 | keys, vals: (3, 5). Reorder each row of vals into the order that sorts its row of keys ascending. | `tensors/08#sort-by-keys` |  |
| 1794679503556 | scores, ids: (3, 6). The ids of each row's 2 highest scores, best first, (3, 2). | `tensors/08#top-k-ids` |  |
| 1794679503557 | v, i = x.sort(dim=1) for some x: (3, 5). Rebuild x from v and i alone. | `tensors/08#undo-a-sort` |  |
| 1794679503558 | logp: (4, 3) log-probabilities, y: (4,) the correct classes. The mean negative log-prob of the correct class (cross-entropy), a scalar. | `tensors/08#cross-entropy-with-gather` |  |
| 1794679503559 | x: (3, 5), rows padded with 0 on the right; lens: (3,) is each row's real length. Each row's last real element, (3,). | `tensors/08#last-real-entry` |  |
| 1794679503560 | m: (3, 5), shift: (3,). Rotate each row left by its own shift: out[i][j] = m[i][(j + shift[i]) % 5]. | `tensors/08#rotate-rows` |  |
| 1794679503561 | logits: (2, 5, 7) (batch, seq, vocab), tokens: (2, 5) ints in [0, 7). The logit each position gave its own token, (2, 5). | `tensors/08#last-axis-pick` |  |
| 1794679503562 | x: (2, 5, 4) (batch, seq, d), pos: (2,) ints in [0, 5). Each batch's whole vector at its own position, x[b, pos[b]], shape (2, 4), with gather. | `tensors/08#whole-vector-pick` |  |
| 1794679503563 | y: (4,) ints in [0, 3). One-hot rows, (4, 3), made by writing 1s into zeros with scatter. | `tensors/08#scatter-one-hot` |  |
| 1794796290121 | x: (5,), y: (3,). out = einsum(x, y, "i, j -> i j"). Write out[2, 1] using x and y. | `tensors/10#pattern-to-cell` |  |
| 1794796290125 | x: (5,), y: (3,). The same value as einsum(x, y, "i, j ->"), without einsum. | `tensors/10#no-shared-letter` |  |
| 1794796290126 | a: (3, 4), b: (4, 5). out = einsum(a, b, "i j, j k -> i k"). Write out[0, 2] using a row of a and a column of b. | `tensors/11#matrix-product-cell` |  |
| 1794796290127 | x: (5,), y: (3,). The same value as t.log(einsum(t.exp(x), t.exp(y), "i, j -> i j")), without einsum, exp or log. | `tensors/10#sum-through-exp` | rungs 12 and 13 below it (Dec 16); the answer is 06#table |
| 1794796290128 | a: (3, 4), v: (4,). The same value as einsum(a, v, "i j, j -> i j"), without einsum. | `tensors/10#keep-the-letter` |  |
| 1794796290130 | a: (3, 4), v: (3,). The same value as einsum(a, v, "i j, i -> i j"), without einsum. | `tensors/10#keep-the-letter` |  |
| 1794796290132 | a: (3, 4), b: (3, 4). The same value as einsum(a, b, "i j, i j ->"), without einsum. | `tensors/11#dot` |  |
| 1794796290134 | x: (5,), y: (3,). The (5, 3) table out[i, j] = x[i] · y[j], without einsum. | `tensors/06#table` |  |
| 1794796290136 | x: (5,), y: (3,). The (5, 3) table out[i, j] = x[i] − y[j]. | `tensors/06#table` |  |
| 1794796290137 | x: (5,), y: (3,). The (5, 3) table of bools, out[i, j] = True where x[i] > y[j]. | `tensors/06#table` |  |
| 1794796290138 | x: (5,), y: (3,). The (3, 5) table out[j, i] = x[i] + y[j]. | `tensors/06#table-swapped` |  |
| 1794796290139 | p: (5, 2), q: (3, 2), each row a point. out[i, j] = p[i] − q[j], shape (5, 3, 2). | `tensors/14#every-pair-difference` |  |
| 1794796290140 | p: (5, 2), q: (3, 2), each row a point. The (5, 3) table of squared distances from each p to each q. | `tensors/14#pairwise-distances` |  |

### ARENA 0.1 (`src::arena::0.1`): 44 cards

| Note id | Front | Home | |
|---|---|---|---|
| 1794533582225 | Five evenly spaced values from 0 to 1, both ends included: [0, 0.25, 0.5, 0.75, 1]. | `tensors/02#linspace-ends` |  |
| 1794533582258 | n = 7, lim = 2.0. n evenly spaced values from -lim to +lim, both ends included. | `tensors/02#spaced` |  |
| 1794533582277 | The values [0, 0.25, 0.5, 0.75]: start 0, step 0.25, stopping before 1. | `tensors/02#arange-step` |  |
| 1794533582300 | Shape (4, 3), every value 7. | `tensors/02#full` |  |
| 1794533582325 | The 3×3 identity matrix. | `tensors/02#eye` |  |
| 1794533582350 | v: (3,). The 3×3 matrix with v on the diagonal and zeros elsewhere. | `tensors/02#diag` |  |
| 1794533582382 | idx: the int64 tensor [2, 0, 3]. One-hot rows of width 4, shape (3, 4): row i has a 1 at column idx[i]. | `tensors/05#one-hot-rows` |  |
| 1794533582400 | The tensor [0, 0, 0, 1, 1]: three zeros, then two ones. | `tensors/09#stack-or-cat` |  |
| 1794533582439 | Shape (5, 3). Each row is [1, y, 0], with y running evenly from -1 to 1 down the rows. | `tensors/09#stack-columns` |  |
| 1794533582454 | xs: (5,), evenly spaced from 0 to 1. The points (x, x²) as rows. Shape (5, 2). | `tensors/09#points` |  |
| 1794533582475 | The values 0 to 4 as a column. Shape (5, 1). | `tensors/06#as-column` |  |
| 1794533582501 | A multiplication table: shape (4, 4), out[i, j] = i * j. No loop. | `tensors/06#index-grid` |  |
| 1794533582526 | A distance table: shape (5, 5), out[i, j] = \|i - j\|. No loop. | `tensors/06#index-grid` |  |
| 1794533582558 | A 4×4 checkerboard of 0s and 1s with 0 in the top-left corner: out[i, j] = (i + j) % 2. | `tensors/06#index-grid` |  |
| 1794533582575 | Shape (3, 4), every row [0, 1, 2, 3]: out[i, j] = j. | `tensors/06#expand` |  |
| 1794533582601 | Shape (3, 4), every column [0, 1, 2]: out[i, j] = i. | `tensors/06#expand` |  |
| 1794533582626 | A 4×4 matrix of ones on and above the diagonal, zeros below. | `tensors/02#triu` |  |
| 1794533582651 | A boolean mask of shape (6,), True at the even positions 0, 2 and 4. | `tensors/05#mask` |  |
| 1794700384945 | m: (3, 4). Its rows, as a tuple of three (4,) tensors. | `tensors/09#unbind-rows` |  |
| 1794700384946 | m: (3, 4). Its columns, as a tuple of four (3,) tensors. | `tensors/09#unbind-along` |  |
| 1794700384947 | x: (2, 3, 4). How many tensors does x.unbind(1) give, and what shape is each? Answer as (count, shape), without computing it. | `tensors/09#unbind-along` |  |
| 1794700384948 | pts: (5, 2), each row a point (x, y). Fill in the right side so x and y are each (5,): x, y = ___ | `tensors/09#unbind-along` |  |
| 1794700384950 | img: (3, 4, 5), channels first. Fill in the right side so r, g and b are each (4, 5): r, g, b = ___ | `tensors/09#unbind-rows` |  |
| 1794700384951 | img: (4, 5, 3), channels last. Fill in the right side so r, g and b are each (4, 5): r, g, b = ___ | `tensors/09#unbind-along` |  |
| 1794700384952 | parts = x.unbind(1) for some x: (2, 3, 4). Rebuild x from parts. | `tensors/09#unbind-undoes-stack` |  |
| 1794700384953 | x: (2, 3); r0, r1 = x.unbind(); then r0[0] = 99. Did x[0, 0] change too? Answer True or False. | `tensors/09#unbind-rows` | the shared storage is 01#shared-cell |
| 1794700384954 | x: (6, 4). Its rows in three pieces of two rows each: a tuple of three (2, 4) tensors. | `tensors/09#split-by-size` |  |
| 1794700384955 | x: (4, 6). Fill in the right side so left and right are each (4, 3), the two halves of the columns: left, right = ___ | `tensors/09#chunk-by-count` |  |
| 1794700384956 | x: (5, 4). The shapes of the pieces x.split(2) gives, as a list of tuples, without computing it. | `tensors/09#split-by-size` |  |
| 1794700384957 | x: (3, 4). The shape of one piece from x.split(1), then the shape of one piece from x.unbind(), as a pair of tuples, without computing it. | `tensors/09#split-keeps-the-axis` |  |
| 1794700384958 | v: (3,). Fill in the right side so a, b and c are plain Python numbers, not tensors: a, b, c = ___ | `tensors/02#plain-numbers` |  |
| 1794700384959 | loss: a 0-dim tensor (one number). Its value as a plain Python float. | `tensors/02#plain-numbers` |  |
| 1794711687126 | tri: (3, 2), three points. Fill in the right side so a, b and c are each (5, 2), each point copied 5 times: a, b, c = ___ | `tensors/13#repeat-new-axis` | unpacking is 09#unbind-rows |
| 1794711687128 | tri: (3, 2). out = repeat(tri, "p d -> n p d", n=5). How many pieces does unpacking out give, and what shape is each? Answer as (count, shape), without computing it. | `tensors/13#repeat-new-axis` | unpacking is 09#unbind-rows |
| 1794711687129 | u: (5, 3), v: (5, 3), each row a vector. The dot product of each row of u with the same row of v, shape (5,). | `tensors/14#per-row-dot` |  |
| 1794711687130 | u: (5, 3), v: (5, 3), each row a 3D vector. The cross product of each row of u with the same row of v, shape (5, 3). | linear-algebra | linear-algebra/01#cross, with a batch axis |
| 1794711687131 | u, v, w: (5, 3), each row a vector. The (5, 3, 3) batch of matrices where matrix n has u[n], v[n] and w[n] as its columns. | `tensors/09#stack-slot` |  |
| 1794711687132 | u, v, w: (5, 3), each row a vector. The (5, 3, 3) batch of matrices where matrix n has u[n], v[n] and w[n] as its rows. | `tensors/09#stack-slot` |  |
| 1794711687133 | A: (5, 3, 3), a batch of matrices. The transpose of each one, shape (5, 3, 3). | `tensors/14#transpose-each` |  |
| 1794711687134 | A: (5, 3, 3), b: (5, 3). For each n, the x that satisfies A[n] x = b[n], shape (5, 3). | linear-algebra | solve |
| 1794711687135 | A: (5, 3, 4), x: (5, 4). For each n, the product A[n] x[n], shape (5, 3), with einsum. | `tensors/14#per-row-matrix-times-vector` |  |
| 1794711687136 | A: (3, 4), one matrix; x: (5, 4), each row a vector. A applied to each row of x, shape (5, 3). | `tensors/14#one-matrix-every-row` |  |
| 1794711687137 | u: (5, 3), v: (5, 4). For each n, the outer product of u[n] and v[n], shape (5, 3, 4). | `tensors/14#per-row-outer` |  |
| 1794711687138 | o: (5, 3), d: (5, 3), s: (5,). For each n, the point o[n] + s[n]·d[n], shape (5, 3). | `tensors/14#per-row-scale` |  |

### Bourke 00 (`src::bourke::00`): 59 cards

| Note id | Front | Home | |
|---|---|---|---|
| 1794511257352 | x: (2, 3, 4). All of dim 0, index 0 of dim 1. Shape (2, 4). | `tensors/03#fix-middle` |  |
| 1794511257353 | x: (2, 3, 4). All of dims 0 and 1, index 1 of dim 2. Shape (2, 3). | `tensors/03#fix-last` |  |
| 1794511257355 | x: (2, 3, 4). All of dim 0, index 1 of dim 1 and index 1 of dim 2. Shape (2,). | `tensors/03#fix-two` |  |
| 1794511257356 | x: (2, 3, 4). Index 0 of dim 0 and index 0 of dim 1, all of dim 2. Shape (4,). | `tensors/03#fix-two` |  |
| 1794511257357 | x: (2, 3, 4). The single value at index 1 of dim 0, index 2 of dim 1, index 3 of dim 2. | `tensors/03#three-axes-cell` |  |
| 1794511257358 | v: (5, 3, 2). Index 2 of dim 1, everything else kept. Shape (5, 2). | `tensors/03#fix-middle` |  |
| 1794511257359 | b: (4, 2, 5). The last index of the last dim, everything else kept. Shape (4, 2). | `tensors/03#ellipsis` |  |
| 1794511257360 | imgs: (batch 3, height 4, width 5). The top row of every image. Shape (3, 5). | `tensors/03#whose-axis` |  |
| 1794511257361 | imgs: (batch 3, height 4, width 5). The left column of every image. Shape (3, 4). | `tensors/03#whose-axis` |  |
| 1794511257362 | imgs: (batch 3, height 4, width 5). The last image. Shape (4, 5). | `tensors/03#fix-first` |  |
| 1794511257363 | x: (2, 3, 4). Index 0 of dim 1, but keep that dim. Shape (2, 1, 4). | `tensors/03#keep-the-axis` |  |
| 1794511257364 | x: (2, 3, 4). All of dim 0, indices 1 and 2 of dim 1. Shape (2, 2, 4). | `tensors/03#range` |  |
| 1794511257365 | seq: (batch 2, position 6, d 3). The vector at the final position of every sequence. Shape (2, 3). | `tensors/03#from-the-end` |  |
| 1794511257366 | seq: (batch 2, position 6, d 3). The first two positions of every sequence. Shape (2, 2, 3). | `tensors/03#range` |  |
| 1794511257367 | seq: (batch 2, position 6, d 3). Every other position, starting from position 0. Shape (2, 3, 3). | `tensors/03#step` |  |
| 1794511257368 | logits: (batch 2, position 6, vocab 3). For every sequence, the value for vocab index 0 at the final position. Shape (2,). | `tensors/03#fix-two` |  |
| 1794513469884 | x: (3, 4) of ints. A tensor of zeros with x's shape. | `tensors/02#like` |  |
| 1794513469885 | The tensor [0, 10, 20, ..., 90]. | `tensors/02#arange-step` |  |
| 1794513469887 | x: (6,), dtype int64. Its mean. (x.mean() raises: mean needs a float dtype.) | `tensors/04#mean-needs-float` |  |
| 1794513469888 | a: (3, 2), b: (3, 2). a @ b raises a shape error. The matrix product that comes out (3, 3). | `tensors/11#rows-against-rows` |  |
| 1794513469889 | a: (3, 2), b: (3, 2). The matrix product that comes out (2, 2). | `tensors/11#rows-against-rows` |  |
| 1794513469890 | a: (4, 3), b: (3, 5). Write the shape of a @ b as a tuple, without computing it. | `tensors/11#matrix-product` |  |
| 1794513469891 | v: (4,). Its dot product with itself, a single number. | `tensors/11#dot` |  |
| 1794513469892 | x: (9,). The position of its smallest value. | `tensors/04#argmin-flat` |  |
| 1794513469893 | x: (8,). The same values as 2 rows of 4. | `tensors/01#reshape-rows` |  |
| 1794513469894 | x: (7,); z = x.view(1, 7); then z[:, 0] = 5. Did x[0] change too? Answer True or False. | `tensors/01#shared-cell` |  |
| 1794513469895 | x: (1, 7). Drop the size-1 dim. Shape (7,). | `tensors/06#squeeze-one` |  |
| 1794513469896 | x: (2, 3). Add a size-1 dim in the middle. Shape (2, 1, 3). | `tensors/06#unsqueeze-middle` |  |
| 1794513469897 | img: (height 4, width 5, channels 3). Channels first. Shape (3, 4, 5). | `tensors/12#permute` |  |
| 1794513469898 | x: (4,). Three copies of x as rows. Shape (3, 4). | `tensors/09#stack-rows` |  |
| 1794513469899 | x: (4,). Three copies of x as columns. Shape (4, 3). | `tensors/09#stack-columns` |  |
| 1794513469900 | x is a tensor that may be on the GPU. As a NumPy array, wherever it is. | `tensors/02#to-numpy` |  |
| 1794513469901 | arr: a NumPy array made by np.arange(1.0, 8.0). As a tensor a float32 model can take. | `tensors/02#from-numpy` |  |
| 1794513469902 | imgs: (batch 3, height 4, width 5). The top-left 2×2 corner of every image. Shape (3, 2, 2). | `tensors/03#range` |  |
| 1794513469903 | imgs: (batch 3, height 4, width 5). The bottom-right pixel of every image. Shape (3,). | `tensors/03#fix-two` |  |
| 1794513469904 | imgs: (batch 3, height 4, width 5). Trim a 1-pixel border off every image. Shape (3, 2, 3). | `tensors/03#crop` |  |
| 1794513469905 | imgs: (batch 3, height 4, width 5). Every second row and every second column of every image. Shape (3, 2, 3). | `tensors/03#step` |  |
| 1794513469906 | imgs: (batch 3, height 4, width 5). Every image mirrored left to right. (imgs[..., ::-1] raises: torch has no negative steps.) | `tensors/03#flip` |  |
| 1794513469907 | seq: (batch 2, position 6) of token ids. Everything except the last position. Shape (2, 5). | `tensors/03#from-the-end` |  |
| 1794513469908 | seq: (batch 2, position 6) of token ids. Everything except the first position. Shape (2, 5). | `tensors/03#shifted-pair` |  |
| 1794513469909 | x: (3, 4). All of its values greater than 5, as a 1-D tensor. | `tensors/05#mask` |  |
| 1794513469910 | x: (3, 4). How many of its values are greater than 5. | `tensors/05#mask-count` |  |
| 1794513469911 | x: (3, 4). The same tensor with every value of 5 or less replaced by 0. | `tensors/05#where` |  |
| 1794513469912 | m: (4, 3). The rows whose first entry is even. Shape (2, 3). | `tensors/05#mask-rows` |  |
| 1794513469913 | scores: (students 4, tests 3). Each student's best score. Shape (4,). | `tensors/04#max-values` |  |
| 1794513469914 | scores: (students 4, tests 3). Which test (0, 1 or 2) was each student's best. Shape (4,). | `tensors/04#argmax-along` |  |
| 1794513469915 | scores: (students 4, tests 3). The row of scores for the student with the highest total. Shape (3,). | `tensors/04#best-row` |  |
| 1794513469916 | x: (2, 3, 4). Flatten everything except dim 0. Shape (2, 12). | `tensors/12#merge-axes` |  |
| 1794513469917 | x: (12,). As 3 columns, with the number of rows worked out for you. Shape (4, 3). | `tensors/01#reshape-rows` | the `-1` is the Note in that section |
| 1794513469918 | x: (3, 4). Its values read column by column, as a 1-D tensor of 12. (x.T.view(-1) raises.) | `tensors/01#column-order` |  |
| 1794513469919 | x: (1, 3, 1, 4). Drop only the first size-1 dim. Shape (3, 1, 4). | `tensors/06#squeeze-one` |  |
| 1794513469920 | a: (2, 3), b: (2, 3). b's rows placed under a's rows. Shape (4, 3). | `tensors/09#cat-rows` |  |
| 1794513469921 | a: (2, 3), b: (2, 3). b's columns placed to the right of a's. Shape (2, 6). | `tensors/09#cat-columns` |  |
| 1794513469922 | a: (2, 3), b: (2, 3). Pair them up along a new last dim, so out[i, j] = [a[i, j], b[i, j]]. Shape (2, 3, 2). | `tensors/09#stack-slot` |  |
| 1794513469923 | imgs: (batch 2, height 3, width 4, channels 3). Channels moved to just after batch. Shape (2, 3, 3, 4). | `tensors/12#permute-with-batch` |  |
| 1794513469924 | X: (samples 5, features 3), w: (3,), b: a number. The linear model's prediction for every sample. Shape (5,). | `tensors/11#matrix-times-vector` |  |
| 1794513469925 | X: (samples 5, in 3), W: (out 2, in 3) (the layout nn.Linear stores), b: (2,). The layer's output. Shape (5, 2). | `tensors/11#linear-layer` |  |
| 1794513469926 | a: (2, 3). Write the shape of (a @ a.T) @ a as a tuple, without computing it. | `tensors/11#matrix-product` |  |
| 1794513469927 | x: float32 values [1.9, 2.5, -0.5]. As int64. | `tensors/02#cast` |  |

### einops basics (`src::einops::basics`): 8 cards

| Note id | Front | Home | |
|---|---|---|---|
| 1793882457659 | ims: b h w c. Put all the images side by side in one row. | `tensors/12#merge-order` |  |
| 1793882457666 | img: h w c. Add a new axis of 5 copies between h and w, without passing a keyword. | `tensors/13#repeat-new-axis` |  |
| 1793882457668 | ims: b h w c. Get the mean image over the batch. | `tensors/13#reduce-an-axis` |  |
| 1793883958909 | ims: b h w c. Interleave the images' columns pixel by pixel. | `tensors/12#merge-order` |  |
| 1793883958914 | x is a list of h w c arrays. What's the einops equivalent of np.stack(x, axis=3)? | `tensors/12#list-as-an-axis` |  |
| 1793883958915 | x is a list of h w c arrays. What's the einops equivalent of np.concatenate(x, axis=1)? | `tensors/12#list-as-an-axis` |  |
| 1793883969443 | ims: b h w c. Flatten everything into one axis. | `tensors/12#merge-everything` |  |
| 1793883969445 | ims: b h w c. Take each image's per-channel max, kept in a shape that broadcasts against ims. | `tensors/13#reduce-keep` |  |

### MathAcademy (`src::mathacademy`): 14 cards

| Note id | Front | Home | |
|---|---|---|---|
| 1794536565824 | The system 2x + y = 5, x + 3y = 10. Its coefficient matrix A as a float tensor, shape (2, 2). | linear-algebra | a coefficient matrix |
| 1794536565845 | u: (2,), v: (2,). The 2×2 matrix whose columns are u and v. | `tensors/09#stack-columns` |  |
| 1794536565870 | A: (2, 2), x, y: numbers. The combination x·(first column of A) + y·(second column of A), as one matrix expression. | linear-algebra | a matrix times a vector as a combination of columns |
| 1794536565896 | A: (2, 2), b: (2,). The x that satisfies Ax = b. | linear-algebra | solve |
| 1794536565920 | A: (2, 2). Its inverse, A⁻¹. | linear-algebra | inverse |
| 1794536565944 | A: (2, 2). Its determinant, ad − bc. | linear-algebra | determinant |
| 1794536565969 | A: (2, 2). True if Ax = b has no unique solution: the determinant is within 1e-6 of zero. | linear-algebra | determinant |
| 1794536565996 | u: (2,), v: (2,). The area of the parallelogram they span. | linear-algebra | determinant as area |
| 1794536566020 | u: (3,), v: (3,). Their dot product, u · v. | linear-algebra | linear-algebra/01#dot |
| 1794536566044 | v: (3,). Its length, ‖v‖. | linear-algebra | norm |
| 1794536566070 | v: (3,). The unit vector in v's direction. | linear-algebra | unit vector |
| 1794536566095 | u: (3,), v: (3,). The cosine of the angle between them. | linear-algebra | cosine |
| 1794536566120 | u: (3,), v: (3,). The projection of u onto v (a vector along v). | linear-algebra | projection |
| 1794536566144 | L1: (2,), L2: (2,): the ends of a segment. The point a quarter of the way from L1 to L2. | linear-algebra | a point along a segment |

### ARENA 0.2, unlinked (`src::arena::0.2`): 7 cards

| Note id | Front | Home | |
|---|---|---|---|
| 1795012527477 | x: (2, 3) float64, possibly on a GPU. Zeros with x's shape, dtype and device. | `tensors/02#like` |  |
| 1795012527479 | x: (2, 3) lives on some device. w: (3,) was built on the CPU. w, moved to wherever x is. | cnns | devices; waits for a rung (docs/decks.md) |
| 1795012527495 | A model that is sure of nothing: logits = t.zeros(4, 10). Its cross-entropy on any labels y. | cnns | the ln 10 starting loss; waits for a rung |
| 1795012527496 | p: (3,) a probability distribution. Its entropy H(p), in nats. | cnns | entropy; waits for a rung |
| 1795012527498 | p: (3,) the true distribution, q: (3,) the model's. The cross-entropy H(p, q), in nats. | cnns | cross-entropy between two distributions; waits for a rung |
| 1795012527499 | p: (3,) the true distribution, q: (3,) the model's. KL(p ‖ q), in nats. | cnns | KL; waits for a rung |
| 1795012527529 | model = nn.Sequential(nn.Linear(4, 3), nn.ReLU(), nn.Linear(3, 2)). The device its parameters live on. | cnns | a model's device; waits for a rung |

## Decided (Dec 5, 2026)

- **Renames:** notebook 05 is `05-lists-and-masks`, notebook 08 is `08-argmax-topk-scatter`, and the last notebook is `14-batches`.
- **Two einsum notebooks:** `10-einsum-patterns` (9 cards, 11 exercises) and `11-einsum-products` (20 cards, 12 exercises). The notebooks after them moved up one number, which makes fourteen.
- **The stable log-sum-exp card** has its own exercise, `tensors/04#log-sum-exp`.
- **The `len(dl)` card** is retired.
- **The 15 linear-algebra cards** wait for a second `linear-algebra` notebook, built after this family's first notebooks.
- **Variants on code cards:** a `Variants` field on `exec-python-v1`, holding a JSON list of `{front, setup, answer, alts, compare}`, as the cell cards do it. The `code` kind shows the card or one of its variants at each review, and `tools/add_code_cards.py` adds a draft file with its variants ([`decks.md`](decks.md)).
- **Pace:** one notebook at a time from 02 onward, each built after the one before is finished.

## Open decisions

1. **The names.** Fourteen notebook slugs and 178 exercise names are proposed above. Only notebook 01's fourteen are in use (recorded in `tests/test_lesson_files.py`); the rest can still change until their notebook is built.
2. **The eight `torch.nn` cards under the 0.0 tag:** whether they should simply be tagged `nb::cnns/01` to `nb::cnns/03`.

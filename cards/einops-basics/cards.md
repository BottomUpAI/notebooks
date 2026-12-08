# Cards: einops basics (tutorial part 1) and ARENA 0.0 einops exercises

All in `Boot Camp::Tensors` (moved from `Boot Camp::ML` on Dec 8, 2026), tagged `topic::einops` `use::interview` `how::requested`, plus `src::einops::basics` (tutorial) and/or `src::arena::0.0` (ARENA). Drawn only from work Nathan had already done: the tutorial notebook in `~/Projects/BottomUpLabs/notebooks/einops-basics` and his filled-in `answers.py` in ARENA_materials. Each back carries a source footer. Pushed 2026-11-05.

1. Tutorial `ims` (6, 96, 96, 3): `b h w c`, channels last. (basics)
2. ARENA `numbers.npy` (6, 3, 150, 150): `b c h w`, channels first. (arena)
3. In a group like `(b w)`, the leftmost name varies slowest. (basics)
4. Interleave columns: `"b h w c -> h (w b) c"`. (basics)
5. Side by side: `"b h w c -> h (b w) c"`. (basics)
6. Stack vertically: `"b c h w -> c (b h) w"`. (arena)
7. 2×3 grid: `"(b1 b2) c h w -> c (b1 h) (b2 w)", b1=2`. (arena)
8. Transpose: `"c h w -> c w h"`. (arena)
9. Channels side by side: `"c h w -> h (c w)"`. (arena)
10. Flatten: `"b h w c -> (b h w c)"`. (basics)
11. Tile twice horizontally: `"c h w -> c h (repeat w)", repeat=2`. (arena)
12. Stretch each pixel: `"c h w -> c h (w repeat)", repeat=2`. (arena)
13. Anonymous repeat: `"h w c -> h 5 w c"`. (basics)
14. Max-pool 2×2: `reduce(img, "c (h 2) (w 2) -> c h w", "max")`. (arena)
15. Batch mean: `reduce(ims, "b h w c -> h w c", "mean")`. (basics)
16. Broadcastable per-image max: `"b h w c -> b () () c"`. (basics)
17. Add trailing axis: `"n -> n 1"`. (arena)
18. Remove trailing axis: `"n 1 -> n"`. (arena)
19. List → `np.stack(x, axis=3)`: `"b h w c -> h w c b"`. (basics)
20. List → `np.concatenate(x, axis=1)`: `"b h w c -> h (b w) c"`. (basics)
21. einsum sums any index missing from the output. (arena)
22. Trace: `"i i ->"`. (arena)
23. Inner: `"i, i ->"`. (arena)
24. Outer: `"i, j -> i j"`. (arena)
25. Matrix-vector: `"i j, j -> i"`. (arena)
26. Matrix multiplication: `"i j, j k -> i k"`. (arena)

Split on 2026-11-05 (same day) so each card asks one question: 17 notes became 26.

Migrated 2026-11-05 to `exec-python-v1` (tagged `exec::python`, review history kept): every card except 1, 2, 3 and 21, which are conceptual and stay on `flashcards-basic-v1`. The four einsum pattern cards (22–26 minus 21) now name their inputs, e.g. `mat: (n, n). Its trace, with einops.einsum.` All 22 setups and answers were read back from Anki, decoded and run.

Deleted 2026-11-07: the four `flashcards-basic-v1` cards (1, 2, 3, 21). Nathan wants only cards whose answers get checked. Card 3's point lives on in card 4's Notes.

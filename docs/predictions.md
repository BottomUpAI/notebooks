# Pretests, predictions and repeated misses

How a notebook asks him to guess before it teaches, and what happens to the cards he keeps missing. Set Dec 16, 2026, from a review of the research on prequestions and tutoring (the numbers below are from the papers named). Cards are not affected: they stay typed answers, checked by running them (`docs/decks.md`).

## What the evidence allows

- **Guessing first helps what was guessed at, and almost nothing else.** Across 97 effect sizes, prequestions improved later memory for their own content (g = 0.54) and not for the rest of the lesson (g = 0.04) (St. Hilaire, Chan & Ahn 2024). So a pretest question only earns its place if its answer is something the notebook is for.
- **Committing is what does it.** Answering gave g = 0.65; only reading the question gave 0.22 (same meta-analysis). One letter typed into a cell is a commitment.
- **Multiple choice works as well as a written answer** (0.51 vs 0.58), so a prediction can spare him the work of decoding what is being asked. When the wrong options are real misconceptions, multiple choice also helps with the facts behind the wrong options (Little & Bjork 2016), the one solid case of spillover.
- **Confident misses get corrected best** (Butterfield & Metcalfe 2001), so each commitment says how sure it is.
- **Prediction teaches through surprise.** An answer anyone would get has nothing to teach (which is why the old `# Predict:` lines were dropped).
- **Pretesting opens; it doesn't replace practice afterward.** Retrieval after learning did better, and carried further, than pretesting alone (Latimier et al. 2019). Each pretest question comes back later as an exercise or a card.

## The pretest

A short block at the top of a notebook: three to six multiple-choice questions, answered before section 1.

1. **Write it first.** The pretest questions are the notebook's spec: what someone who finished it could answer that they couldn't before. Sections are then written to answer them, and each question has an exercise (and so a card) that comes back to it.
2. **Answerable from what he already knows, even wrongly.** A question should call up the right neighborhood (a nearby idea, a similar function), not ask for a fact he has no way to guess at.
3. **No trivia or flavor.** No names, dates, history, or details the notebook never uses again. If it won't come back as an exercise, cut it.
4. **The answer arrives at once,** with one or two sentences of why, and the section that teaches it is named.

## Predictions inside a section

1. **Only where a capable person would plausibly guess wrong:** the place where intuition and the rule disagree (an axis that is summed, a shape that broadcasts the other way, a boundary that is off by one). This is usually the spot the explaining rules already mark as the likely wrong move; the prediction puts it before the explanation, not after.
2. **If no tempting wrong answer exists, there is no prediction.**
3. **First-move questions are multiple choice.** "What's your first move here?" asked open leaves the level unset (a strategy? a function? a loop shape?). The options set the level: four moves at the same grain. Now and then, an option "something else (say what)".
4. **After a surprise,** one sentence on why it looked the other way. The cell asks for it only when the miss was a sure one.

## Writing the options

- Four options, (a) to (d), one right.
- Each wrong option is a mistake someone would actually make: from the notebook's likely wrong moves, from what his cards and predictions have missed before (the private list, below), or from the common misreadings of the idea.
- No joke options and none that are wrong on their face. No trick wording: the question is clear about what it asks (rule 8 in `docs/decks.md`); the difficulty is in the idea.
- The options are the same kind of thing (four shapes, four expressions, four first moves).
- The right letters are spread out (Dec 20, 2026: Rays 01's five answers were all (b), and Rays 02's were a, b, b, b, so the pattern gave them away). Across one notebook's questions, no letter is right more than half the time, rounded up. `tests/test_pretest_letters.py` checks it.

## The cell

The checks module declares each one beside the exercises (`tools/predict.py`):

```python
from predict import prediction

pre1 = prediction("tensors/10", "pre-1", "missing-letter", answer="b",
                  why="j is not after the arrow, so it is summed. Section 3.")
```

and the notebook commits in one line:

```python
check.pre1("b", sure=False)
```

It prints the answer and why at once, right or wrong, and logs the letter, the answer and how sure, privately, one line per commitment. Nothing is scored or shown back as a tally.

## Repeated misses

`uv run tools/missed_cards.py` (Anki open) lists the cards graded Again four or more times, most first, with where each comes from. Usually such a card chains several steps that were never practiced one at a time (the early exp/log einsum card chained four). For each:

1. Count the steps the card needs, in order.
2. Find which already have an exercise (and a card), in the card's notebook or an earlier one.
3. Add the missing ones as rungs in that notebook's plan, smallest first, then pairs, then the card itself at the top (the ladder rule for component cards). Cards for the rungs follow when the notebook has them, and stay within what it taught.
4. Tag each rung's note `rung-of::<note id>`; the scan then shows the ladder, and whether the top card still misses after it.
5. Reword the top card too if it doesn't say what it asks, or its note explains the question before the answer (rule 8).

What the misses have in common goes into the private list of where cards trip (`docs/where-cards-trip.md` in the boot-camp folder), which supplies wrong options and tells the next notebook where to slow down. It describes items, never him.

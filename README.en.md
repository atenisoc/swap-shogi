# swap-shogi

Japanese articles (note series):
[Part 1](https://note.com/long_jacana2392/n/nec8e8d4b3a49) ·
[Part 2](https://note.com/long_jacana2392/n/nbe3c4159b211) ·
[Part 3](https://note.com/long_jacana2392/n/n137e07327474)

A small research project on reducing the first-move (Sente) advantage in shogi with a
**pie rule**: one player makes Sente's first move, the other chooses which side to play.
The rule itself is known: the same first-move pie rule on the standard start was used in the computer-shogi tournament "Denryu-sen Sakura Pie Rule 2023", and a pre-tournament analysis ranked all 30 first moves by engine evaluation (48's diary, 2023). This repository adds what was missing: the actual self-play score of each of the 30 first moves, with data and reproduction code.

**Main result.** Engine self-play (YaneuraOu + Suisho5, 30k nodes/move), 1,000 games for each of
the 30 legal first moves (30,000 games; 22,610 after removing duplicate 7-ply openings; run on a
RunPod 8-vCPU CPU pod in about 4 hours). The usual openings 2g2f / 7g7f give Sente 0.62 / 0.58;
**8 first moves are statistically indistinguishable from 50%** (5i6h, 5i5h, 3g3f, 4i5h, 4g4f, 3i3h,
9g9f, 1g1f; scores 0.47-0.53), and 16 clearly favour Gote. Engine evaluations rank the moves only
moderately well (Spearman 0.73). Full game logs are in `results/pie_firstmove_pod.jsonl.gz`;
see `results/pie_all_firstmoves.md` and `docs/results.md`.

The original idea (random opening, then Gote makes one adjusting move) mostly failed: a one-move
adjustment can only make the mover's own position worse, so when Sente's edge survives Gote's
best reply, nothing can be adjusted.

Engine and evaluation files are not included; versions and download locations are in
`docs/methodology.md`. License: MIT.

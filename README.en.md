# swap-shogi

Japanese articles (note series):
[Part 1](https://note.com/long_jacana2392/n/nec8e8d4b3a49) ·
[Part 2](https://note.com/long_jacana2392/n/nbe3c4159b211) ·
[Part 3](https://note.com/long_jacana2392/n/n137e07327474)

A small research project on reducing the first-move (Sente) advantage in shogi with a
**pie rule**: one player makes Sente's first move, the other chooses which side to play.
The rule combines known ideas (Hex, gomoku Swap2, Tenbin Shogi); no novelty is claimed for it.

**Main result (preliminary).** Engine self-play (YaneuraOu + Suisho5, 30k nodes/move) over all
30 legal first moves, 55–100 games each (2,012 games): the usual openings 2g2f / 7g7f give Sente
about 65%; 7 moves clearly favour Gote; the remaining 21 are statistically indistinguishable from
50% at this sample size. Engine evaluations of the first move did not predict the actual scores well.
See `results/pie_all_firstmoves.md` and `docs/results.md`.

The original idea (random opening, then Gote makes one adjusting move) mostly failed: a one-move
adjustment can only make the mover's own position worse, so when Sente's edge survives Gote's
best reply, nothing can be adjusted.

Engine and evaluation files are not included; versions and download locations are in
`docs/methodology.md`. License: MIT.

# Trust-weighted PageRank (TPR) on the two pilot graphs: written before the runs (2026-12-13)

Why TPR: trusted followers failed its pre-registered test on Higgs-Twitter (2026-12-12). TPR was a secondary
method in that test and met the same rules there. It was therefore picked after seeing Higgs, and
soc-Epinions1 and ego-Twitter were used to design the trust score. Nothing here can confirm TPR.
These runs only show where it works or breaks before one confirmatory test on Slashdot.

Nothing is tuned: trust score Rx*D*F5 and damping 0.85 stay as they were on Higgs.

Runs on each graph:
  1. prototype/hrl.py, same settings and seeds as the first pilot (all ten attack cases, k = 50, 10%,
     Epinions 5 reps / 300 simulations, ego-Twitter 3 / 100), with TPR added.
  2. prototype/higgs.py, the Higgs grid and rules with TPR vs PageRank as the pair the verdict is about
     (5 reps, 200 simulations).

Reported whatever the outcome. The Slashdot test goes ahead either way, with its own plan file.

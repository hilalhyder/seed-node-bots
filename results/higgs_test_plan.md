# Higgs-Twitter confirmation test: rules fixed before the graph was downloaded (2026-12-12)

Claim under test: ranking by trusted followers (TF) protects seed choice under concentrated attacks.

Frozen: trust score Rx*D*F5 with all exponents 1, kappa 1, floor 0.1, farm smoothing 5 (variants.py).
Setup: k = 50; farms and rings; 5, 20, 100 and 1,000 boosted accounts chosen at random; 10% contamination.
Smaller check: 20 boosted accounts at 1% and 5%. This does not affect the verdict.
Reach: simulated on the clean graph. Two models:
  - weighted cascade (WC)
  - IC with the largest p in {0.01, 0.005, 0.002, 0.001, 0.0005} whose best clean reach is at most 3% of nodes
    (chosen from clean reach only, because HRL cannot separate methods once IC saturates)

## Verdict
A cell = attack type x number of boosted accounts x diffusion model (16 cells at 10% contamination).
A cell is informative if plain follower count (TF's unweighted version) has mean HRL of at least 2%.
PASS needs both:
  1. mean TF loss is under one-third of follower count's loss in every informative cell
  2. with no bots, TF reaches at least 95% of the best method's reach, in both diffusion models
FAIL if either is broken; failing cells are listed. INCONCLUSIVE if no cell is informative.

Secondary, same rules, reported but not part of the verdict: BR-SDC vs SDC; trust-weighted PageRank vs PageRank.
Trust-weighted PageRank: node u passes on a share T(u) of its rank to accounts it follows; the rest is spread uniformly.
Repetitions and simulations are set from timing alone: target 5 and 200, at least 3 and 100.

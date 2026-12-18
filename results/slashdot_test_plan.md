# Slashdot confirmation test: rules fixed before the graph was downloaded (2026-12-14 11:22)

Claim under test: trust-weighted PageRank (TPR) protects seed choice under concentrated attacks.
TPR was picked after seeing Higgs-Twitter, and passed Epinions but failed ego-Twitter on clean reach (93.8%).
The rules are the Higgs rules unchanged, with TPR vs plain PageRank as the pair under test.

Graph: SNAP soc-Slashdot0902 (82,168 nodes, 948,464 edges listed), self-links removed, edge u -> v read as u follows v.
Frozen: trust score Rx*D*F5 (exponents 1, kappa 1, floor 0.1, farm smoothing 5); damping 0.85; the code hashed below.
Setup: k = 50; farms and rings; 5, 20, 100, 1,000 boosted accounts chosen at random; 10% contamination;
5 repetitions, 200 simulations. Also 20 boosted at 1% and 5%, not part of the verdict.
Reach on the clean graph: weighted cascade, and IC with the largest p in {0.01, 0.005, 0.002, 0.001, 0.0005}
whose best clean reach is at most 3% of nodes.

## Verdict
16 cells (attack type x boosted accounts x diffusion model). A cell is informative if plain PageRank loses at least 2%.
PASS needs both:
  1. TPR's mean loss is under one-third of PageRank's in every informative cell
  2. with no bots, TPR reaches at least 95% of the best method's reach, in both diffusion models
FAIL if either is broken. INCONCLUSIVE if no cell is informative.

## Secondary, cannot change the verdict
  a. Does TPR keep at least 99% of plain PageRank's clean reach, in both diffusion models?
  b. Follower threshold, for follower count only: it loses at least 2% when the average number of followers added per
     boosted account (farms 2 x bots / boosted, rings 5 x bots / boosted) is at least the top-50 cutoff, and under 2%
     otherwise. Report how many of the 24 cells agree.
  c. Trusted followers vs follower count, and BR-SDC vs SDC, same rules.

One run. It is repeated only if it crashes, with nothing changed except the cause of the crash. Reported whatever the outcome.

## Code (sha256)
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
25b8a5f8d8d5105e328236c18ef008672f3250f19754aaec6eeea52eb7e41a5e *prototype/signals.py
d663aa7ecaa4e2aea569dda27500a1d323d01d0a58f974df1f06865ca7076aed *prototype/sparse_signals.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
15af119978de46b1f2c1507437b44a3b74a9ba2391d050034a262577820d294f *prototype/variants.py

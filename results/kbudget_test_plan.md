# Seed budget: do the verdicts depend on k = 50? Rules written before any run (2026-12-18)

Why: reviewers 2 and 3 asked whether the results hold at other seed budgets, and how the follower-count
threshold (a boosted account must pass the top-k cutoff) scales with k.

Design
  Code: prototype/revision.py kbudget (same attack generators and random seeds as adaptive.py, targeted.py,
    followback.py; same 13 methods; same seed draws as baselines.all_seeds). Code check passed 2026-12-18:
    every method returns k seeds at k = 10; attacks leave the clean graph unchanged; at k = 50 the runner reproduces
    the earlier baselines seeds exactly for all 10 entries checked (soc-Epinions1, farm, 5 boosted, rep 0).
  Graphs: soc-Epinions1, Slashdot, ego-Twitter. k in {10, 50, 200}. k = 50 is rerun so that all 13 methods see the
    same five attacks (VoteRank, Degree Discount and greedy were never run under core or few-active).
  Attacks at 10% bots, boosting 5, 20 or 100 accounts: farm, ring (standard), vouch6 (vouching, 6 mutual follows),
    core (dense bot core), few-active (small-group follow-back at the published 3.3% rate).
  IC p = 0.01 and WC; 5 repetitions; 200 simulations; HRL as in the paper (clean graph, genuine users only).

Measures (per k)
  Worst mean loss per method and attack: largest mean HRL over graphs, models and boosted counts.
  Label per method: HOLDS (worst mean under 2% in all five attacks), BROKEN (2% or more in some attack),
    SEVERE (15% or more in some attack).
  Capture share: share of HRL from bots taking seed slots, over cells with HRL of 2% or more.
  Threshold rule for follower count: for each graph, farm/ring and boosted count, predict "loss of 2% or more" when the
    mean followers added per boosted account reach the top-k cutoff (k-th largest follower count of the clean graph).
    Accuracy = share of (graph, attack, boosted, model) cells predicted correctly.

Rules
  Reproduction: the k = 50 rerun must give the same worst mean loss as the earlier runs (within 0.1 point) wherever
    both exist; otherwise stop and investigate before reading k = 10 or 200.
  STABLE if, for at least 11 of 13 methods, the label at k = 10 and the label at k = 200 equal the label at k = 50.
  Otherwise K-DEPENDENT, listing the methods whose label changes.
  Threshold rule HOLDS AT k if its accuracy is at least 80%.

Predictions, stated now
  STABLE. k-shell stays SEVERE at every k (the core outnumbers any budget). Follower count stays SEVERE.
  k = 10: attacks boosting 5 accounts do the most damage (5 boosted accounts can fill half the seed set); attacks
    boosting 100 do little (followers per boosted account fall below a higher cutoff).
  k = 200: the cutoff is lower, so attacks boosting 100 accounts become damaging for follower count; attacks boosting 5
    do less (5 of 200 slots).
  Threshold rule holds at all three k. Displacement stays the main harm (capture share under 20%) except under core.

Commands (from the project folder)
  python -I prototype/revision.py kbudget data/<graph> results/kbudget_<graph>_k<k>.csv <k> 5 200

Fixed before the run: (sha256 added below before launch)
  rules (this file up to the line above)  ea5a839ace351dac93ddc8d29472ad9975c8a21805a1acc94a80f621247953a9
  prototype/revision.py  56f8da3adcc68975aa212bb0de0b6dcd7a2d3faf836fc56c8384e7c0dece0e07
  prototype/adaptive.py  0a4b127a351effb68e018a26a05837a084d77124155a4c2d4f69be104258ee91
  prototype/baselines.py  953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02
  prototype/followback.py  845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52
  prototype/higgs.py  2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66
  prototype/hrl.py  02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328
  prototype/sparse_signals.py  d663aa7ecaa4e2aea569dda27500a1d323d01d0a58f974df1f06865ca7076aed
  prototype/signals.py  25b8a5f8d8d5105e328236c18ef008672f3250f19754aaec6eeea52eb7e41a5e
  prototype/targeted.py  2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d
  prototype/variants.py  15af119978de46b1f2c1507437b44a3b74a9ba2391d050034a262577820d294f
  results/twibot22_calibration.npz  eb8593c472b932bfab487e3817f264f62d0e6515e26dabc019ba3dfa13048ac8

Deviation, recorded 2026-12-18 while the runs were in progress and before any result was read:
  The runner stores only each method's top-k list, not its full ranking, so S+ (the first k genuine users) and with it
  the capture share of HRL cannot be computed. The share of seed slots taken by bots is reported in its place.

Results (read 2026-12-18 after all 9 runs finished; analysis paper/revision_analysis.py, output results/revision_analysis_out.txt)
  Reproduction: 57 cells compared with the earlier k = 50 runs, largest difference 0.00 points. PASS.
  Verdict: K-DEPENDENT (6 of 13 labels unchanged; rule needed 11). Prediction STABLE FAILED.
    Labels k=10/50/200: every method SEVERE at k = 10 (13 of 13); 10 SEVERE + 3 BROKEN at k = 50; 6 SEVERE + 7 BROKEN
    at k = 200. Changed: trusted followers, PageRank, trust-weighted PageRank, LeaderRank, TrustRank, betweenness, greedy.
    No method HOLDS at any k. Smallest worst loss: trusted followers 2.7% at k = 200. Median worst loss 52.3 / 18.6 / 14.1%.
  Prediction k-shell SEVERE at every k: CONFIRMED (99.9 / 99.9 / 100.0%). Follower count SEVERE at every k: CONFIRMED
    (63.3 / 15.5 / 16.7%).
  Prediction k = 10, boosting 5 does most damage, boosting 100 little: PARTLY. Boosting 100 does little (follower count
    0.1% at most) CONFIRMED; but boosting 20 does more than boosting 5 (follower count 63.3 vs 34.9% under ring).
  Prediction k = 200, boosting 100 becomes damaging for follower count, boosting 5 does less: CONFIRMED (16.7% vs 0.6%).
  Threshold rule: k = 10 36/36 (100%) HOLDS; k = 50 32/36 (89%) HOLDS; k = 200 18/36 (50%) FAILS. Prediction (holds at
    all k) FAILED. All 18 misses at k = 200 except two are boosted accounts that pass the cutoff with HRL under 2%
    (5 boosted accounts take 5 of 200 slots); the other two are Twitter ring b = 100, 407 followers added against a cutoff
    of 434, HRL 2.9%.
  Seed slots taken by bots (deviation measure) where HRL >= 2%: 1 / 2 / 5% of slots; 0% outside core. Consistent with the
    prediction that displacement is the main harm except under core.
  Exploratory (not pre-registered): once boosted accounts pass the cutoff, follower-count loss tracks min(b, k)/k:
    b = 5: 34.9 / 4.1 / 0.6% at k = 10 / 50 / 200; b = 20: 63.3 / 15.5 / 2.7%; b = 100 at k = 200: 16.7%.

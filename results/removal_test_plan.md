# Remove suspected bots first, then choose seeds: rules written before any run (2026-12-15)

Question: if a bot detector removes suspected accounts before seeds are chosen, how good must it be to protect each method?
The detector is simulated, so this measures what a detector of a given quality buys, not any real detector.

Anchor: on TwiBot-22's expert-labelled accounts, the highest recall among the 6 detectors checked was 56.2%, with 79.8% precision and
88.7% accuracy (Feng et al., arXiv 2206.04564, Table 12). Those figures imply about 3% of genuine users wrongly flagged.

Detectors (share of bots caught / share of genuine users wrongly removed)
  none;  50/1 and 50/5 = REALISTIC;  80/1, 90/1, 95/1, 95/5 = OPTIMISTIC
  Missed bots and wrongly removed users are random. The same users are removed in every attack of a repetition, and better
  detectors catch everything weaker ones do. Verified users (TrustRank's list) are never removed.

Graphs: soc-Epinions1, Slashdot, ego-Twitter. k = 50, 5 reps, 200 simulations, IC p = 0.01 and weighted cascade. 10% bots.
Attacks: farm, ring, vouch6 (adaptive.py), few-active (followback.py), core (targeted.py), each boosting 5 or 20 accounts;
  plus ring boosting 100, SDC's worst case. Also no attack, with 1% or 5% of genuine users wrongly removed.
Methods: k-shell, LeaderRank, TrustRank, degree, PageRank, SDC, BR-SDC, trusted followers, trust-weighted PageRank.
  Not run, being slow: VoteRank, Degree Discount, betweenness, greedy.
Loss = 1 - reach / reach of the same method's seeds on the clean, unfiltered graph. It includes the cost of wrong removals.

Rules, per method, on worst mean loss over graphs, models and attacks
  A detector is GOOD ENOUGH if the worst loss is under 2%. Report the weakest detector with 1% wrong removals that is.
  REMOVAL WORKS TODAY if both realistic detectors are good enough.
  REMOVAL HELPS if not, but the worse of the two realistic detectors at least halves the worst loss seen with no detector.
  REMOVAL DOES NOT HELP ENOUGH otherwise.

Expectations, stated now
  No method except k-shell is protected by a realistic detector. k-shell is, because halving a bot core makes it thinner than the
  genuine core; an attacker who expects removal could build a thicker one, which is not tested.
  PageRank and follower count need 95%. Wrong removals alone cost under 2%.
  TrustRank, which lost nothing without follow-backs, needs less than PageRank.
Code check: on email-Eu-core only. Settings will not be changed after it.

Fixed before the run, 2026-12-15 00:26 (sha256 of code and of the rules above):
6b7a5b682fcdd2c93f42c32b5f8eeedc3d254a22d2199d229c3d9d67cf8fe12d *prototype/removal.py
845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52 *prototype/followback.py
2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d *prototype/targeted.py
0a4b127a351effb68e018a26a05837a084d77124155a4c2d4f69be104258ee91 *prototype/adaptive.py
953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02 *prototype/baselines.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
96ed945f0526d12fd14279faef537811cf97bf0a9911d0410f0d53459a623514 *results/removal_test_plan.md

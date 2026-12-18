# Remove suspected bots first, with a detector that misses the best-hidden bots: rules written before any run (2026-12-15)

Question: the last test (removal_test_plan.md) let the detector miss bots at random, which likely flatters removal. Real
detectors miss the bots that look most human. Do the verdicts survive when the missed bots are the best-hidden ones?

Detector order: bots are caught in order of fewest genuine followers, then fewest mutual follows, then the same random order
as before. So at 50% caught, the bots left are the ones that won the most follow-backs from genuine users, or that sit in
the densest part of the bot core. Wrong removals of genuine users are random, exactly as before.
Detectors, graphs, k, repetitions, simulations, models, methods, 10% bots and the loss definition: as in removal_test_plan.md.

Attacks (each boosting 5 and 20 accounts): few-active, churn@3, ring+back@3, churn@13 (followback.py) and core (targeted.py).
  These are the attacks in which bots differ in how human they look. Farms, rings and vouching bots all look alike, so the
  new order equals the old random one for them; farm boosting 20 is rerun only as a check, and must match the last test exactly.
  Combined worst loss = the worse of this run and the last run's farm, ring and vouch6 results (which do not change).
  Clean seeds and the no-detector results must match the earlier runs exactly.

Rules, per method, on the combined worst mean loss, as before:
  GOOD ENOUGH: worst loss under 2%. Report the weakest detector with 1% wrong removals that is.
  REMOVAL WORKS TODAY: both realistic detectors (50/1, 50/5) good enough.
  REMOVAL HELPS: else, the worse realistic detector at least halves the worst loss seen with no detector.
  REMOVAL DOES NOT HELP ENOUGH: otherwise.
  The claim "removal and trust weighting work better together" STANDS if trust-weighted PageRank and trusted followers
  both still get HELPS and need no more than 90% caught; WEAKENED if either drops to DOES NOT HELP ENOUGH or needs 95%;
  otherwise it is reported as narrower.

Expectations, stated now
  Missing the best-hidden bots makes every method worse than in the last test at the realistic detectors.
  k-shell's 50/1 result breaks under core (over 15%), since the bots left are the densest ones.
  PageRank and TrustRank now need more than 95%.
  Trust-weighted PageRank and trusted followers still HELP, but need 95% rather than 80% and 90%, so the claim is WEAKENED.
Limits: this is one plausible way a detector errs, not a measured one. It does not include attackers who add bots expecting
  removal. VoteRank, Degree Discount, betweenness and greedy are still not run.
Code check: on email-Eu-core only (passed: farm removals identical to removal.py; orders and counts asserted; 2,808 rows as
  expected). Settings will not be changed after it.

Fixed before the run, 2026-12-15 (sha256 of code and of the rules above):
deac36636bccb4e26b346680624c1a67e62a686689f1bd536f20b5736e1d263a *prototype/removal_hard.py
6b7a5b682fcdd2c93f42c32b5f8eeedc3d254a22d2199d229c3d9d67cf8fe12d *prototype/removal.py
845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52 *prototype/followback.py
2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d *prototype/targeted.py
0a4b127a351effb68e018a26a05837a084d77124155a4c2d4f69be104258ee91 *prototype/adaptive.py
953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02 *prototype/baselines.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
5429c47829a9ead8661adae10724fb5067734d00e7a3fd4214361493075f2de3 *results/removal_hard_test_plan.md (rules text above this list; corrected 21:10, before any result: first hash was taken mid-write)

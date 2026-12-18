# Trusted followers on rings that earn follow-backs, with random misses: rules written before any run (2026-12-15)

Question: in the hidden-bot test (removal_hard_test_plan.md), trusted followers lost 16.3% with a realistic detector, on rings
that earn 3% follow-backs. That attack was never run with random misses, so the drop cannot be split between the detector
and the attack. This run fills that one cell: the same attack with the random-miss detector of removal_test_plan.md.

Code: removal_random.py = removal_hard.py with bots caught in removal.py's random order (checked identical on email-Eu-core).
Attacks: ring+back@3 boosting 5 and 20; farm boosting 20 as a control, which must match both earlier removal runs exactly.
Everything else as before: soc-Epinions1, Slashdot, ego-Twitter; k = 50; 5 reps; 200 simulations; IC p = 0.01 and weighted
cascade; 10% bots; 9 methods; detectors none, 50/1, 50/5, 80/1, 90/1, 95/1, 95/5. No-detector results must match exactly.

Decision, for trusted followers on ring+back@3 (worst mean loss, worse of the two realistic detectors):
  CAUSED BY THE DETECTOR if under 7.8% (half its 15.6% no-detector loss): with random misses removal would have helped.
  CAUSED BY THE ATTACK if 7.8% or more: random misses do not rescue it either, so its "not enough" verdict holds in both runs.
  Then restate trusted followers' verdict in the random-miss run with this attack included (same rules as before).
  Also report every method's realistic worst loss on this attack, random vs hidden-bot misses.
Expectation, stated now: CAUSED BY THE ATTACK. Each ring of 25 bots follows the same 5 accounts, so half a ring still lifts them.
Code check: email-Eu-core only (passed: removals identical to removal.py at all 7 detectors; 792 rows as expected).

Fixed before the run, 2026-12-15 23:36 (sha256 of code, and of the rules text above):
ed9412dc2b6285c6807404e2bb65c6bc583296baa4c7959ab25decc232d59506 *prototype/removal_random.py
deac36636bccb4e26b346680624c1a67e62a686689f1bd536f20b5736e1d263a *prototype/removal_hard.py
6b7a5b682fcdd2c93f42c32b5f8eeedc3d254a22d2199d229c3d9d67cf8fe12d *prototype/removal.py
845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52 *prototype/followback.py
2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d *prototype/targeted.py
0a4b127a351effb68e018a26a05837a084d77124155a4c2d4f69be104258ee91 *prototype/adaptive.py
953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02 *prototype/baselines.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
a839fcb3080c59351a5e761eb1c73a53c68eddc14b3d8a16dfb43ee30931cdf5 *results/removal_random_test_plan.md (rules text above this list)

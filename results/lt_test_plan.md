# Linear Threshold model: do the verdicts depend on the spread model? Rules written before any run (2026-12-16)

Question: every verdict so far used independent cascade (IC, p = 0.01) and weighted cascade (WC). Do they hold under the
Linear Threshold model (LT), the other standard model in influence maximisation?

Model: user u is influenced by each account it follows with weight 1/(accounts u follows); thresholds uniform on [0, 1].
  Simulated as live edges (Kempe, Kleinberg and Tardos 2003): each user keeps one followee, chosen at random.
  Checked against a direct threshold simulation on email-Eu-core: 5 seed sets, 3,000 samples each, all within 1.1 standard errors.
Seeds are NOT chosen again: every seed set saved by the earlier runs (baselines, targeted, followback, betweenness, removal,
  removal_hard, removal_random) on soc-Epinions1, Slashdot and ego-Twitter is re-simulated under LT. 200 samples, as before.
  Loss = 1 - LT reach / LT reach of the same method's clean seeds from the same run and repetition.
Not tested: greedy, whose seeds were optimised for IC or WC specifically. So 12 of the 13 methods.
Caution, known before the run: LT spreads far further than the other models (about 40% of soc-Epinions1 from 50 clean seeds,
  against about 20% for WC and 1.3% for IC). When most of the graph is reached anyway, losses tend to shrink.

Realistic settings, as in followback_test_plan.md (tools: prototype/lt_ref.py): attacks with no follow-backs (farm, ring,
  +pop10, vouching, core), plus churn@3, ring+back@3, few and few-active. Out: 30% follow-back attacks, 13% and 20% rates,
  verified@f. Reference from IC/WC on the same seed sets: all 12 broken; severe = all except TrustRank (11.9%) and betweenness (5.1%).

Rules, per method, on worst mean LT loss over realistic attacks and the three graphs (no detector):
  BROKEN at 2% or more; SEVERE at 15% or more.
  HEADLINE HOLDS UNDER LT: all 12 broken and every method keeps its IC/WC label (10 severe, 2 broken).
  HOLDS IN PART: all 12 broken, but at least one label changes.
  DEPENDS ON THE MODEL: at least one method is not broken under LT.
Removal, with the same rules and attack sets as the proposal: random misses = removal run + removal_random ring+back@3;
  hidden-bot misses = removal_hard + the removal run's farm, ring and vouch6. Realistic detectors 50/1 and 50/5.
  "Removal clearly helps only trust-weighted PageRank" HOLDS UNDER LT if trust-weighted PageRank gets HELPS (or WORKS) under
  both kinds of miss, and no other method except k-shell does; otherwise report which methods differ.

Expectations, stated now
  Losses are smaller under LT than under WC for most methods, because LT saturates.
  All 12 stay broken, but 2 to 4 methods near 15% (follower count, Degree Discount, trusted followers) drop to broken only:
  HOLDS IN PART. k-shell and SDC stay severe.
  The removal claim holds under LT.
Code check: email-Eu-core for the model; soc-Epinions1 with 2 samples for the plumbing (11,955 rows, as expected).
  Settings will not be changed after it.

Fixed before the run, 2026-12-16 00:26 (sha256 of code, and of the rules text above):
a1c695adc38be3713f40ab897839366b304aaea768cf422a6624aaaa15ef0183 *prototype/lt.py
d61bf0d542a7560c8ffcab325bd15f464b237dcdd0adc4b2d39942fb2ed7fb10 *prototype/lt_ref.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
2beca34900b6edb383735411cf3e1a110810fd330b6c8148f82ea11c6cdcb696 *results/lt_test_plan.md (rules text above this list)

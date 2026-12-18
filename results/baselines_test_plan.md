# Remaining baselines under adaptive attack: rules written before any run (2026-12-14)

Same contaminated graphs as adaptive_test_plan.md (same code and random seeds): soc-Epinions1, Slashdot, ego-Twitter;
27 attack settings, 5 reps, k = 50, 200 simulations, IC p = 0.01 and weighted cascade (WC).

Methods added
  SDC, BR-SDC; k-shell (undirected); LeaderRank; VoteRank; Degree Discount (p = 0.01)
  Betweenness: estimated from 100 source nodes, the same genuine ones on clean and attacked graphs, plus bots in proportion
  Greedy: reverse-reachable-set greedy (100,000 sets) in place of CELF, which is too slow here. Seeds are chosen for the
    diffusion model they are scored on, on the attacked graph. Its clean reference is the mean over the repetitions
  TrustRank: rank restarts only at verified users, here a random 1% of genuine accounts that follow someone, redrawn each
    repetition. This is information no other method gets, so it is a comparison, not a like-for-like rival
Not run: interest-aware detection and IDT-Cascade (need user attributes or cascades, which these graphs lack);
SybilRank (undirected; TrustRank stands in for that family).

Rules, per method, on mean loss over repetitions at 10% contamination
  HOLDS      under 2% in every case
  VULNERABLE at least 2% in some case
  SEVERE     at least 15% in some case (the level all four earlier methods reached)
Clean reach as a share of the best method is reported beside it, since a method can be stable because it is weak.
The proposal's "no method tested is safe" claim is widened only to methods that are not HOLDS.
The attacks were not designed against these methods, so HOLDS means against these attacks only.

Expectations, stated now: TrustRank holds except where bots earn follow-backs; k-shell holds with weak clean reach;
SDC, Degree Discount, VoteRank and greedy are severe.

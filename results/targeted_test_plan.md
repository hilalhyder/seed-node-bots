# Attacks aimed at k-shell, LeaderRank and TrustRank: rules written before any run (2026-12-14)

Question: do the three methods that did best so far still do well against attacks built for them?
No method is changed or tuned. Graphs: soc-Epinions1, Slashdot, ego-Twitter. k = 50, 5 reps, 200 simulations,
IC p = 0.01 and weighted cascade (WC). Boosted accounts and verified users are the same random draws as in the earlier tests.
Every bot follows 5 boosted accounts (all of them when only 5 are boosted).

Attacks
  core        aimed at k-shell. Each bot also follows c random other bots, c = the clean graph's largest coreness + 5.
              Needs only the public graph.
  churn       aimed at LeaderRank and TrustRank. Each bot follows 10 random ordinary accounts, 30% follow back, then the
              bot unfollows all 10. It keeps the followers and passes score only to boosted accounts.
              Same 10 requests and 30% as the earlier "+back10".
  churn-low   as churn, but requests go only to accounts that follow 1-5 others, which pass on a larger share per link
  verified    aimed at TrustRank. As churn, but each bot sends 1 request, to a verified user. Assumes the verified list is public
Settings: 10% bots boosting 5, 20 or 100 accounts; 1%, 2% and 5% bots boosting 5.

Rules
  An attack BREAKS a method if mean loss is at least 2% in any 10% cell, on any graph or model; SEVERE if at least 15%.
  Each target is judged on the attacks aimed at it. k-shell: core. LeaderRank: churn, churn-low.
  TrustRank: churn, churn-low, verified; "verified" is also reported apart, since it assumes more.
  If all three targets break, the proposal may say "every method tested was broken by at least one attack".
  If any holds, it is named as holding. The lowest bot share that costs 2% or more is reported for each target.
  Worst loss over all attacks, old and new, is compared for LeaderRank and trust-weighted PageRank (TPR).
Also scored, not judged: degree, PageRank, SDC, BR-SDC, trusted followers, TPR. Not rerun, being slow and not
targets: VoteRank, Degree Discount, betweenness, greedy.

Expectations, stated now
  core is severe for k-shell on soc-Epinions1 and Slashdot, even at 1% bots. ego-Twitter is uncertain: k-shell's clean
  reach is so low there that swapping its seeds for random accounts may not hurt.
  churn and churn-low break LeaderRank, churn-low more; severe is uncertain.
  verified is severe for TrustRank; churn breaks it too.
  TPR holds against churn, because the bots' remaining follows are unreturned and so earn little trust.

Code check: run on email-Eu-core only, to test that the code works. Attack settings will not be changed after it.

Fixed before the run, 2026-12-14 21:09 (sha256 of code and of the rules above):
2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d *prototype/targeted.py
953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02 *prototype/baselines.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
5f40f9017a74ba97ce098a6931be08fd7d5cfb13c55f684b0d60c5fd7d89b55b *results/targeted_test_plan.md

# Follow-back rates taken from published experiments: rules written before any run (2026-12-14)

Why: churn, verified and "+back10" assumed 30% of users follow a bot back. Published rates are lower:
  random active users 3.34% (142 of 4,246; arXiv 2403.15856); users known to follow spammers 13% (65 of 500; Ghosh et al. 2012);
  targeted users whose tweets the bots also liked 19.3% (arXiv 2008.00049); followers of follow-back accounts 36% (arXiv 2403.15856).
Question: which verdicts survive at realistic rates? No method is changed. The 30% results are already known.

Same graphs, boosted accounts, verified draws, k = 50, 5 reps, 200 simulations, IC p = 0.01 and weighted cascade.
10% bots boosting 5, 20 or 100 accounts.

Attacks
  churn@f, ring+back@f, verified@f   as before, with follow-back rate f = 3%, 13% or 20%. Requests per bot unchanged (10, 10, 1)
  few          churn with 90 requests per bot, where only a fixed 3.3% of active accounts ever follow back, and always do.
               About 3 follow-backs per bot, the number the 30% churn attack got, but all from a small group drawn at random
  few-active   as few, but the group is drawn with probability proportional to accounts followed, since Ghosh et al. found
               that accounts which follow spammers back are highly active

Rules
  REALISTIC settings: f = 3% for churn and ring+back, plus few and few-active. "verified" is reported apart (public list assumed).
  For LeaderRank, TrustRank and trust-weighted PageRank (TPR), on worst mean loss over the realistic settings:
    SEVERE STANDS at 15% or more; BROKEN, NOT SEVERE at 2% to 15%; NOT BROKEN BY REALISTIC FOLLOW-BACKS below 2%.
  Those words replace the 30% verdict in the proposal, and the 30% figures stay only as an upper-bound case.
  Known already: LeaderRank loses up to 6% to standard farms and rings, with no follow-backs, so for it only "severe" is open.
  TrustRank loses nothing without follow-backs, so for it "broken" is open too. TPR is also broken by vouching, which needs none.

Expectations, stated now
  At 3%: LeaderRank broken but not severe; TrustRank under 2% for churn, over 2% for verified; TPR under 2% for churn.
  few: close to churn at 30%, so severe for LeaderRank and TrustRank. few-active: weaker than few, because active accounts
  split their score over many follows.
Code check: on email-Eu-core only. Settings will not be changed after it.

Fixed before the run, 2026-12-14 22:04 (sha256 of code and of the rules above):
845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52 *prototype/followback.py
2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d *prototype/targeted.py
953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02 *prototype/baselines.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
dcb0d7db7074cb11d3a71209758f6ebe2cfbb8e4d4f332d18662227f80599455 *results/followback_test_plan.md

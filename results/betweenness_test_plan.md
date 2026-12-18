# Betweenness at realistic follow-back settings: rules written before any run (2026-12-14)

Why: betweenness lost 14.0% to rings whose follows were returned 30% of the time, and under 2% to every attack without
follow-backs. 30% is too high for ordinary users (see followback_test_plan.md). Betweenness was not in the targeted or
follow-back runs, so "every method was broken" is unproven for it.

Same graphs, boosted accounts, k = 50, 5 reps, 200 simulations, IC p = 0.01 and weighted cascade, 10% bots boosting 5, 20
or 100 accounts. Betweenness is estimated as in baselines.py: the same 100 genuine source nodes on clean and attacked
graphs, plus bot sources in proportion.

Attacks: churn@3, ring+back@3, few, few-active (code and draws of followback.py), and core (targeted.py), which needs no follow-backs.
None was designed against betweenness.

Rules, on worst mean loss over all cells
  NOT BROKEN below 2%; BROKEN, NOT SEVERE at 2% to 15%; SEVERE at 15% or more.
  If broken: "every method tested was broken at realistic settings" may be used.
  If not: the paper says 12 of 13, names betweenness as not broken, and gives its clean reach (62-78% of the best method) beside it.
  The estimate is noisy (earlier losses went down to -4.7%), so a worst case within 2 standard errors of 2% is called borderline.

Expectation, stated now: broken, not severe. Follow-backs put bots on short paths between genuine users, so ring+back@3
and few should cost 2-10%; churn and core little, since nobody reaches anyone new through those bots' own follows.
Code check: on email-Eu-core only.

Fixed before the run, 2026-12-14 23:34 (sha256 of code and of the rules above):
5e89ce142102b246a1729fcb17d779ceeda2cf27ce876bf8ff3cb616031b27e1 *prototype/between.py
845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52 *prototype/followback.py
2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d *prototype/targeted.py
953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02 *prototype/baselines.py
2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66 *prototype/higgs.py
02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328 *prototype/hrl.py
13eb0701d7685de122ec8a213d690e0a1ad9fc845610b41f424fa8277421bb12 *results/betweenness_test_plan.md

# TwiBot-22 against fairer synthetic references. Rules written before any run (2026-12-18)

Why: reviewer 1 noted that the TwiBot-22 test compared real bots, which look dispersed, with a reference built only from
concentrated attacks, so disagreement was close to built in. This test adds two references. It is a secondary,
exploratory test: the verdict of results/twibot22_test_plan.md (DISAGREES) stands and is not replaced.

References (all 13 methods, k = 50, IC p = 0.01 and WC, 5 repetitions, 200 simulations; soc-Epinions1, Slashdot,
ego-Twitter; code prototype/revision.py reference)
  DISPERSED: farms and rings boosting 1,000 accounts at 10% bots, and random spammers (preferential attachment,
    5% followed back, sparse_signals.Injector) at 10% bots. Per method and model: mean HRL over the 3 attacks x 3 graphs.
  CALIBRATED: bots matched to TwiBot-22 (results/twibot22_calibration.npz, measured 2026-12-18 from the converted
    graph, no loss outcomes involved): 0.163 bots per human; per human-human edge 0.1095 bot->human, 0.0483
    human->bot and 0.0087 bot->bot edges; bot out- and in-degrees drawn from TwiBot-22's bots; bot targets drawn
    proportional to (followers + 1)^alpha, alpha set so that the share of bot follows landing on the top 1% of humans is
    1.16 times the share of human follows landing there (as in TwiBot-22); bots' human followers drawn in proportion to
    how many accounts they follow (TwiBot-22: such humans are more active); bot-bot pairs uniform.
    Per method and model: mean HRL over 3 graphs.
    Known deviation, from the code check on soc-Epinions1: after duplicate follows are removed, bot->human edges are
    0.1025 per human edge (target 0.1095) and the top-1% ratio is 1.07 (target 1.16). Accepted as is.
    Not modelled: the crawl. TwiBot-22's follow graph exists only around about 10,000 expanded users.

Comparison with TwiBot-22 (results/twibot22.csv, unchanged)
  TwiBot-22 side: WC only is informative (8 methods with HRL of 2% or more); IC is not (2 methods). IC is reported only.
  A reference is informative under a model if at least 3 methods have mean |HRL| of 2% or more.
  If the reference is informative under WC: tau_b over the 13 methods, MATCHES if tau_b > 0.6, PARTLY if 0.3 to 0.6,
    DOES NOT MATCH if below 0.3. With 13 methods, tau_b must exceed 0.33 to differ from a random order at the one-sided
    5% level (permutation, 200,000 draws), so only a strong match can be told apart from none.
  If the reference is not informative under WC: verdict PREDICTS NO LOSS, and the number of methods with TwiBot-22 HRL of
    2% or more that the reference puts under 2% is reported.
  Secondary: number of methods with HRL of -2% or less (TwiBot-22: 3 under IC, 1 under WC); betweenness's rank.

Predictions, stated now
  DISPERSED: PREDICTS NO LOSS (every method under 2%, as in the pilot's dispersed attacks).
  CALIBRATED: not informative or DOES NOT MATCH; no method reaches -2% (the negative TwiBot-22 losses come from the
    crawl, which neither reference models). Betweenness is the method with the largest calibrated loss, because its
    sampled sources include bots in proportion.

Commands (from the project folder)
  python -I prototype/revision.py reference data/<graph> results/reference_<graph>.csv 5 200

Fixed before the run: (sha256 added below before launch)
  rules (this file up to the line above)  2d3ab06f1f38bb78d7c75b492efe32dd7043579450b4e9e82bd64f5b87bc712a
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

Results (read 2026-12-18 after all 3 runs finished; analysis paper/revision_analysis.py, output results/revision_analysis_out.txt)
  DISPERSED, WC: informative by the rule (exactly 3 methods with |HRL| >= 2%, all negative: SDC -3.5, BR-SDC -2.8,
    betweenness -2.3%); tau_b 0.05 -> DOES NOT MATCH. Every positive loss is under 2% (largest 0.0%).
    Prediction PREDICTS NO LOSS: FAILED on the letter of the rule (informative only through negative losses); no method
    shows a positive loss, as predicted.
  CALIBRATED, WC: informative (13 methods), tau_b 0.10 -> DOES NOT MATCH. Prediction CONFIRMED.
    Losses: BR-SDC 18.0, SDC 11.5, greedy 5.4, Degree Discount 5.1, VoteRank 5.0, betweenness 5.0, trusted followers 4.5,
    follower count 3.8, PageRank 3.6, TrustRank 3.5, trust-weighted PageRank 3.1, LeaderRank 3.1, k-shell -3.8%.
  Methods <= -2%: dispersed 3 (WC), calibrated 1 (k-shell, WC). Prediction (calibrated: none) FAILED.
  Betweenness: rank 6 of 13 under calibrated WC (5.0%), not the largest. Prediction FAILED.
  IC (reported only): dispersed not informative (tau -0.23); calibrated 12 informative, tau 0.08.
  Reading: neither fairer reference reproduces TwiBot-22's order (WC tau 0.05 and 0.10, both under the 0.33 needed to
    tell a match from chance). Negative losses do arise from synthetic bots without any crawl (dispersed bots, and
    k-shell under calibrated bots), so the crawl is not needed to explain negative losses.

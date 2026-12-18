# TwiBot-22: do the synthetic findings hold with real, labelled bots? Rules written before the data is downloaded (2026-12-16)

Question (RQ5): seed-selection methods were ranked by how much human reach they lose to synthetic bots. Do they rank the
same way when the bots are TwiBot-22's real, labelled ones? Proposal hypothesis: Kendall's tau above 0.6.

Status: rules settled 2026-12-16. Hashes are added after the CONFIRM checks and the code check, before the first run.
Facts marked CONFIRM are from memory of the TwiBot-22 paper (arXiv 2206.04564) and are checked on download, before any run.

Data
  Download only label.csv, split.csv, edge.csv and user.json. Tweet files are not needed.
  CONFIRM: about 1,000,000 users, about 14% labelled bot; edge.csv mixes 14 relation types, of which only the follow
    relations are kept ("following", and "followers" if it is not just the same edges reversed).
  Edge direction as in the rest of the project: u -> v means u follows v, so influence runs from v to u.
    Check on download: for a few users, the "following" edges match the following count in user.json, and the
    "followers" edges are not duplicates of "following" reversed. Duplicates are removed; self-links are dropped.
  Recorded before any run, in this file: nodes, follow edges, bot share, share of edges touching a bot,
    size of the largest weakly connected component.

Graphs
  G' (contaminated) = the follow graph on all labelled users, bots included.
  G  (clean)        = the subgraph induced by human-labelled users: bots and all their edges removed.
  Seeds are chosen on G' and on G; reach is simulated on G and counted among humans only, as in hrl.py.
  HRL for a method = 1 - human reach of its G' seeds / human reach of its G seeds.
  Split into capture (bots that take seed slots) and displacement (humans pushed out by boosted humans), as in the proposal.
  Note: G is not a graph that was never touched by bots. Humans may have followed bots back, and those edges vanish with
    the bots. This is the same definition as the synthetic benchmark, where the clean graph is the one before injection.

Methods (13, as in the pilot)
  follower count, PageRank, trusted followers, trust-weighted PageRank, SDC, BR-SDC, k-shell, LeaderRank, VoteRank,
  Degree Discount, betweenness (100 genuine source nodes, plus bots in proportion), greedy (reverse-reachable sets), TrustRank.
  Trust score frozen as in the Higgs test: Rx*D*F5, all exponents 1, kappa 1, floor 0.1, farm smoothing 5 (variants.py).
  TrustRank's verified users (decided 2026-12-16): accounts marked verified in user.json, labelled human, that follow
    someone. This is real outside information, closer to practice than the pilot's random draw, and fixed, so TrustRank
    needs no repetitions. If fewer than 100 such accounts exist, fall back to a random 1% of humans who follow someone.
    The pilot's random 1% is reported beside it either way. Number of verified humans and verified bots recorded on download.
  Greedy (decided 2026-12-16): dropped if one seed set (one graph, one diffusion model) takes more than 6 hours.
    The drop is reported, and tau then uses the remaining 12 methods. Betweenness is kept.

Diffusion and settings
  k = 50. Weighted cascade (WC), and IC with the largest p in {0.01, 0.005, 0.002, 0.001, 0.0005} whose best clean reach
    is at most 3% of human nodes (the Higgs rule, chosen from clean reach only).
    If no p meets the rule, the smallest is used and a warning printed (happens only when k is a large share of the graph,
    as in the email-Eu-core code check; not expected with about 860,000 humans).
  LT as a secondary check, with the live-edge simulation of lt_test_plan.md (greedy left out, as there).
  Repetitions: methods with randomness (betweenness sources, greedy) target 5 repetitions, at least 3. The other methods
    are deterministic on a fixed graph, so they run once. Greedy's clean reference is its mean over repetitions, as in
    baselines.py. Simulations are split into 10 batches with fixed random seeds, for the bootstrap.
  Simulations: target 200, at least 100, set from timing alone.

Synthetic reference ranking (fixed now, from runs already done)
  Per method and diffusion model: mean HRL over a common set of realistic attacks at 10% contamination, averaged over
  soc-Epinions1, Slashdot and ego-Twitter: farm, ring, farm+pop10, ring+pop10, vouch6 and vouch20, each boosting 5, 20
  or 100 accounts (18 cells per graph, 54 in all), from adaptive_*.csv and baselines_*.csv.
  Changed 2026-12-16, before any TwiBot-22 data: the first draft used all realistic attacks of lt_test_plan.md, but the
    methods were not all run on the same attacks (VoteRank, Degree Discount and greedy saw 6 of them, others up to 23),
    so their means would not be comparable. The adaptive and baselines runs used the same attacked graphs and cover all
    13 methods, greedy included. The follow-back attacks (churn@3, ring+back@3, few, few-active) and core are left out
    for that reason. Synthetic IC used p = 0.01; it is compared with TwiBot-22's IC at the p chosen below.
  Mean, not worst (decided 2026-12-16), because real bots are a mix of behaviours rather than one attack.
    tau against the worst-over-attacks ranking is reported beside it, outside the verdict.

Rules (per diffusion model, WC and IC; LT reported only)
  Informative if at least 3 methods have mean HRL of 2% or more on TwiBot-22. If not, INCONCLUSIVE: real bots barely
    hurt seed selection here, and a ranking of near-zero losses means nothing. This is reported as a finding in itself.
  tau = Kendall's tau-b between the TwiBot-22 HRL ranking and the synthetic reference ranking, over the same methods.
  If exactly one of WC and IC is informative, the verdict comes from that model alone: AGREES IN PART if its tau > 0.6,
    otherwise DISAGREES (added 2026-12-16, before any data: the first draft did not cover this case).
  AGREES if tau > 0.6 in both WC and IC.
  AGREES IN PART if tau > 0.6 in one model, or between 0.3 and 0.6 in both.
  DISAGREES otherwise.
  Uncertainty: 95% interval for tau from a bootstrap over TwiBot-22 repetitions and simulation batches, reported beside it.

Secondary, reported but not part of the verdict
  Magnitude: is each method's TwiBot-22 HRL within the range of its synthetic HRL across the realistic attacks?
  Capture vs displacement: share of TwiBot-22 HRL from bots taking seed slots. The synthetic concentrated attacks took
    no slots; human-mimicking bots took 7-17%.
  Case study, with the RQ4 rule: trust-weighted PageRank and trusted followers PROTECT if their HRL is under one-third of
    PageRank's and follower count's, and their clean reach is within 5% of the best method's.
  Label noise: repeat on the test split only (CONFIRM it carries the most reliable labels).
  Bot removal (prototype/twibot22_removal.py): the classifier-filtered baseline on the real bots.
    Detectors as in removal_test_plan.md: none; 50/1 and 50/5 REALISTIC (anchored on the best detector in TwiBot-22's own
      Table 12, 56.2% recall); 80/1, 90/1, 95/1, 95/5 OPTIMISTIC. Plus 0/1 and 0/5 on the clean graph: wrong removals alone.
    Two kinds of miss: random (removal.py's order) and hidden-bot (removal_hard.py: bots with the fewest genuine followers
      are caught first, so the ones that matter most are missed). Verified humans are never removed.
    The same 9 methods as the removal runs (targeted.seeds), the same IC p as the main run, WC; reps as above.
    Loss = 1 - reach / reach of the same method's seeds on the clean graph with nobody removed.
    Rules, per method and kind of miss, on worst mean loss over IC and WC, as removal_test_plan.md:
      WORKS TODAY if both realistic detectors give under 2%; HELPS if the worse of them at least halves the no-detector loss;
      NOT ENOUGH otherwise; and the weakest detector with 1% wrong removals that gives under 2%.
      Added for real bots: NOTHING TO PROTECT if the no-detector loss is already under 2%.
    Compared with the synthetic claim "removal clearly helps only trust-weighted PageRank" (proposal, removal section).
    Expectation, stated now: most methods NOTHING TO PROTECT, because real bots are mostly dispersed; where a method does
      lose, the hidden-bot detector gives NOT ENOUGH, because the bots that take seed slots are the ones with most followers.
    Code check done 2026-12-16 (log results/twibot22_removal_check_log.txt), passed: with no detector it picks exactly
      twibot22.py's seeds for all 9 methods; removal counts exact; stronger detectors remove supersets; verified humans kept;
      the hidden-bot order is sorted by genuine followers; 540 rows as expected; the clean reference loses 0.

Expectations, stated now
  Real bots in a crawled graph are mostly dispersed rather than concentrated on a few accounts, so HRL is small for most
  methods, as Münch et al. 2019 found. Risk: INCONCLUSIVE.
  If informative, tau is positive but below 0.6 (AGREES IN PART), because no single synthetic attack resembles the real mix.
  Capture is a larger share of the loss than in the synthetic concentrated attacks.

Code check: on email-Eu-core with a random 14% of nodes labelled "bot", for the plumbing only. Settings will not be
changed after it.
  Done 2026-12-16 (prototype/twibot22.py check; log results/twibot22_check_log.txt), passed:
    renumbering gives exactly the follow graph among humans; the reference has all 26 (model, method) entries, 54 cells each;
    with no bots every HRL is 0 and nothing is captured; the full pipeline runs end to end in 2 minutes.
  With random labels the "bots" are ordinary nodes, so the loss is almost all capture (about the 14% bot share) and the
    tau values (0.13 IC, 0.62 WC) mean nothing. The TrustRank fallback and the IC p warning both fired, as expected on a
    1,005-node graph.
  Still to write before the run: the converter from TwiBot-22's files to the edges/labels format, and the test-split
    rerun. The verdict code itself does not change. (Bot-removal baseline: written and checked, see above.)
  Done 2026-12-18: prototype/twibot22_convert.py (log results/twibot22_convert_log.txt, facts also in
    data/TwiBot-22/converted/facts.txt). The test-split rerun needs no new code: labels_test.txt lists only test users and
    twibot22.py's load keeps only edges among listed users. Smoke-tested on the first 3M edge lines before the full run.

CONFIRM checks and recorded facts (2026-12-18, from the downloaded files, before any run)
  Users: 1,000,000 labelled, 139,943 bots (14.0%). CONFIRMED.
  Relations: 14 types. CONFIRMED. Follow relations: "following" 2,626,979 and "followers" 1,116,655 lines. "followed"
    (493,556) is list -> user (all sources start with "l"), not a follow between users, so it is left out.
  "followers" is not "following" reversed: only 31,731 edges are in both, it adds 1,084,924, so both are kept (as planned).
  Direction check: of the 9,936 users with "following" edges, 98.6% have out-degree <= following_count in user.json
    (7.7% equal, median ratio 0.53): edges are a partial crawl of the following lists, direction consistent.
  Follow graph: 3,711,903 edges after dedup, no self-links, no edge with an unlabelled end.
    693,761 users have at least one follow edge (bots among them 11.7%); the other 306,239 labelled users are isolated.
    Largest WCC 693,759 users. Degree median 2, 35.6% of non-isolated users have degree 1: the graph is a crawl around
    about 10,000 users whose lists were fetched, not a dense social graph.
  Edges touching a bot: 14.3% (bot follows human 9.4%, human follows bot 4.1%, bot-bot 0.7%).
    Bots are 8.7% of users with degree >= 50, 3.4% of the top 1,000 by degree.
  Clean graph G: 860,057 humans, 3,181,851 edges, largest WCC 589,924.
  Verified: 95,398 humans, 0 bots. TrustRank verified set (verified humans who follow someone in G): 20,660, so no
    fallback. (The converter first printed 1,404 because it counted only "following" edges; twibot22.py's trust_lists,
    which the run uses, counts all follow edges.)
    No verified account is labelled bot, so verification may have informed the labels; TrustRank's seeds are then
    guaranteed human, which flatters it slightly. Reported beside its result.
  Splits: train 700,000 (7.8% bots), val 200,000 (28.0%), test 100,000 (29.4%). Test graph: 155,689 edges among the
    100,000 test users. NOT CONFIRMED from the files: whether the test split carries the most reliable labels (needs
    the TwiBot-22 paper). The bot shares differ by split, so the split is not a random draw.
  Checked in the paper (arXiv 2206.04564 v6, HTML, 2026-12-18):
    Labels: weak supervision for all users (8 labelling functions plus 7 models, aggregated with Snorkel and an MLP),
      checked against 1,000 randomly chosen users labelled by 5 experts: 90.5% accuracy on the expert test portion (S3.2).
    Splits: "We create a 7:2:1 random split" (S4.1). Nothing says the test split has better labels. NOT CONFIRMED:
      the test split does not carry the most reliable labels, and the released files contradict "random" (bot share
      7.8% / 28.0% / 29.4%).
    Consequence (decided 2026-12-18, before any run): the test-split rerun is kept but no longer reads as a label-noise
      check. It is reported as a check on a subgraph with about twice the bot share, still outside the verdict.
    Verification: "verified" is an input to one labelling function (S3.2), which fits 0 verified bots. The note on
      TrustRank above stands.
    Follow graph: diversity-aware BFS from @NeurIPSConf, up to 1,000 followers and 1,000 followees fetched per expanded
      user (S3.1, appendix A.2 as summarised). Consistent with the crawl structure recorded above.

Run settings (2026-12-18, from timing alone, before any run): on the full graph, deterministic seeds 25 s per graph,
  betweenness 34 s, greedy 9 s per seed set (far under the 6 h limit, so greedy is kept), WC 0.04 s and LT 0.05 s per
  simulation of one set. So the targets are used: 5 repetitions, 200 simulations. The same for the test-split rerun and
  the bot-removal run. Commands, from the project folder:
    python -I prototype/twibot22.py run data/TwiBot-22/converted/edges.txt data/TwiBot-22/converted/labels.txt results/twibot22.csv 5 200
    python -I prototype/twibot22.py run data/TwiBot-22/converted/edges.txt data/TwiBot-22/converted/labels_test.txt results/twibot22_test.csv 5 200
    python -I prototype/twibot22_removal.py run data/TwiBot-22/converted/edges.txt data/TwiBot-22/converted/labels.txt results/twibot22_removal.csv 5 200

Fixed before the run: (sha256 of code and of the rules above, added after the CONFIRM checks and the code check)
  rules (this file up to the line above)  d925cd7ad74b78728208459d56fa60315f1c8ca7102353b553c71394943904aa
  prototype/twibot22.py              4fc3514d63f298f192214a181d5ea4625c2808c9f8cb6cca916aff19a7a932c8
  prototype/twibot22_removal.py      1d72f06a632b09a5043d8c1b1b070cadac0cec762868df2005f2769d9d131071
  prototype/twibot22_convert.py      7c79c4179ef6a2124324523381e3411a1857da7bee9ad103456f04c0f269691c
  prototype/higgs.py                 2a7355888aafe8b26b6597b96d8172bcc62b589fa4ede57b099941f120b02e66
  prototype/hrl.py                   02cc3a46a072731b97918e67aa9e5bfbba877f39eba523af5b277ecb95a25328
  prototype/lt.py                    a1c695adc38be3713f40ab897839366b304aaea768cf422a6624aaaa15ef0183
  prototype/baselines.py             953cbc222f736822d618eb0cb0dcbaf7cbf1418782765ac90c5229159a857a02
  prototype/adaptive.py              0a4b127a351effb68e018a26a05837a084d77124155a4c2d4f69be104258ee91
  prototype/removal.py               6b7a5b682fcdd2c93f42c32b5f8eeedc3d254a22d2199d229c3d9d67cf8fe12d
  prototype/removal_hard.py          deac36636bccb4e26b346680624c1a67e62a686689f1bd536f20b5736e1d263a
  prototype/followback.py            845e8d0228b68f67b2fc49ca68939ce31dbe41e00be2913abad26b3857ef4c52
  prototype/targeted.py              2ff27f0c906d40d25dee70646a672fc54202b7c365b4342b417d3f260a74b14d
  prototype/signals.py               25b8a5f8d8d5105e328236c18ef008672f3250f19754aaec6eeea52eb7e41a5e
  prototype/sparse_signals.py        d663aa7ecaa4e2aea569dda27500a1d323d01d0a58f974df1f06865ca7076aed
  prototype/variants.py              15af119978de46b1f2c1507437b44a3b74a9ba2391d050034a262577820d294f

Results (2026-12-18; logs results/twibot22_log.txt, twibot22_test_log.txt, twibot22_removal_log.txt; 5 reps, 200 sims)
  VERDICT: DISAGREES.
    IC (p = 0.01; best clean reach only 0.14% of humans): 2 methods with HRL >= 2%, so IC is not informative.
    WC: 8 informative methods, tau-b 0.10 (95% bootstrap -0.03 to 0.15). Exactly one model informative, tau <= 0.6.
  Not the expected outcome: the plan expected INCONCLUSIVE or AGREES IN PART.
  What drives it (description, not part of the verdict):
    Betweenness loses most (IC 14.7%, WC 13.5%, 9% capture) but gains in the synthetic reference (-2.0, -2.4).
    Many HRLs are strongly negative (trusted followers -14.1 IC, trusted PageRank -13.1 IC / -9.7 WC, LeaderRank -10.3 IC):
      seeds chosen with the bots present reach more humans than seeds chosen without them. On this crawl, bot edges carry
      information about which humans matter, so "clean" is not an upper bound. This is new compared with the synthetic runs.
    Capture is small (0-9%), smaller than the 7-17% of human-mimicking synthetic bots.
  Case study: trust weighting does not protect (WC: trusted PageRank -9.7% vs PageRank 2.3%, but clean reach 45% of best;
    trusted followers -0.9% vs degree 2.4%, clean 67% of best). It fails the clean-reach condition, not the loss condition.
  Test-split rerun (outside the verdict; 29.4% bots, no verified accounts, TrustRank on the random 1%): DISAGREES too,
    IC tau 0.00 (12 informative), WC tau 0.23 (13 informative, bootstrap 0.13 to 0.38).
  Bot removal: PageRank, LeaderRank, BR-SDC: WORKS TODAY with random misses, NOT ENOUGH with hidden-bot misses (as expected).
    TrustRank WORKS TODAY with both. k-shell NOT ENOUGH with both. degree, SDC, trusted followers, trusted PageRank:
    NOTHING TO PROTECT. The synthetic claim "removal clearly helps only trusted PageRank" does not carry over:
    on real bots trusted PageRank has nothing to protect.

# Hiding-attacker test: rules written before any run (2026-12-14)

Question: does trust-weighted PageRank (TPR) still protect seed choice when concentrated attackers adapt?
Nothing in TPR is changed or tuned. Graphs: soc-Epinions1, Slashdot, ego-Twitter. k = 50, 5 reps, 200 simulations,
IC p = 0.01 and weighted cascade. 10% bots boosting 5, 20 or 100 random genuine accounts (same accounts for each attack).

Attacks
  farm, ring      controls, as before
  +pop10          each bot also follows 10 popular accounts (never returned)
  +back10         each bot also follows 10 ordinary active accounts, 30% of which follow back
  vouch6, vouch20 formula-aware: each bot has 6 or 20 mutual follows with random other bots (little overlap, so
                  reciprocity, redundancy and farm signals should all look normal) and follows 1 boosted account
  vouch6 also at 1%, 2% and 5% bots with 5 boosted accounts

Rules
  An attack BREAKS TPR if TPR's mean loss is at least 2% in any cell, on any graph or diffusion model.
  Otherwise TPR HOLDS against it. Seed slots taken by bots are reported as well.
Expectation, stated now: TPR holds against +pop10; vouch6 probably breaks it when 5 accounts are boosted.

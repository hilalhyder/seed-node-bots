# How robust is seed-node detection to social bots?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25392950.svg)](https://doi.org/10.5281/zenodo.25392950)

Archived on Zenodo: version used in the paper (v1.0) [10.5281/zenodo.25392950](https://doi.org/10.5281/zenodo.25392950); all versions [10.5281/zenodo.25392949](https://doi.org/10.5281/zenodo.25392949).

Code, pre-specified test plans, results and figure scripts for the paper
*How Robust Is Seed-Node Detection to Social Bots? A Benchmark with Adaptive Attacks and Real Bot Labels*.

The benchmark injects synthetic bots with standard and adaptive behaviours into public directed graphs, chooses seeds
with 13 methods on the contaminated graph, and measures **human-reach loss**: the spread among genuine users lost
because seeds were chosen with bots present. Both seed sets are spread on the clean graph, so the loss reflects worse
seed choice only. The synthetic results are then compared with real labelled bots from TwiBot-22.

## Contents

```
prototype/          experiment code (one script per experiment; each docstring gives its command line)
paper/              scripts for the paper's figures and tables, and the figures as PDF
  figures.py        Figs. 2-5             -> paper/figs/*.pdf
  tables.py         Tables 1, 3 and 5
  stats.py          uncertainty analysis in Section 5.2
  revision_analysis.py  verdicts of the seed-budget and fairer-reference tests
results/            every result file, run log and plan file
  *_plan.md         the plan of each experiment, written before it was run (rules, predictions, hashes, results)
  *.csv             per-repetition results
  *_log.txt         run logs
  *.partial.pkl     saved seed sets of the SNAP runs (read by prototype/lt.py); Python pickles, load only these
  literature/       record of the literature search (queries, counts, the 831 records without abstracts)
data/               no data; get_data.py downloads the public graphs, README.md explains TwiBot-22 access
verify_hashes.py    checks the SHA-256 hashes recorded in the plan files
```

## Setup

Python 3.12 or later with the packages in `requirements.txt` (the paper used Python 3.15.2, NumPy 2.5.4,
SciPy 1.18.1 and Matplotlib 3.11.2):

```
pip install -r requirements.txt
python data/get_data.py
```

All commands are run from the repository root. Most experiment scripts are meant to be run with `python -I`.

## Reproducing the paper

Figures and tables come from the result files already in `results/`, so they need no simulation and no data:

```
python paper/figures.py                  # Figs. 2-5 (Fig. 1 is a diagram drawn in the manuscript)
python paper/tables.py budget            # Table 3
python paper/tables.py twibot            # Table 5
python paper/tables.py graphs            # Table 1 (needs data/)
python paper/stats.py                    # uncertainty figures in Section 5.2
python paper/revision_analysis.py        # verdicts recorded in kbudget_test_plan.md and twibot22_reference_plan.md
```

To rerun an experiment, use the script and settings named in its plan file. The general form is

```
python -I prototype/<script>.py <edge list> results/<name>_<graph>.csv 5 200      # 5 repetitions, 200 simulations
```

| Experiment | Plan | Script | Results | Paper |
|---|---|---|---|---|
| Pilot: concentration and contamination | `tpr_pilot_plan.md` | `higgs.py run` | `tpr_grid_*.csv`, `tpr_slashdot.csv` | Fig. 2 |
| Trust layer on Slashdot | `slashdot_test_plan.md` | `higgs.py run` | `tpr_slashdot.csv` | Table 4 |
| Scale test, Higgs-Twitter | `higgs_test_plan.md` | `higgs.py run` | `hrl_higgs.csv` | Sec. 5.1, Table 4 |
| Standard bots, detection | -- | `hrl.py`, `sparse_signals.py`, `variants.py` | `hrl_*.csv`, `tpr_hrl_*.csv`, `variants_*.csv` | Sec. 5.1, Table 4 |
| Adaptive attacks | `adaptive_test_plan.md` | `adaptive.py` | `adaptive_*.csv` | Fig. 3, Sec. 6 |
| Remaining baselines | `baselines_test_plan.md` | `baselines.py` | `baselines_*.csv` | Fig. 3 |
| Attacks built for k-shell, LeaderRank, TrustRank | `targeted_test_plan.md` | `targeted.py` | `targeted_*.csv` | Fig. 3 |
| Published follow-back rates | `followback_test_plan.md` | `followback.py` | `followback_*.csv` | Fig. 3 |
| Betweenness | `betweenness_test_plan.md` | `between.py` | `betweenness_*.csv` | Fig. 3 |
| Linear Threshold check | `lt_test_plan.md` | `lt.py`, `lt_ref.py`, `lt_verdict.py` | `lt_*.csv`, `lt_verdict.txt` | Sec. 5.3 |
| Bot removal | `removal_test_plan.md`, `removal_hard_test_plan.md`, `removal_random_test_plan.md` | `removal.py`, `removal_hard.py`, `removal_random.py` | `removal*_*.csv` | Fig. 4 |
| Seed budget k = 10, 50, 200 | `kbudget_test_plan.md` | `revision.py kbudget` | `kbudget_*.csv` | Table 3 |
| TwiBot-22 | `twibot22_test_plan.md` | `twibot22_convert.py`, `twibot22.py`, `twibot22_removal.py` | `twibot22*.csv` | Fig. 5, Table 5 |
| Fairer TwiBot-22 references | `twibot22_reference_plan.md` | `revision.py calibrate`, `revision.py reference` | `reference_*.csv`, `twibot22_calibration.npz` | Table 5 |

The TwiBot-22 experiments need the dataset from its authors (see `data/README.md`); their result files are included.

## Pre-specified plans

Before each experiment, its attacks, verdict rules and predictions were written to the plan file in `results/`, and for
11 of the 15 experiments the plan and the code were fixed by SHA-256 hashes before the run. Results, including wrong
predictions, were appended afterwards. These records were kept by the authors, not by an independent registry, so the
paper calls the tests pre-specified rather than pre-registered. Anyone can check that the code here is the code that
was hashed:

```
python verify_hashes.py
```

This reports 94 recorded hashes, all matching. A plan that hashed itself matches through the part of the file written
before the run; the script prints where that part ends.

## Licence

Code: MIT (`LICENSE`). Results, plan files and figures: CC BY 4.0 (`LICENSE-results.md`). The SNAP graphs and
TwiBot-22 keep their own terms and are not redistributed.

## Citation

See `CITATION.cff`. The paper reference will be added on publication.

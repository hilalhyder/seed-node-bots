# Data

No data files are distributed in this repository.

## Public graphs (SNAP)

```
python data/get_data.py            # all five graphs
python data/get_data.py --skip-higgs
```

The script downloads the graphs from the Stanford Large Network Dataset Collection and checks each file against the
SHA-256 of the copy used in the paper:

| Graph | Path | Source |
|---|---|---|
| email-Eu-core | `data/email-Eu-core/email-Eu-core.txt` | https://snap.stanford.edu/data/email-Eu-core.html |
| soc-Epinions1 | `data/soc-Epinions1/soc-Epinions1.txt` | https://snap.stanford.edu/data/soc-Epinions1.html |
| Slashdot | `data/soc-Slashdot0902/soc-Slashdot0902.txt` | https://snap.stanford.edu/data/soc-Slashdot0902.html |
| ego-Twitter | `data/ego-Twitter/twitter_combined.txt` | https://snap.stanford.edu/data/ego-Twitter.html |
| Higgs-Twitter | `data/higgs-twitter/higgs-social_network.edgelist` | https://snap.stanford.edu/data/higgs-twitter.html |

The loaders drop self-loops and duplicate edges; Table 1 of the paper reports the graphs after that step
(`python paper/tables.py graphs`).

## TwiBot-22

TwiBot-22 (Feng et al., NeurIPS Datasets and Benchmarks 2022) is available from its authors on request; see
https://github.com/LuoUndergradXJTU/TwiBot-22. It is not redistributed here. After access is granted, place
its files (`edge.csv`, `label.csv`, `split.csv`, `user.json`) in `data/TwiBot-22/` and run

```
python -I prototype/twibot22_convert.py data/TwiBot-22 data/TwiBot-22/converted
```

which writes `data/TwiBot-22/converted/` (follow edges from the `following` relation and the reversed `followers`
relation, labels, and the test-split labels). The conversion log in `results/twibot22_convert_log.txt` has the user
identifiers of its spot checks redacted.

`results/twibot22_calibration.npz` holds only aggregate statistics measured on the converted graph (bot share, edge
densities, and the in- and out-degree of each bot, without identifiers). It lets the calibrated synthetic reference be
rerun without TwiBot-22 itself.

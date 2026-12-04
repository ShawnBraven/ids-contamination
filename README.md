# What Contaminated Training Data Does to Unsupervised Intrusion Detection

**CS 572 project** · Joshua Lerin Zacharia & Aditya Mehta · Northern Arizona University (SICCS)

## The idea in one paragraph

An unsupervised intrusion detector learns what "normal" network traffic looks
like and raises an alarm for anything that doesn't fit. The catch is that it
has to learn from traffic nobody has labelled, so if some attacks are already
hiding in that training data, the detector may learn them as normal too. We
call this *contamination*. This project asks a simple question: **how much
hidden attack traffic can a detector tolerate before it stops working, and
which detectors cope best?** We answer it with a controlled experiment in which
the amount of contamination is the only thing we change.

## What we found

1. **Every detector gets worse, and the popular ones break first.** LOF loses a
   quarter of its accuracy when just 0.25% of its training data is attacks
   (about 500 flows out of 200,000). The autoencoder loses 31–42% at 1%.
2. **The "best" detector on clean data is the wrong choice in practice.** On
   three of our four datasets, the detector that wins on clean data loses once
   attacks are hidden in training. Simple per-feature detectors (ECOD, HBOS)
   and Isolation Forest hold up best. This reversal is statistically significant
   (paired t-tests, Holm-corrected, p < 0.001).
3. **Why it happens: masking.** When we hide one attack type at a time, that
   type, and mostly only that type, becomes hard to detect. Once a detector has
   seen enough copies of an attack, it treats it as normal. This holds on the
   three CIC datasets; on UNSW-NB15 the effect is weaker and less specific.
4. **It's not really overfitting.** Making a model fit its training data more
   tightly improves its clean score but buys nothing under contamination. Only
   LOF and One-Class SVM actually memorise individual flows; the others learn
   the whole attack type as normal.
5. **How you set the alarm threshold matters.** A simple "top 1% of scores"
   rule keeps false alarms at 0.2–1.5% in every setting. A popular outlier
   rule (median + 3·MAD) swings from 0% to 31%.

The full write-up, with every number, is in [`results/RESULTS.md`](results/RESULTS.md).

## What's in this repository

| What | Where |
|---|---|
| **Paper** (IEEE format, PDF + LaTeX source) | [`paper/main.pdf`](paper/main.pdf) |
| **Final presentation** (15 minutes) | [`deck/Final_Presentation_Mehta_Zacharia.pptx`](deck/Final_Presentation_Mehta_Zacharia.pptx) |
| **Presentation script** | [`deck/Presentation_Script_Final_Mehta_Zacharia.docx`](deck/Presentation_Script_Final_Mehta_Zacharia.docx) |
| **All results**, explained | [`results/RESULTS.md`](results/RESULTS.md) |
| **How we cleaned the data** (step by step, with row counts) | [`results/tables/features_and_cleaning.xlsx`](results/tables/features_and_cleaning.xlsx) |
| Code | `src/idsbench/` (the library) and `scripts/` (what you run) |
| Every experimental setting | [`configs/default.yaml`](configs/default.yaml) |

Our earlier progress-update decks are in `deck/` too, for the record.

## The experiment at a glance

- **Seven detectors** from five families, so the conclusions aren't about one
  type of model:
  - *Reconstruction:* an autoencoder (a small neural network that flags what it can't rebuild well).
  - *Density:* LOF (judges a point by how crowded its neighbourhood is).
  - *Boundary:* One-Class SVM (draws a boundary around normal data).
  - *Clustering:* k-means distance (distance to the nearest cluster centre).
  - *Isolation:* Isolation Forest (how quickly random splits isolate a point).
  - *Per-feature:* HBOS and ECOD (score each measurement separately, then combine).
- **Four public datasets:** CIC-IDS2017, its corrected release, UNSW-NB15 (from a
  different lab), and the corrected CSE-CIC-IDS2018.
- **Eight contamination levels**, from 0% to 10% (0, 0.1, 0.25, 0.5, 1, 2, 5, 10%).
- **Five repeats** (random seeds) of every setting, so we can tell real effects from noise.
- **3,924 training runs** in total: 1,156 in the main experiment, 1,560 for the
  overfitting tests and 1,208 for the "why does it fail" tests.

Three design choices keep the comparison fair:

- **No leakage between training and testing.** Network attacks come in bursts,
  so a random split would put near-identical flows on both sides and inflate
  every score. Instead we cut each day into 5-minute blocks and send whole
  blocks to either training (70%) or testing (30%).
- **Only the amount of contamination changes.** The training sets are *nested*:
  the attacks in the 1% set are also in the 2% set, and the normal traffic is
  the same. So any difference between levels is caused by the extra attacks
  and nothing else.
- **No peeking at labels.** A real user of an unsupervised detector has no
  labels, so we never tune any setting on them. Each detector uses one setting
  fixed in advance.

The main score is **PR-AUC**: a number from 0 to 1 for how well a detector
ranks attacks above normal traffic. Higher is better, and random guessing
scores the share of attacks in the test set.

## Getting the data

The datasets belong to their authors, so they aren't included here (they're
22 GB anyway). Download each one and put it where the table says:

| Dataset | Where to get it | Put it here |
|---|---|---|
| CIC-IDS2017 | https://www.unb.ca/cic/datasets/ids-2017.html (free registration) — use `GeneratedLabelledFlows.zip` | `data/raw/original_cicids2017/extracted/` |
| CIC-IDS2017, corrected | https://intrusion-detection.distrinet-research.be/WTMC2021/ — `dataset.zip` | `data/raw/corrected_wtmc2021/extracted/` |
| UNSW-NB15 | https://research.unsw.edu.au/projects/unsw-nb15-dataset — the four `UNSW-NB15_*.csv` files and `NUSW-NB15_features.csv` | `data/raw/unsw_nb15/extracted/` |
| CSE-CIC-IDS2018, corrected | Released by Liu, Engelen et al. with their CNS 2022 paper (labelling code: https://github.com/GintsEngelen/CNS2022_Code) — `CSECICIDS2018_improved.zip` | `data/raw/cse_cic_ids2018_improved/` |

Use `GeneratedLabelledFlows.zip` for CIC-IDS2017, not `MachineLearningCSV.zip`:
only the first one keeps the timestamps we need for the time-based split.

To check you have exactly the files we used, compare MD5 checksums:
CIC-IDS2017 `5ca3f8f69e3514950681615824149973`, corrected CIC-IDS2017
`766f9edc5eeb392b24e97d589f971d0a`, CSE-CIC-IDS2018
`999a56752978a7a87d3faabdaf66e75f`; UNSW-NB15 `_1` `560dcc5981b3f6ab98027a16b053c9c1`,
`_2` `59215357fbed7c76efc6a404a8607688`, `_3` `75e8567341edb760a23f803b920b69d4`,
`_4` `f55875cab7f037fdad40b5b737e7db5e`.

## Running it yourself

You need Python 3.12. A GPU helps the autoencoder but isn't required. Node 22
is only needed if you want to rebuild the slide deck.

```bash
# 1. Set up
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests -q          # quick sanity checks on the pipeline

# 2. Clean the data and make the train/test split
.venv/bin/python scripts/prepare.py

# 3. Run the experiments (each one can be stopped and resumed)
.venv/bin/python scripts/run_experiments.py  # main experiment
.venv/bin/python scripts/run_overfit.py      # overfitting tests
bash scripts/run_ablations_all.sh            # "why does it fail" tests

# 4. Turn the results into tables and figures
.venv/bin/python scripts/analyze.py
.venv/bin/python scripts/analyze_overfit.py
.venv/bin/python scripts/paper_figures.py
```

A few things worth knowing:

- **Everything is resumable.** Each finished run is saved as one line in a file
  under `results/`. If you stop a script and start it again, it skips what's
  already done.
- **It takes a while.** On our laptop (16-core CPU, RTX 3070) the full set took
  roughly 12–13 hours, mostly spent scoring large test sets.
- **To rebuild the paper:** `cd paper && pdflatex main && bibtex main && pdflatex main && pdflatex main`
  (you need the IEEE LaTeX class; on Ubuntu it's in `texlive-publishers`).
- **To rebuild the slides and script:** run `scripts/deck_data.py` and
  `deck/fill_overfit_text.py`, then `npm install` and
  `node build_deck_final.js && node build_script_final.js` inside `deck/`.
  Every number on the slides comes from the results files; none is typed in by hand.

## How the code is organised

```
configs/default.yaml   every experimental setting in one place
src/idsbench/          the library: loading, splitting, contamination, detectors, metrics
scripts/               the steps you run (prepare → run → analyse → figures)
tests/                 checks that the pipeline behaves (no leakage, nesting, score direction)
results/               raw run records, tables, figures and RESULTS.md
paper/                 the paper: LaTeX source, figures, tables and the PDF
deck/                  the slides and script, and the code that builds them
```

## Limitations

All four datasets come from lab testbeds rather than a live network, each
detector uses one fixed setting in the main experiment, and our CSE-CIC-IDS2018
data is a sample dominated by a single attack (DoS Hulk). The paper discusses
these in detail.

## License and citation

The code is under the MIT license (see `LICENSE`). The datasets belong to their
authors; please cite their papers (listed in our paper) if you use them.

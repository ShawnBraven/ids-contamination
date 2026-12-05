# Results: Weeks 1–5, plus round 2

Main grid (first section): two dataset versions × 4 contamination levels × 3 detectors × 5 seeds = 120
runs. Every run is scored on one fixed, leakage-checked test set per dataset
(original: 688,253 flows, 18.7% attack; corrected: 551,989 flows, 18.0%).
Numbers are mean ± SD over seeds. Δ is the paired change from 0% on the same
seed, with a 95% t-interval (`tables/paired_deltas.csv`).

## Round 2: the professor's review (all four datasets)

Three requests: more detectors, a finer contamination grid, and a test of
whether the autoencoder, Isolation Forest and the other detectors overfit.
1,120 main-grid runs (7 detectors × 8 levels × 5 seeds × 4 datasets), plus the
overfitting tests below. The
round-1 training sets are reproduced byte-for-byte: new levels were appended
to the builder, and round-1 runs re-score identically (`tests/test_pipeline.py`).
The sections after this one are the round-1 write-up and remain correct for
the three original detectors.

### New detectors

| Detector | Family | Setting (fixed in advance) |
|---|---|---|
| k-means distance | clustering | distance to nearest of 20 centroids |
| One-Class SVM | kernel boundary | RBF, nu 0.1, gamma "scale", 20k-flow fit subsample |
| ECOD | per-feature tails | CDFs from training only (inductive), add-one smoothing |
| HBOS | per-feature histograms | 10 bins (PyOD) |

### Finer grid: where the collapse starts

PR-AUC, CIC-IDS2017 original, mean of 5 seeds (all datasets: `figures/pr_auc.png`,
`tables/summary_mean.csv`):

| | 0% | 0.1% | 0.25% | 0.5% | 1% | 2% | 5% | 10% |
|---|---|---|---|---|---|---|---|---|
| Autoencoder | **0.901** | 0.852 | 0.758 | 0.672 | 0.543 | 0.433 | 0.323 | 0.258 |
| LOF | 0.773 | 0.755 | 0.584 | 0.362 | 0.229 | 0.271 | 0.253 | 0.232 |
| One-Class SVM | 0.702 | 0.690 | 0.664 | 0.628 | 0.562 | 0.464 | 0.305 | 0.268 |
| k-means | 0.694 | 0.686 | 0.685 | 0.677 | 0.656 | 0.607 | 0.426 | 0.262 |
| ECOD | 0.671 | 0.644 | 0.627 | 0.610 | 0.587 | 0.557 | 0.500 | **0.439** |
| HBOS | 0.588 | 0.584 | 0.580 | 0.572 | 0.559 | 0.534 | 0.450 | 0.354 |
| Isolation Forest | 0.511 | 0.519 | 0.535 | 0.528 | 0.509 | 0.503 | 0.439 | 0.342 |

- **The onset is far below 1%.** LOF loses a quarter of its PR-AUC at 0.25%
  (≈ 500 attack flows in 200k; ≈ 50 in its 20k fit sample) and is at chance by
  0.5–1%. The autoencoder loses 0.14 at 0.25%. The same holds on the
  corrected and 2018 data; on UNSW the onset is later (≈ 0.5%).
- **Three shapes of decline:** sharp and early (LOF, autoencoder), steady
  (One-Class SVM), flat until 2% then steep (k-means), and gradual throughout
  (ECOD, HBOS, Isolation Forest).
- **Every detector degrades on every dataset by 10%** (share of clean PR-AUC
  lost: 24–76% on CIC-17 and UNSW), with one exception below.

### The ranking, with seven detectors

| Dataset | Best on clean data | Best at 10% |
|---|---|---|
| CIC-IDS2017 | Autoencoder 0.90 | **ECOD 0.44** (IF 0.34) |
| CIC-IDS2017 corrected | LOF 0.76 | **HBOS 0.29** (IF 0.26) |
| UNSW-NB15 | Autoencoder 0.52 | **ECOD 0.29** (HBOS 0.29, IF 0.27) |
| CSE-CIC-IDS2018 | LOF 0.82 | LOF 0.29 (all below chance, 0.34) |

- **The flip replicates, and the robust end is now the per-feature
  detectors.** ECOD and HBOS score each feature separately, so a dense
  injected cluster in many dimensions shifts each one-dimensional tail only a
  little. Isolation Forest's random axis-aligned splits are a related idea.
- **Detectors that model the joint shape of the data** (LOF, autoencoder,
  One-Class SVM, k-means) are the best on clean data and lose 49–76% by 10%.

**CSE-CIC-IDS2018: ECOD and One-Class SVM are inverted even on clean data**
(ROC-AUC 0.13 and 0.14; PR-AUC 0.21 against chance 0.34). The test attacks
are 91.5% DoS Hulk, whose flows sit in the dense middle of every feature's
benign range, so a tail- or boundary-based detector scores them as *more*
normal than benign. That is a property of this sample's attack mix, not of
contamination: the scores barely move between 0% and 10%.

<!-- overfit:start (written by deck/fill_overfit_text.py; do not edit by hand) -->
### Overfitting

The review asked whether the autoencoder, Isolation Forest and the other
detectors overfit. Each detector's capacity knob was swept from underfit to
overfit (`scripts/run_overfit.py`): autoencoder training length (10, 50, 200
epochs with early stopping off, plus the early-stopped default), Isolation
Forest flows per tree (64–16,384), LOF k (100 → 5), k-means clusters
(5–500), One-Class SVM kernel gamma (0.1× to 100× the default) and HBOS bins
(5–200); ECOD has no knob. Contamination 0, 1 and 10%; 4 datasets ×
5 complete seeds (only seeds finished for every detector, setting and
level are used, so every comparison is paired). Tables:
`tables/overfit.csv`, `tables/overfit_summary.csv`; figure
`figures/overfit_original.png`.

Two direct measures, each comparing flows the model was fitted on with unseen
flows from the same dev blocks (so time-period shift cannot leak in):
**gap** = ROC-AUC separating unseen from seen benign flows by the model's own
score (0.5 = no overfitting); **memorisation** = ROC-AUC of unseen minus seen
attack flows of the same injected type (0 = none; > 0 = the exact flows it saw
score more normal).

Main-grid setting → most overfit setting, mean over datasets:

| Detector | Most overfit | PR-AUC clean | PR-AUC at 10% | Gap (clean) | Memorisation at 10% |
|---|---|---|---|---|---|
| autoencoder | e200 | 0.73 → 0.77 | 0.23 → 0.23 | 0.50 → 0.50 | +0.00 → +0.00 |
| Isolation Forest | ms16384 | 0.43 → 0.61 | 0.27 → 0.24 | 0.50 → 0.50 | +0.00 → +0.00 |
| LOF | k5 | 0.64 → 0.64 | 0.19 → 0.18 | 0.53 → 0.60 | +0.03 → +0.09 |
| k-means | c500 | 0.57 → 0.77 | 0.23 → 0.19 | 0.50 → 0.50 | +0.00 → +0.00 |
| One-Class SVM | g100 | 0.49 → 0.80 | 0.20 → 0.18 | 0.50 → 0.59 | -0.00 → +0.12 |
| HBOS | b200 | 0.46 → 0.56 | 0.29 → 0.28 | 0.50 → 0.50 | -0.00 → -0.00 |
| ECOD | default | 0.44 → 0.44 | 0.30 → 0.30 | 0.50 → 0.50 | -0.00 → -0.00 |

- **Overfitting raises clean scores, not contaminated ones.** One-Class SVM +0.31; k-means +0.21; Isolation Forest +0.18; HBOS +0.10 PR-AUC
  on clean data; at 10% the same settings give One-Class SVM -0.02; k-means -0.03; Isolation Forest -0.03; HBOS -0.01.
- **Only LOF and One-Class SVM memorise** the attack flows they were trained on,
  most strongly at high capacity. The other five stay within ±0.01 at
  every setting and level.
- **So for most detectors the contamination damage is generalisation, not
  overfitting:** the injected attack type itself is learned as normal, and
  unseen attacks of that type are missed just as much as the seen ones.
- LOF scores a training point with that point among its own neighbours, so
  part of its gap and memorisation is that self-match. It is reported, not
  corrected: a deployed LOF scores a repeated flow the same way.
<!-- overfit:end -->

### Preliminary capacity tests (superseded by "Overfitting" below)

Before the review's term was clarified as "overfitting", it was heard as
"overfeeding" and tested as "giving a model more to learn from", three ways (`scripts/run_overfeed.py`,
`figures/overfeeding.png`, `tables/overfeeding.csv`; 0%, 1% and 10%
contamination, 3 seeds):

- **size:** training-set size 25k–400k, autoencoder and Isolation Forest.
- **epochs:** autoencoder trained exactly 10, 50 or 200 epochs, early stopping
  off, last weights kept. Baseline: the early-stopped main-grid model.
- **samples:** Isolation Forest max_samples 64–16,384 flows per tree.

**Result: feeding a model more raises its clean score, and contamination takes
exactly that gain away.** At 10% every setting lands on nearly the same floor.

| PR-AUC, CIC-IDS2017 | 0% | 1% | 10% |
|---|---|---|---|
| IF, 64 flows per tree | 0.46 | 0.51 | **0.38** |
| IF, 256 (default) | 0.50 | 0.51 | 0.35 |
| IF, 16,384 | **0.78** | **0.59** | 0.31 |
| AE, 10 epochs | 0.88 | **0.63** | 0.27 |
| AE, early stopping | 0.89 | 0.54 | 0.27 |
| AE, 200 epochs | **0.90** | 0.53 | 0.28 |
| AE, 25k flows | 0.90 | **0.63** | 0.26 |
| AE, 400k flows | **0.91** | 0.56 | 0.27 |

- **Isolation Forest, flows per tree:** the clearest effect, on all four
  datasets. Clean PR-AUC rises with tree size (original 0.46 → 0.78), but the
  10% score does not (0.38 → 0.31), so the loss to contamination grows from
  0.07 to 0.47. The smallest trees are best at 10% on CIC-17, corrected and
  UNSW: a 64-flow sample rarely contains enough of one attack type to learn it.
- **Autoencoder, training length and data size:** longer training and more
  data raise the clean score on three datasets (corrected: 0.62 at 10 epochs,
  0.75 at 200), and the 10% score stays at 0.14–0.28 whatever the setting.
  At 1% the direction is mixed: on CIC-17 the lightly fed models are better
  (0.63 vs 0.53–0.56); on the corrected data the opposite (0.34 at 10 epochs,
  0.45 at 200).
- **Isolation Forest, data size:** no effect, as expected, because each tree
  still samples only 256 flows.

So "overfed" models look better on a clean benchmark and are no better, and
sometimes worse, on realistically contaminated data. Clean-data model
selection rewards exactly the settings contamination punishes.

### Round-2 limitations

- New detectors use one fixed setting each; k (k-means), nu/gamma (One-Class
  SVM) and the bin count (HBOS) were not varied.
- The preliminary capacity tests use 3 seeds; the overfitting tests below
  supersede them.

## RQ1: how does performance change as contamination rises?

It falls for every detector on both datasets, and every Δ at 5% and 10% is
significant. How fast it falls is the finding.

| PR-AUC | 0% | 1% | 5% | 10% |
|---|---|---|---|---|
| Autoencoder, original | **0.901 ± 0.011** | 0.543 ± 0.016 | 0.323 ± 0.020 | 0.258 ± 0.019 |
| LOF, original | 0.773 ± 0.010 | 0.229 ± 0.016 | 0.253 ± 0.013 | 0.232 ± 0.012 |
| Isolation Forest, original | 0.511 ± 0.030 | 0.509 ± 0.019 | 0.439 ± 0.029 | **0.342 ± 0.021** |
| Autoencoder, corrected | 0.686 ± 0.031 | 0.395 ± 0.019 | 0.267 ± 0.004 | 0.231 ± 0.010 |
| LOF, corrected | **0.756 ± 0.023** | 0.233 ± 0.013 | 0.210 ± 0.009 | 0.182 ± 0.004 |
| Isolation Forest, corrected | 0.429 ± 0.025 | 0.409 ± 0.025 | 0.334 ± 0.020 | **0.255 ± 0.012** |

The chance level for PR-AUC is the test attack rate, about 0.18.

- **Just 1% contamination does most of the damage.** For the autoencoder,
  1% costs 0.36 PR-AUC (original) and 0.29 (corrected).
- **LOF drops to roughly chance at 1%** (ROC-AUC 0.51 original, 0.48
  corrected) and stays there.
- **Isolation Forest degrades gradually.** On the original data, 1% makes no
  detectable difference (Δ −0.003 ± 0.039).

Figures: `figures/pr_auc.png`, `figures/roc_auc.png`,
`figures/recall_at_1pct_fpr.png`.

## RQ2: do the detectors respond differently?

Yes, enough that **the ranking reverses**:

- **On clean training data:** autoencoder > LOF > Isolation Forest (original);
  LOF > autoencoder > Isolation Forest (corrected).
- **At 5% and 10% contamination:** Isolation Forest is best on both datasets.
  This also holds on UNSW-NB15, but not on CSE-CIC-IDS2018 (see
  Generalisation below).
  The crossover is at about 1%, where the autoencoder and Isolation Forest are
  already within one SD of each other.

A model chosen on a clean benchmark would be the wrong choice for realistic,
unlabeled training data.

**Mechanism: masking follows how many flows of a type were injected.** The
per-attack-type ROC-AUC (`figures/per_attack_*.png`, `figures/masking_*.png`,
`tables/per_attack.csv`) shows it most clearly for LOF (k = 20, fitted on a
20k subsample). Counts below are for that subsample:

- **DoS Hulk** (~93 flows at 1%): 0.97 → 0.50.
- **DDoS** (~86 flows): 0.82 → 0.43.
- **FTP-Patator**: 0.90 at 0% → 0.80 at 1% (~4 flows) → 0.64 at 5% (~19) →
  0.23 at 10% (~39).
- **DoS GoldenEye**: 0.95 → 0.49 at 10% (~60 flows).
- **Types with fewer than 5 flows in the subsample** (XSS, web brute force,
  Heartbleed, Infiltration): no change.
- **Exception:** slowloris, with ~30 flows, only falls to 0.89. So this is a
  trend, not a hard cutoff.

Once a type has enough injected neighbours, LOF sees a dense region and calls
it normal. The autoencoder does the same thing more gradually, by learning to
reconstruct the injected types (DDoS 0.98 → 0.61). Isolation Forest isolates
by random splits rather than by density or reconstruction, so a small injected
cluster changes it least.

## RQ3: how do label-free thresholds behave?

Both rules are fitted on an unlabeled calibration slice that is contaminated
at the same rate as the training set (`figures/thresholds_*.png`,
`tables/threshold_sweep.csv`).

**The percentile rule keeps its false-alarm promise.** The 99th percentile
gives a test FPR of 0.8–1.2% for every model at every contamination level, on
both datasets.
What contamination destroys is recall:

- Autoencoder: 0.58 at 0% → 0.06 at 1%.
- LOF: 0.58 → 0.02.

**median + k·MAD is not comparable across models.** At k = 3:

| Detector | Test FPR | What it means |
|---|---|---|
| Autoencoder | 12–25% | Too many alerts to be operable. |
| LOF | 12–13% | Too many alerts to be operable. |
| Isolation Forest | **0%** | It never fires. |

The Isolation Forest result is the shape of its score distribution, not a
bug: IF scores are bounded and its benign scores are bimodal, so median +
3·MAD lands above the maximum score.

**The threshold choice can matter as much as the model** (F1, original, 0%
contamination):

| Detector | p90 | p95 | p99 |
|---|---|---|---|
| Isolation Forest | **0.62** | 0.22 | 0.03 |
| Autoencoder | — | **0.81** | 0.71 |

Isolation Forest ranks attacks above most benign flows, but its top 1% is
benign outliers (`figures/scores_original.png`), so any threshold above p95
throws its ranking away.

## Generalisation: two more datasets

Same pipeline, same 5 seeds (`figures/pr_auc.png`, all four panels;
`tables/summary.md`).

**UNSW-NB15** (UNSW Canberra, 2015): a different lab, traffic generator,
feature extractor and attack set from CIC.

- 2.54M flows → 2.01M after deduplication.
- 3.8% attack in test, so chance PR-AUC is 0.04.

**CSE-CIC-IDS2018**, improved version (Engelen et al., CNS 2022):
- 62.9M effective flows, of which 306k "Attempted" flows are excluded.
- **Block-sampled** to 94 of 1,580 five-minute blocks: 6.5M flows → 5.5M
  after deduplication.
- The sample is **34% attack in test** (vs 5.6% in the full data), so chance
  PR-AUC is 0.34, and **DoS Hulk is 91.5% of test attacks**. Both are
  consequences of keeping whole blocks, because Hulk floods fill very few,
  very large blocks. The sample was kept by decision; all ~65M flows is
  future work.

| PR-AUC | 0% | 1% | 10% | Δ at 1% (95% CI) |
|---|---|---|---|---|
| UNSW · Autoencoder | **0.520** | 0.359 | 0.157 | −0.16 ± 0.03 |
| UNSW · Isolation Forest | 0.415 | **0.414** | **0.267** | −0.00 ± 0.03 (n.s.) |
| UNSW · LOF | 0.205 | 0.134 | 0.051 | −0.07 ± 0.02 |
| CIC-18 · LOF | **0.823** | 0.404 | **0.293** | −0.42 ± 0.13 |
| CIC-18 · Autoencoder | 0.797 | **0.486** | 0.263 | −0.31 ± 0.03 |
| CIC-18 · Isolation Forest | 0.363 | 0.329 | 0.220 | −0.04 ± 0.03 |

**What replicates on all four datasets**
- **The collapse.** At 1%, the autoencoder loses 31–40% of its PR-AUC on
  every dataset.
- **The mechanism.** Injected attack types lose detectability and
  non-injected types do not. On CIC-18, for example:
  - DDoS-HOIC under LOF: 0.98 → 0.49.
  - DDoS-LOIC-HTTP under LOF: 0.99 → 0.31.
  - Slowloris and LOIC-UDP stay at 0.96–1.00 under every detector, as do XSS
    and web brute force at 0.92–0.99.

**What does not replicate: "Isolation Forest is the most robust."**
- It holds on CIC-17 (both versions) and on UNSW, where Isolation Forest is
  unchanged at 1% and best by 1–5%.
- On CIC-18, Isolation Forest is **near chance even on clean data** (0.36 vs
  0.34; ROC-AUC 0.62).
- Contamination then drives it, and every other detector, **below chance**.

The cause is a single dominant attack type. DoS Hulk is ~80% of what gets
injected (~1,600 flows at 1%, ~16,000 at 10%) and 91.5% of what is tested.
Once that much of one dense type is in training, even Isolation Forest learns
it as normal: DoS Hulk ROC-AUC 0.61 → 0.14, so Hulk flows end up scored as
*more* normal than benign ones. This is the limit that follow-up 3 predicted:
Isolation Forest's robustness depends on an injected cluster staying small
relative to what each tree sees.

**The TTL shortcut in UNSW-NB15** (`figures/unsw_ttl_effect.png`,
`tables/unsw_ttl_effect.csv`; seeds 0–2, paired)

- TTL alone separates attacks with ROC-AUC 0.99. On the final cleaned data,
  all 1,880,089 flows with `sttl = 31` are benign, and 66% of the 85,344 flows
  with `sttl = 254` are attacks. (An earlier draft quoted 98.6% accuracy for a
  small tree on TTL; on the final data it is 98.2%, against a 96.2% baseline
  for always predicting benign, so accuracy is not a useful summary here.)
- Keeping TTL raises clean PR-AUC substantially:
  - Autoencoder: 0.51 → 0.71.
  - Isolation Forest: 0.42 → 0.55.
- Under contamination the gain shrinks or vanishes. For the autoencoder at 1%
  it is 0.36 → 0.39. For LOF it reverses (0.13 → 0.09).
- Shortcut features inflate clean benchmarks most, which is exactly where
  they mislead.

## Mechanism tests on all four datasets (final, 5 seeds)

`scripts/run_ablations.py --dataset <d>`, all four datasets, five seeds, 1,160
runs; single-type injection now covers all seven detectors. Tables and
figure: `results/publication/tables/single.tex`, `assets/mechanism.png`
(generated by `scripts/results_figures.py`). These supersede the CIC-IDS2017,
three-seed figures in the next section.

**Injecting 2,000 flows (1%) of one attack type** (five most common types per
dataset). Cell: mean change in the injected type's ROC-AUC / share of other
types that move by at most 0.02.

| Detector | CIC-IDS2017 | corrected | UNSW-NB15 | CSE-CIC-IDS2018 |
|---|---|---|---|---|
| Autoencoder | −0.20 / 91% | −0.20 / 95% | −0.03 / 98% | −0.27 / 94% |
| LOF | −0.37 / 95% | −0.47 / 97% | −0.11 / 25% | −0.49 / 97% |
| OC-SVM | −0.04 / 88% | −0.10 / 80% | −0.05 / 50% | −0.04 / 97% |
| k-means | −0.08 / 83% | −0.19 / 97% | −0.05 / 80% | −0.15 / 75% |
| Isolation Forest | −0.03 / 100% | −0.02 / 98% | −0.01 / 100% | −0.04 / 89% |
| HBOS | −0.01 / 100% | −0.02 / 100% | 0.00 / 90% | −0.05 / 89% |
| ECOD | −0.02 / 97% | −0.04 / 91% | −0.01 / 100% | −0.04 / 97% |

- **Causal and type-specific on the three CIC datasets** for LOF and the
  autoencoder: the injected type loses 0.37–0.49 (LOF) and 0.20–0.27 (AE);
  91–97% of other types stay within ±0.02.
- **Isolation Forest, HBOS and ECOD lose at most 0.05 anywhere**, the causal
  counterpart of their robustness in RQ1/RQ2.
- **UNSW-NB15 differs:** under LOF the injected type still loses most (0.11 on
  average, up to 0.17 for Reconnaissance), but only 25% of other types stay
  within ±0.02, with changes in both directions (Exploits injection lowers DoS
  by 0.15). Cause not established; several UNSW types are very rare in test
  (39 Worms flows), which makes per-type estimates noisy.

**LOF's k** (pooled over the three CIC datasets, change in a type's ROC-AUC by
its copies in LOF's fit sample): with k = 5, 6–20 copies already cost 0.35;
with k = 100 the loss stays below 0.07 up to 100 copies, then reaches 0.29.
On CSE-CIC-IDS2018, LOF with k = 50/100 is already poor on clean data (PR-AUC
0.27/0.31). On UNSW-NB15 the loss does not depend on the copy count.

## Follow-up tests of the explanations

Original dataset, 3 seeds, same test set (`scripts/run_ablations.py`,
`results/ablations/`). Each test checks a prediction made *before* it ran.

**Test 1: LOF k ∈ {5, 20, 50, 100}** (`figures/ablation_lof_k.png`)

Prediction: a type is masked once its count in LOF's fit sample approaches k.
Result: **confirmed.** Mean change in a type's ROC-AUC, by its count in the
fit sample:

| | ≤5 | 6–20 | 21–50 | 51–100 | >100 |
|---|---|---|---|---|---|
| k = 5 | −0.13 | −0.26 | −0.38 | −0.44 | −0.44 |
| k = 20 | −0.03 | −0.11 | −0.30 | −0.44 | −0.39 |
| k = 50 | −0.03 | −0.05 | −0.12 | −0.22 | −0.45 |
| k = 100 | −0.02 | −0.03 | −0.04 | −0.04 | −0.50 |

The onset moves with k. Normalised by k, the mean drop is −0.03 below 0.25k
and −0.13 just under k, then steepens to −0.28 just above k and −0.43 beyond
4k.

Overall, k = 100 delays the collapse rather than preventing it:

| PR-AUC | 1% | 5% |
|---|---|---|
| k = 20 | 0.24 | — |
| k = 100 | **0.55** | 0.19 |

**Test 2: inject one attack type at a time** (2,000 flows = 1%;
`figures/ablation_single_type.png`)

Prediction: only the injected type loses detectability. Result:
**confirmed, so the mechanism is causal, not just correlational.**

| | Injected type (ROC-AUC change) | Other types |
|---|---|---|
| LOF | −0.37 to −0.46 (SSH-Patator −0.11) | within ±0.02 |
| Autoencoder | −0.12 to −0.32 | within ±0.02, one exception below |
| Isolation Forest | −0.01 to −0.09 | within ±0.02 |

- The one autoencoder spill-over is plausible: FTP-Patator injection also
  costs SSH-Patator 0.06, and both are brute-force logins.
- Side effect, reported as an observation: under LOF, injecting DDoS or
  GoldenEye *raises* DoS Slowhttptest detection (+0.16, +0.14).

**Test 3: Isolation Forest max_samples ∈ {64, 256, 1,024, 4,096}**
(`figures/ablation_if_samples.png`)

Prediction: IF's robustness comes partly from each tree seeing few flows.
Result: **confirmed. There is a trade-off between clean accuracy and
robustness.**

| max_samples | 0% PR-AUC | 1% PR-AUC | 10% PR-AUC | 10% as share of own 0% |
|---|---|---|---|---|
| 64 | 0.46 | 0.51 | **0.38** | 84% |
| 256 | 0.50 | 0.51 | 0.35 | 68% |
| 1,024 | 0.60 | 0.57 | 0.32 | 53% |
| 4,096 | **0.72** | **0.60** | 0.31 | 43% |

Larger samples score better on clean data but lose more under contamination.
At 10% every setting lands at 0.31–0.38. Two consequences:

- "Isolation Forest is the most robust" is partly a property of its small
  default sample size, not only of random partitioning.
- IF with 4,096 samples beats every main-grid detector at 1% (0.60 vs the
  autoencoder's 0.54).

## Cost

| | Training | Inference |
|---|---|---|
| Isolation Forest | 0.7 s (180k flows) | 12 µs/flow |
| LOF | 0.9 s (20k-flow subsample) | 40 µs/flow, by far the most expensive to score |
| Autoencoder | 36 s (RTX 3070 GPU) | 0.1 µs/flow (GPU) |

`figures/runtime.png`

## Original vs corrected

- **Same qualitative story on both:** steep autoencoder and LOF collapse,
  gradual Isolation Forest decline, ranking reversal by 5%.
- **Clean-data scores are lower on the corrected version** (autoencoder 0.69
  vs 0.90). Two likely reasons: the corrected flows (fixed TCP termination,
  "Attempted" removed) are harder to separate, and the original's artefacts
  made some attacks easier.
- **So conclusions about absolute accuracy are dataset-version-dependent;
  conclusions about contamination sensitivity are not.**

## Limitations

- **Lab traffic only.** CIC-IDS2017 is one network with 25 simulated users.
  UNSW-NB15 adds an independent lab, but all four datasets are synthetic
  testbeds.
- **CSE-CIC-IDS2018 is a skewed sample.** 94 whole blocks, 34% attack in test,
  and 91.5% of test attacks are DoS Hulk. Its overall metrics mostly measure
  DoS Hulk; the per-type results are the ones to read. Running all ~65M flows
  is future work.
- **Fixed hyperparameters.** They were chosen in advance and never tuned on
  labels, because no labels exist in the setting being studied. The follow-up
  tests show how much two of them matter:
  - LOF's k moves where masking begins.
  - Isolation Forest's max_samples trades clean accuracy for robustness.
  
  The autoencoder's width was not varied.
- **LOF is fitted on a 20k subsample**, so its injected counts are 10× smaller
  than the other models'. The masking analysis accounts for this.
- **Natural attack mix.** Contamination is dominated by DoS Hulk and DDoS. A
  different mix would mask different types.
- **Exclusions:**
  - ~76k PortScan flows feature-identical to benign flows (contradictory
    labels).
  - 9,144 corrected "Attempted" flows.
  - SQL injection appears only in test (one 3-minute block).
- **Five seeds** support the paired intervals reported. They are not enough
  for fine-grained claims about small differences.

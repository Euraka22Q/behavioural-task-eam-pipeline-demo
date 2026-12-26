# Behavioural Decision Task & EAM-Ready Data Pipeline (Demo)

> **Important disclaimer:** All outputs shown below and stored in `outputs/` are generated solely from `data/synthetic_demo/synthetic_demo_trials.csv` (`data_source = synthetic_demo_pipeline_check`) for **pipeline verification only**. This repository does **not** report empirical human data, completed evidence accumulation model (EAM) fits, or parameter estimates.

This repository demonstrates a reproducible, transparent workflow for minimal behavioural choice-task prototyping, parameterised trial-level quality control (QC), and response-time (RT) quantile visualisation, structured in a modular open-science layout (`task/`, `scripts/`, `data/`, `outputs/`, `docs/`).

---

## 1. Repository Structure & Implemented Scope

* **`task/two_choice_demo.py`** — Self-contained, pure-Python PsychoPy 2-choice prototype (arrow discrimination `<<<` vs `>>>`, no external image/audio assets or survey blocks).
  * Two counterbalanced block conditions: `baseline_no_advice` (`cue_or_advice = none`) and `automated_advice` (balanced 80% `valid_advice` / 20% `invalid_advice`).
  * Uses `win.callOnFlip` to anchor `stimulus_onset_sec` and `rt_clock.reset()` to the screen flip, clearing buffered keypresses before response monitoring.
  * Logs 16 tidy trial-level columns (`participant_id`, `session`, `task_type`, `trial_index`, `block_index`, `block_condition`, `stimulus_type`, `advice_direction`, `cue_or_advice`, `correct_response`, `choice`, `timed_out`, `accuracy`, `stimulus_onset_sec`, `rt_sec`, `data_source`).
  * Timeout trials retain `accuracy` and `rt_sec` as blank (`NA`) rather than coding non-responses as errors.
  * Verified locally in PsychoPy 2026.2.5 (Windows) with a 40-trial self-test run (kept untracked under `data/raw/` via `.gitignore`).
* **`scripts/00_generate_synthetic_demo.py`** — Standard-library-only generator creating 1,440 clearly labelled synthetic rows (12 synthetic IDs × 120 trials; shifted log-normal RTs and Bernoulli accuracy—**not** EAM simulations or human data), including deliberately injected timeouts, fast presses, and one chance-level test ID (`SYN_012`) to exercise QC filters.
* **`scripts/01_clean_and_qc.py`** — Parameterised cleaning script (`QCConfig` / CLI arguments) reporting mutually exclusive trial-level exclusions and participant-level screening dynamically from the input CSV. Accuracy-floor screening is restricted to `two_choice` tasks and skipped (`Not applicable`) for risk/foraging tasks without normative single-trial accuracy.
* **`scripts/02_describe_and_plot.R`** — `tidyverse` + `ggplot2` script producing `outputs/table_desc_stats.csv`, `outputs/fig1_accuracy_by_condition.png`, `outputs/fig2_rt_quantiles.png` (0.10, 0.50, and 0.90 RT quantiles split by Correct vs Error responses), and `outputs/r_session_info.txt`. Automatically tags plots `DEMO ONLY` when `data_source` indicates synthetic/self-test data and draws dashed lines if any cell has fewer than 10 trials.
* **`docs/legacy_task_notes.md`** — Audit note documenting the timing and licensing limits of an earlier adapted Pavlovia BART demo (excluded from this repository; no historical millisecond RTs reconstructed or imputed).
* **`requirements.txt` & `outputs/r_session_info.txt`** — Python core package versions (`psychopy==2026.2.5`, `pandas==2.3.3`) and R session snapshot.

---

## 2. Verified Synthetic Pipeline Run (Dynamic Output Summary)

Running `00_generate_synthetic_demo.py` → `01_clean_and_qc.py` (`rt_min = 0.20 s`, `rt_max = 3.00 s`, `max_timeout_rate = 0.20`, `min_accuracy = 0.55`) → `02_describe_and_plot.R` produced the following results (see `outputs/qc_exclusion_summary.csv` and `outputs/qc_participant_summary.csv`):

* **Raw input:** 12 synthetic participants, 1,440 trials
* **Timeout / missing RT:** 49 trials (3.40% of raw trials)
* **Fast RT (`< 0.20 s`):** 37 trials (2.57% of raw trials; 2.66% of 1,391 responded trials)
* **Slow RT (`> 3.00 s`):** 0 trials (0.00%; synthetic generator caps regular draws at 2.95 s)
* **Participant-level exclusion:** 1 participant (`SYN_012`; timeout rate = 0.83%, post-RT-QC accuracy = 54.62% < 55.00% threshold; 119 remaining trials removed)
* **Final clean dataset:** 11 participants, 1,235 trials (85.76% of raw trials)

### Condition-Level Descriptive Statistics (`outputs/table_desc_stats.csv`)

| Block Condition | Cue / Advice | Participants | Clean Trials | Mean Accuracy | RT Q10 (s) | RT Q50 (s) | RT Q90 (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_no_advice` | `none` | 11 | 614 | 0.855 | 0.452 | 0.628 | 0.899 |
| `automated_advice` | `valid_advice` | 11 | 495 | 0.905 | 0.428 | 0.570 | 0.816 |
| `automated_advice` | `invalid_advice` | 11 | 126 | 0.770 | 0.519 | 0.748 | 1.085 |

![Accuracy by Condition](outputs/fig1_accuracy_by_condition.png)

![RT Quantiles by Accuracy and Condition](outputs/fig2_rt_quantiles.png)

---

## 3. How to Reproduce

Run the scripts in order (via PsychoPy Coder / Python and RStudio, or terminal):

1. `python scripts/00_generate_synthetic_demo.py`
2. `python scripts/01_clean_and_qc.py` (supports optional CLI flags `--input`, `--output`, `--task-type`, `--rt-min-sec`, `--rt-max-sec`, `--max-timeout-rate`, `--min-accuracy`)
3. `Rscript scripts/02_describe_and_plot.R`
4. *(Optional local self-test)* `python task/two_choice_demo.py`

*(Note: When running scripts inside PsychoPy Coder, switch the toolbar toggle from `Pilot` to `Run` so `--pilot` is not appended to `01_clean_and_qc.py`.)*

---

## 4. Planned Doctoral Learning Roadmap

Hierarchical EAM fitting is **not implemented** here and is planned as structured doctoral training:

* **Hierarchical EAM workflow:** Transitioning to `EMC2` (Strickland et al., 2026) and posterior correlation checks with `plausiblecor` (Hezemans et al., 2025), alongside manifest-level modelling (`lme4`, `emmeans`, `ggplot2`).
* **Model validation standards (Boag et al., 2023, Box 3):** Practising parameter recovery, cross-validation, and complexity bookending.
* **Laboratory-grade timing:** Upgrading this windowed prototype (`core.wait` / `event.waitKeys`) to full-screen frame-counted presentation and Psychtoolbox-backed `hardware.keyboard.Keyboard` polling before formal empirical data collection.

---

## References

* Boag, R. J., Strickland, L., Heathcote, A., Neal, A., Palada, H., & Loft, S. (2023). Evidence accumulation modelling in the wild: Understanding safety-critical decisions. *Trends in Cognitive Sciences*, *27*(2), 175–188. https://doi.org/10.1016/j.tics.2022.11.009
* Hezemans, F., Heathcote, A., Matzke, D., & Ly, A. (2025). *plausiblecor: Bayesian post-hoc correlation analysis with plausible values* (Version 0.0.1) [R package]. GitHub. https://github.com/frankhezemans/plausiblecor
* Strickland, L., Boag, R. J., Stevenson, N., & Heathcote, A. (2026). An illustrative guide to expressing cognitive theories using evidence accumulation modelling. *Behavior Research Methods*, *58*, Article 101. https://doi.org/10.3758/s13428-026-02970-w

**Structural Inspiration**

* Modular repository inspiration: https://github.com/WanghuanLin/ARL-EAM

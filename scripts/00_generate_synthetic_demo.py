"""
Generate a clearly labelled SYNTHETIC demo trial log for pipeline verification.

IMPORTANT:
- These rows are synthetic draws (shifted log-normal RTs + Bernoulli accuracy)
  created SOLELY to test the cleaning and visualisation scripts.
- They are NOT human data and NOT simulations from an evidence accumulation model.
"""

from __future__ import annotations

import csv
import math
import random
from pathlib import Path

OUT_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "synthetic_demo"
    / "synthetic_demo_trials.csv"
)

SEED = 2026
N_PARTICIPANTS = 12
TRIALS_PER_BLOCK = 60          # 120 synthetic trials per ID (1,440 total rows)
ADVICE_VALIDITY_RATE = 0.80

# Deliberate pipeline stress-test rates (not empirical literature benchmarks)
SYNTH_TIMEOUT_PROB = 0.03
SYNTH_FAST_PRESS_PROB = 0.02
LOW_ACC_TEST_ID = "SYN_012"    # Simulated chance-level responder to test screening

FIELDNAMES = [
    "participant_id",
    "session",
    "task_type",
    "trial_index",
    "block_index",
    "block_condition",
    "stimulus_type",
    "advice_direction",
    "cue_or_advice",
    "correct_response",
    "choice",
    "timed_out",
    "accuracy",
    "stimulus_onset_sec",
    "rt_sec",
    "data_source",
]


def draw_shifted_lognormal(rng: random.Random, shift: float, mu: float, sigma: float) -> float:
    return shift + math.exp(rng.gauss(mu, sigma))


def main() -> None:
    rng = random.Random(SEED)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Illustrative synthetic parameters by cue status (for shape verification only)
    params = {
        "none": {"p_acc": 0.84, "mu_cor": -0.95, "mu_err": -0.80, "sigma": 0.42},
        "valid_advice": {"p_acc": 0.90, "mu_cor": -1.10, "mu_err": -0.85, "sigma": 0.40},
        "invalid_advice": {"p_acc": 0.72, "mu_cor": -0.68, "mu_err": -1.00, "sigma": 0.45},
    }

    rows_written = 0
    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()

        for p_idx in range(1, N_PARTICIPANTS + 1):
            pid = f"SYN_{p_idx:03d}"
            is_low_acc_test = pid == LOW_ACC_TEST_ID
            subj_rt_offset = rng.gauss(0.0, 0.08)

            block_order = ["baseline_no_advice", "automated_advice"]
            rng.shuffle(block_order)

            onset_sec = 5.0
            trial_index = 0

            for block_index, block_condition in enumerate(block_order, start=1):
                half = TRIALS_PER_BLOCK // 2
                stim_seq = ["LEFT"] * half + ["RIGHT"] * half
                rng.shuffle(stim_seq)

                if block_condition == "baseline_no_advice":
                    cue_seq = ["none"] * TRIALS_PER_BLOCK
                else:
                    n_valid_each = round(half * ADVICE_VALIDITY_RATE)
                    n_invalid_each = half - n_valid_each
                    cue_seq = []
                    l_flags = ["valid_advice"] * n_valid_each + ["invalid_advice"] * n_invalid_each
                    r_flags = ["valid_advice"] * n_valid_each + ["invalid_advice"] * n_invalid_each
                    rng.shuffle(l_flags)
                    rng.shuffle(r_flags)
                    li = ri = 0
                    for s in stim_seq:
                        if s == "LEFT":
                            cue_seq.append(l_flags[li])
                            li += 1
                        else:
                            cue_seq.append(r_flags[ri])
                            ri += 1

                for stim, cue_status in zip(stim_seq, cue_seq):
                    trial_index += 1
                    correct_resp = stim.lower()
                    if cue_status == "none":
                        advice_dir = "NONE"
                    elif cue_status == "valid_advice":
                        advice_dir = stim
                    else:
                        advice_dir = "RIGHT" if stim == "LEFT" else "LEFT"

                    p = params[cue_status]
                    p_acc = 0.50 if is_low_acc_test else p["p_acc"]

                    u = rng.random()
                    if u < SYNTH_TIMEOUT_PROB:
                        choice = "TIMEOUT"
                        timed_out = 1
                        acc = ""
                        rt_sec = ""
                        step_dur = 3.9
                    elif u < SYNTH_TIMEOUT_PROB + SYNTH_FAST_PRESS_PROB:
                        # Anticipatory fast press (< 0.20s) to exercise QC filter
                        is_cor = 1 if rng.random() < 0.50 else 0
                        choice = correct_resp if is_cor else ("right" if correct_resp == "left" else "left")
                        timed_out = 0
                        acc = is_cor
                        rt_val = rng.uniform(0.06, 0.19)
                        rt_sec = round(rt_val, 6)
                        step_dur = rt_val + 0.9
                    else:
                        is_cor = 1 if rng.random() < p_acc else 0
                        choice = correct_resp if is_cor else ("right" if correct_resp == "left" else "left")
                        timed_out = 0
                        acc = is_cor
                        mu = (p["mu_cor"] if is_cor else p["mu_err"]) + subj_rt_offset
                        rt_val = min(draw_shifted_lognormal(rng, 0.22, mu, p["sigma"]), 2.95)
                        rt_sec = round(rt_val, 6)
                        step_dur = rt_val + 0.9

                    writer.writerow(
                        {
                            "participant_id": pid,
                            "session": "01",
                            "task_type": "two_choice",
                            "trial_index": trial_index,
                            "block_index": block_index,
                            "block_condition": block_condition,
                            "stimulus_type": stim,
                            "advice_direction": advice_dir,
                            "cue_or_advice": cue_status,
                            "correct_response": correct_resp,
                            "choice": choice,
                            "timed_out": timed_out,
                            "accuracy": acc,
                            "stimulus_onset_sec": round(onset_sec, 6),
                            "rt_sec": rt_sec,
                            "data_source": "synthetic_demo_pipeline_check",
                        }
                    )
                    onset_sec += step_dur
                    rows_written += 1

    print(f"Wrote {rows_written} synthetic demo rows to: {OUT_PATH}")


if __name__ == "__main__":
    main()

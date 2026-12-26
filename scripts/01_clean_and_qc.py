"""
Parameterised trial-level QC and dynamic exclusion reporting.

All exclusion proportions are calculated dynamically from the actual input file;
no external literature percentages are hardcoded anywhere in this script.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class QCConfig:
    task_type: str = "two_choice"
    rt_min_sec: float = 0.20                  # Configurable fast/anticipatory cutoff
    rt_max_sec: float = 3.00                  # Configurable slow/deadline cutoff
    max_participant_timeout_rate: float = 0.20
    min_participant_accuracy: float = 0.55    # Applied ONLY when task_type == "two_choice"


def safe_pct(num: int, denom: int) -> float:
    return 0.0 if denom == 0 else (num / denom) * 100.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean behavioural logs and report exclusions.")
    parser.add_argument(
        "--input",
        type=Path,
        default=REPO_ROOT / "data" / "synthetic_demo" / "synthetic_demo_trials.csv",
        help="Path to raw/demo trial-level CSV.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "two_choice_clean.csv",
        help="Path to cleaned CSV output.",
    )
    parser.add_argument("--task-type", type=str, default="two_choice")
    parser.add_argument("--rt-min-sec", type=float, default=0.20)
    parser.add_argument("--rt-max-sec", type=float, default=3.00)
    parser.add_argument("--max-timeout-rate", type=float, default=0.20)
    parser.add_argument("--min-accuracy", type=float, default=0.55)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = QCConfig(
        task_type=args.task_type.strip().lower(),
        rt_min_sec=args.rt_min_sec,
        rt_max_sec=args.rt_max_sec,
        max_participant_timeout_rate=args.max_timeout_rate,
        min_participant_accuracy=args.min_accuracy,
    )

    if cfg.rt_min_sec >= cfg.rt_max_sec:
        raise ValueError("rt_min_sec must be strictly less than rt_max_sec.")

    df = pd.read_csv(
        args.input,
        dtype={"participant_id": str, "session": str, "choice": str},
    )
    df["rt_sec"] = pd.to_numeric(df["rt_sec"], errors="coerce")
    df["timed_out"] = pd.to_numeric(df["timed_out"], errors="coerce").fillna(0).astype(int)
    if "accuracy" in df.columns:
        df["accuracy"] = pd.to_numeric(df["accuracy"], errors="coerce")

    n_raw_trials = len(df)
    n_raw_participants = df["participant_id"].nunique()

    # 1. Trial-level mutually exclusive flags
    flag_timeout = (df["timed_out"] == 1) | (df["choice"].str.upper() == "TIMEOUT") | df["rt_sec"].isna()
    flag_fast = (~flag_timeout) & (df["rt_sec"] < cfg.rt_min_sec)
    flag_slow = (~flag_timeout) & (df["rt_sec"] > cfg.rt_max_sec)
    flag_trial_excluded = flag_timeout | flag_fast | flag_slow

    n_timeout = int(flag_timeout.sum())
    n_responded = n_raw_trials - n_timeout
    n_fast = int(flag_fast.sum())
    n_slow = int(flag_slow.sum())
    n_trial_excluded = int(flag_trial_excluded.sum())

    df_after_trial_qc = df.loc[~flag_trial_excluded].copy()

    # 2. Participant-level screening
    raw_timeout_by_id = (
        df.assign(_timeout=flag_timeout.astype(int))
        .groupby("participant_id", as_index=False)["_timeout"]
        .mean()
        .rename(columns={"_timeout": "timeout_rate"})
    )

    if cfg.task_type == "two_choice":
        if "accuracy" not in df_after_trial_qc.columns:
            raise ValueError("Missing 'accuracy' column for two_choice task.")
        acc_by_id = (
            df_after_trial_qc.groupby("participant_id", as_index=False)["accuracy"]
            .mean()
            .rename(columns={"accuracy": "post_rt_qc_accuracy"})
        )
        participant_qc = raw_timeout_by_id.merge(acc_by_id, on="participant_id", how="left")
        participant_qc["flag_high_timeout"] = (
            participant_qc["timeout_rate"] > cfg.max_participant_timeout_rate
        )
        participant_qc["flag_low_accuracy"] = (
            participant_qc["post_rt_qc_accuracy"].fillna(0.0) < cfg.min_participant_accuracy
        )
        participant_qc["excluded_participant"] = (
            participant_qc["flag_high_timeout"] | participant_qc["flag_low_accuracy"]
        )
        acc_rule_status = f"Applied (min_accuracy = {cfg.min_participant_accuracy:.2f})"
    else:
        # Never force normative single-trial accuracy screening on BART / fishing tasks
        participant_qc = raw_timeout_by_id.copy()
        participant_qc["post_rt_qc_accuracy"] = pd.NA
        participant_qc["flag_high_timeout"] = (
            participant_qc["timeout_rate"] > cfg.max_participant_timeout_rate
        )
        participant_qc["flag_low_accuracy"] = False
        participant_qc["excluded_participant"] = participant_qc["flag_high_timeout"]
        acc_rule_status = "Not applicable (no normative single-trial accuracy criterion)"

    excluded_ids = set(
        participant_qc.loc[participant_qc["excluded_participant"], "participant_id"]
    )
    df_clean = df_after_trial_qc.loc[~df_after_trial_qc["participant_id"].isin(excluded_ids)].copy()

    # 3. Write outputs
    args.output.parent.mkdir(parents=True, exist_ok=True)
    outputs_dir = REPO_ROOT / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    df_clean.to_csv(args.output, index=False)
    participant_qc.to_csv(outputs_dir / "qc_participant_summary.csv", index=False)

    summary_rows = [
        {"metric": "input_file", "value": args.input.name, "pct_of_raw_trials": pd.NA},
        {"metric": "task_type", "value": cfg.task_type, "pct_of_raw_trials": pd.NA},
        {"metric": "raw_participants", "value": n_raw_participants, "pct_of_raw_trials": pd.NA},
        {"metric": "raw_trials", "value": n_raw_trials, "pct_of_raw_trials": 100.0},
        {
            "metric": "timeout_or_missing_rt",
            "value": n_timeout,
            "pct_of_raw_trials": round(safe_pct(n_timeout, n_raw_trials), 3),
        },
        {
            "metric": f"fast_rt_below_{cfg.rt_min_sec:.2f}s",
            "value": n_fast,
            "pct_of_raw_trials": round(safe_pct(n_fast, n_raw_trials), 3),
        },
        {
            "metric": f"slow_rt_above_{cfg.rt_max_sec:.2f}s",
            "value": n_slow,
            "pct_of_raw_trials": round(safe_pct(n_slow, n_raw_trials), 3),
        },
        {
            "metric": "total_trial_level_exclusions",
            "value": n_trial_excluded,
            "pct_of_raw_trials": round(safe_pct(n_trial_excluded, n_raw_trials), 3),
        },
        {
            "metric": "excluded_participants",
            "value": len(excluded_ids),
            "pct_of_raw_trials": pd.NA,
        },
        {
            "metric": "final_clean_participants",
            "value": df_clean["participant_id"].nunique(),
            "pct_of_raw_trials": pd.NA,
        },
        {
            "metric": "final_clean_trials",
            "value": len(df_clean),
            "pct_of_raw_trials": round(safe_pct(len(df_clean), n_raw_trials), 3),
        },
    ]
    pd.DataFrame(summary_rows).to_csv(outputs_dir / "qc_exclusion_summary.csv", index=False)

    # 4. Transparent console report
    sources = sorted(df["data_source"].dropna().unique().tolist()) if "data_source" in df.columns else ["unspecified"]
    print("\n=== QC & DYNAMIC EXCLUSION REPORT ===")
    print(f"Input file            : {args.input}")
    print(f"Data source label(s)  : {', '.join(sources)}")
    print(f"Task type             : {cfg.task_type}")
    print(f"Configured thresholds : rt_min={cfg.rt_min_sec:.2f}s, rt_max={cfg.rt_max_sec:.2f}s, "
          f"max_timeout_rate={cfg.max_participant_timeout_rate:.2f}")
    print(f"Accuracy rule         : {acc_rule_status}")
    print("-" * 45)
    print(f"Raw participants      : {n_raw_participants}")
    print(f"Raw trials            : {n_raw_trials}")
    print(f"Timeout / missing RT  : {n_timeout} ({safe_pct(n_timeout, n_raw_trials):.2f}% of raw trials)")
    print(f"Fast RT (< {cfg.rt_min_sec:.2f}s)     : {n_fast} ({safe_pct(n_fast, n_raw_trials):.2f}% of raw; "
          f"{safe_pct(n_fast, n_responded):.2f}% of responded)")
    print(f"Slow RT (> {cfg.rt_max_sec:.2f}s)     : {n_slow} ({safe_pct(n_slow, n_raw_trials):.2f}% of raw; "
          f"{safe_pct(n_slow, n_responded):.2f}% of responded)")
    print(f"Excluded participants : {len(excluded_ids)} -> {sorted(excluded_ids) if excluded_ids else 'None'}")
    print(f"Final clean dataset   : {df_clean['participant_id'].nunique()} participants, "
          f"{len(df_clean)} trials ({safe_pct(len(df_clean), n_raw_trials):.2f}% of raw)")
    print(f"Saved clean CSV       : {args.output}")
    print(f"Saved summaries       : {outputs_dir / 'qc_exclusion_summary.csv'}, "
          f"{outputs_dir / 'qc_participant_summary.csv'}\n")


if __name__ == "__main__":
    main()

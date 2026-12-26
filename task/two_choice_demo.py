"""
Minimal 2-choice perceptual/symbolic decision task prototype (PsychoPy).
Purpose: Demonstrate tidy, EAM-ready trial-level logging with flip-locked
stimulus-onset timestamps and response-time recording.

NOTE: This is a lightweight self-test / methodological prototype, not a
calibrated laboratory experiment or a completed empirical dataset.
"""

from __future__ import annotations

import csv
import random
from datetime import datetime
from pathlib import Path

from psychopy import core, event, gui, visual

# ---------------------------------------------------------------------------
# 1. Configurable experimental parameters
# ---------------------------------------------------------------------------
TASK_TYPE = "two_choice"
DATA_SOURCE = "self_test_pilot"  # Never mix with empirical human data

N_TRIALS_PER_BLOCK = 20          # Small default (~1-2 min total self-test)
ADVICE_VALIDITY_RATE = 0.80      # 16 valid / 4 invalid trials in advice block
FIXATION_SEC = 0.50              # Pre-stimulus fixation cross duration
RESPONSE_TIMEOUT_SEC = 3.00      # Maximum allowed response window
ITI_SEC = 0.40                   # Inter-trial blank screen duration
VALID_KEYS = ["left", "right"]

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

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


def build_block_trials(block_condition: str, n_trials: int, rng: random.Random) -> list[dict]:
    """Create a balanced trial list for one block condition."""
    if n_trials % 2 != 0:
        raise ValueError("N_TRIALS_PER_BLOCK must be even for LEFT/RIGHT balance.")

    half = n_trials // 2
    stim_sequence = ["LEFT"] * half + ["RIGHT"] * half
    rng.shuffle(stim_sequence)

    if block_condition == "baseline_no_advice":
        validity_flags = ["none"] * n_trials
    elif block_condition == "automated_advice":
        n_valid_each = round(half * ADVICE_VALIDITY_RATE)
        n_invalid_each = half - n_valid_each
        # Balance valid/invalid advice separately within LEFT and RIGHT stimuli
        left_flags = ["valid_advice"] * n_valid_each + ["invalid_advice"] * n_invalid_each
        right_flags = ["valid_advice"] * n_valid_each + ["invalid_advice"] * n_invalid_each
        rng.shuffle(left_flags)
        rng.shuffle(right_flags)
        validity_flags = []
        left_idx = 0
        right_idx = 0
        for stim in stim_sequence:
            if stim == "LEFT":
                validity_flags.append(left_flags[left_idx])
                left_idx += 1
            else:
                validity_flags.append(right_flags[right_idx])
                right_idx += 1
    else:
        raise ValueError(f"Unknown block_condition: {block_condition}")

    trials = []
    for stim, cue_status in zip(stim_sequence, validity_flags):
        if cue_status == "none":
            advice_dir = "NONE"
        elif cue_status == "valid_advice":
            advice_dir = stim
        else:
            advice_dir = "RIGHT" if stim == "LEFT" else "LEFT"

        trials.append(
            {
                "block_condition": block_condition,
                "stimulus_type": stim,
                "advice_direction": advice_dir,
                "cue_or_advice": cue_status,
                "correct_response": stim.lower(),
            }
        )
    return trials


def show_message(win: visual.Window, stim: visual.TextStim, text: str) -> None:
    """Display instructions and wait for SPACE (or ESC to quit)."""
    stim.text = text
    stim.draw()
    win.flip()
    keys = event.waitKeys(keyList=["space", "escape"])
    if keys and "escape" in keys:
        win.close()
        core.quit()


def main() -> None:
    # 2. Minimal session dialog (no redundant questionnaire items)
    session_info = {
        "participant_id": "SELF_TEST_001",
        "session": "01",
    }
    dlg = gui.DlgFromDict(session_info, title="2-Choice Prototype Setup")
    if not dlg.OK:
        core.quit()

    participant_id = str(session_info["participant_id"]).strip()
    session = str(session_info["session"]).strip()

    # Deterministic RNG per participant+session for reproducibility
    rng = random.Random(f"{participant_id}_{session}")
    block_order = ["baseline_no_advice", "automated_advice"]
    rng.shuffle(block_order)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = OUTPUT_DIR / f"{participant_id}_ses{session}_{timestamp}.csv"

    # 3. Window & stimuli (windowed mode for safe prototyping)
    # Note: Formal lab EAM studies should use fullscr=True and PTB Keyboard.
    win = visual.Window(
        size=(1024, 720),
        fullscr=False,
        color=(-0.2, -0.2, -0.2),
        units="height",
    )
    fixation = visual.TextStim(win, text="+", height=0.06, color="white", pos=(0, 0))
    cue_display = visual.TextStim(win, text="", height=0.035, color="yellow", pos=(0, 0.14))
    stim_display = visual.TextStim(win, text="", height=0.09, color="white", pos=(0, 0))
    msg_display = visual.TextStim(
        win, text="", height=0.032, color="white", wrapWidth=1.1, pos=(0, 0)
    )

    global_clock = core.Clock()
    rt_clock = core.Clock()
    onset_box: dict[str, float | None] = {"onset_sec": None}

    def _mark_stimulus_onset() -> None:
        """Called immediately when the stimulus frame swaps onto screen."""
        onset_box["onset_sec"] = global_clock.getTime()
        event.clearEvents(eventType="keyboard")
        rt_clock.reset()

    show_message(
        win,
        msg_display,
        "2-Choice Prototype (Self-Test)\n\n"
        "Press LEFT arrow for '<<<' and RIGHT arrow for '>>>'.\n"
        "In the advice block, an automated cue appears above the arrows.\n"
        "It is usually correct, but not always.\n\n"
        "Press SPACE to begin (ESC to quit).",
    )

    # 4. Run blocks and stream each trial row directly to CSV
    trial_index = 0
    try:
        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()

            for block_index, block_condition in enumerate(block_order, start=1):
                if block_condition == "baseline_no_advice":
                    intro = (
                        f"Block {block_index} of {len(block_order)}: Baseline (no advice)\n\n"
                        "Respond accurately and quickly to <<< or >>>.\n\n"
                        "Press SPACE to start."
                    )
                else:
                    intro = (
                        f"Block {block_index} of {len(block_order)}: Automated Advice\n\n"
                        "A yellow advice cue will appear with the arrows.\n"
                        "Base your final decision on the arrows themselves.\n\n"
                        "Press SPACE to start."
                    )
                show_message(win, msg_display, intro)

                trials = build_block_trials(block_condition, N_TRIALS_PER_BLOCK, rng)
                for trial in trials:
                    trial_index += 1

                    # Fixation period
                    fixation.draw()
                    win.flip()
                    core.wait(FIXATION_SEC)

                    # Prepare stimulus (plus advice cue if in advice block)
                    if trial["advice_direction"] != "NONE":
                        cue_display.text = f"Advice: {trial['advice_direction']}"
                        cue_display.draw()
                    stim_display.text = "<<<" if trial["stimulus_type"] == "LEFT" else ">>>"
                    stim_display.draw()

                    # Lock onset timestamp and RT clock reset to the exact screen flip
                    win.callOnFlip(_mark_stimulus_onset)
                    win.flip()

                    keys = event.waitKeys(
                        maxWait=RESPONSE_TIMEOUT_SEC,
                        keyList=VALID_KEYS + ["escape"],
                        timeStamped=rt_clock,
                    )

                    if keys and keys[0][0] == "escape":
                        raise KeyboardInterrupt("User pressed ESC.")

                    if keys is None:
                        choice = "TIMEOUT"
                        timed_out = 1
                        accuracy = ""   # Keep NA (not 0) so QC separates timeout from error
                        rt_sec = ""
                    else:
                        key_name, rt_val = keys[0]
                        choice = key_name
                        timed_out = 0
                        accuracy = 1 if choice == trial["correct_response"] else 0
                        rt_sec = round(float(rt_val), 6)

                    onset_val = onset_box["onset_sec"]
                    writer.writerow(
                        {
                            "participant_id": participant_id,
                            "session": session,
                            "task_type": TASK_TYPE,
                            "trial_index": trial_index,
                            "block_index": block_index,
                            "block_condition": block_condition,
                            "stimulus_type": trial["stimulus_type"],
                            "advice_direction": trial["advice_direction"],
                            "cue_or_advice": trial["cue_or_advice"],
                            "correct_response": trial["correct_response"],
                            "choice": choice,
                            "timed_out": timed_out,
                            "accuracy": accuracy,
                            "stimulus_onset_sec": (
                                "" if onset_val is None else round(float(onset_val), 6)
                            ),
                            "rt_sec": rt_sec,
                            "data_source": DATA_SOURCE,
                        }
                    )
                    f.flush()  # Persist every trial in case of early abort

                    # Inter-trial blank interval
                    win.flip()
                    core.wait(ITI_SEC)

        show_message(
            win,
            msg_display,
            f"Finished! Logged {trial_index} trials to:\n{out_path.name}\n\n"
            "Press SPACE to close.",
        )
    except KeyboardInterrupt:
        print(f"Task interrupted early after {trial_index} completed trials. Saved: {out_path}")
    finally:
        win.close()
        core.quit()


if __name__ == "__main__":
    main()

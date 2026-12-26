# Legacy Task Audit Notes

This note documents the pre-repository audit conducted on 26 December 2026 to verify the timing structure and redistribution boundaries of earlier behavioural tasks.

## 1. Audited Local Prototype: BART (Modified Pavlovia Demo)

* **Origin & licence boundary:** The legacy local BART file was adapted from the official public Pavlovia demo `bart` (`author: demos`, platform `PSYCHOJS 2023.2.2`). To avoid third-party asset redistribution issues and keep this repository focused on original, auditable code, no legacy BART code, images, or audio files are uploaded here.
* **Runtime check (PsychoPy 2026.2.5, Windows):** Running the unmodified copy triggered a Psychtoolbox (`ptb`) audio backend mismatch (`bang.wav` 2-channel vs. 4-channel output). Disabling `pop_sound` in the `instructions` routine and commenting out `pop_sound.setVolume(1)` / `pop_sound.play()` in `checkPopped` allowed the task to run cleanly through the final score screen (no exit key configured; terminated with `Esc`).
* **Logged fields verified from a 10-trial self-test CSV (`pilot_2026-12-26_21h12.59.997.csv`, `piloting = TRUE`):**
  * **Present:** Trial-level balloon outcomes (`maxPumps`, `nPumps`, `size`, `earnings`, `popped`) and routine/component-level `started`/`stopped` timestamps (`frameRate` ≈ 59.99 Hz).
  * **Absent (why not EAM-ready):** No `resp.rt`/`bankButton.rt` or `keys` columns, no independent pump-level rows (multiple pumps collapsed onto one balloon row with only the final loop timestamp retained), and no normative `accuracy` column.

## 2. Other Earlier Paradigms

Earlier online implementations of dynamic fishing and Iowa Gambling Task (IGT) paradigms were not audited line-by-line in this repository and are kept outside the public release. Consistent with my CV and application statements, those earlier tasks are treated as choice-level paradigms with coarse timing only; no historical millisecond RTs have been reconstructed, imputed, or fabricated.

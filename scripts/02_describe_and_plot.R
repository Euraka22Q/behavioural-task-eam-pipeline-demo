# Descriptive summaries and RT quantile visualisations (tidyverse + ggplot2).
# Outputs:
#   - outputs/table_desc_stats.csv
#   - outputs/fig1_accuracy_by_condition.png
#   - outputs/fig2_rt_quantiles.png
#   - outputs/r_session_info.txt

suppressPackageStartupMessages({
  library(tidyverse)
})

clean_path <- "data/processed/two_choice_clean.csv"
out_dir <- "outputs"
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

df <- read_csv(
  clean_path,
  col_types = cols(
    participant_id = col_character(),
    session = col_character(),
    block_condition = col_character(),
    cue_or_advice = col_character(),
    accuracy = col_double(),
    rt_sec = col_double(),
    data_source = col_character()
  ),
  show_col_types = FALSE
)

# Automatic honest subtitle tagging based on data_source column
sources <- unique(na.omit(df$data_source))
is_demo <- any(grepl("synthetic|self_test|demo|pilot", sources, ignore.case = TRUE))
subtitle_text <- if (is_demo) {
  "DEMO ONLY: synthetic / self-test log for pipeline verification (not empirical human data)"
} else {
  paste("Data source:", paste(sources, collapse = ", "))
}

df <- df |>
  mutate(
    block_condition = factor(
      block_condition,
      levels = c("baseline_no_advice", "automated_advice")
    ),
    cue_or_advice = factor(
      cue_or_advice,
      levels = c("none", "valid_advice", "invalid_advice")
    ),
    response_type = factor(
      if_else(accuracy == 1, "Correct", "Error"),
      levels = c("Correct", "Error")
    )
  )

n_subj <- n_distinct(df$participant_id)

# ---------------------------------------------------------------------------
# 1. Condition-level descriptive statistics table
# ---------------------------------------------------------------------------
desc_table <- df |>
  group_by(block_condition, cue_or_advice) |>
  summarise(
    n_participants = n_distinct(participant_id),
    n_trials = n(),
    acc_mean = mean(accuracy, na.rm = TRUE),
    rt_q10_all = quantile(rt_sec, 0.10, na.rm = TRUE),
    rt_q50_all = quantile(rt_sec, 0.50, na.rm = TRUE),
    rt_q90_all = quantile(rt_sec, 0.90, na.rm = TRUE),
    .groups = "drop"
  )

write_csv(desc_table, file.path(out_dir, "table_desc_stats.csv"))

# ---------------------------------------------------------------------------
# 2. Figure 1: Accuracy by block condition and advice status
# ---------------------------------------------------------------------------
acc_by_subj <- df |>
  group_by(participant_id, block_condition, cue_or_advice) |>
  summarise(acc = mean(accuracy, na.rm = TRUE), .groups = "drop")

acc_summary <- acc_by_subj |>
  group_by(block_condition, cue_or_advice) |>
  summarise(
    mean_acc = mean(acc, na.rm = TRUE),
    sd_acc = sd(acc, na.rm = TRUE),
    se_acc = if_else(n() >= 2, sd_acc / sqrt(n()), NA_real_),
    .groups = "drop"
  )

fig1 <- ggplot() +
  geom_jitter(
    data = acc_by_subj,
    aes(x = cue_or_advice, y = acc),
    width = 0.12,
    height = 0,
    alpha = 0.55,
    size = 2.0,
    colour = "#4C6A92"
  ) +
  geom_point(
    data = acc_summary,
    aes(x = cue_or_advice, y = mean_acc),
    size = 3.6,
    colour = "#1B2A41"
  ) +
  geom_errorbar(
    data = acc_summary |> filter(!is.na(se_acc)),
    aes(x = cue_or_advice, ymin = pmax(0, mean_acc - se_acc), ymax = pmin(1, mean_acc + se_acc)),
    width = 0.12,
    linewidth = 0.8,
    colour = "#1B2A41"
  ) +
  facet_wrap(~ block_condition, scales = "free_x") +
  scale_y_continuous(limits = c(0, 1), breaks = seq(0, 1, 0.2)) +
  labs(
    title = "Choice Accuracy by Block Condition and Advice Status",
    subtitle = subtitle_text,
    x = "Cue / Advice Status",
    y = "Mean Proportion Correct",
    caption = sprintf("Points = individual IDs (N = %d); dark point/bar = mean +/- 1 SE (when N >= 2).", n_subj)
  ) +
  theme_minimal(base_size = 12) +
  theme(
    strip.text = element_text(face = "bold"),
    panel.grid.minor = element_blank()
  )

ggsave(
  file.path(out_dir, "fig1_accuracy_by_condition.png"),
  fig1,
  width = 8.2,
  height = 4.6,
  dpi = 300
)

# ---------------------------------------------------------------------------
# 3. Figure 2: RT Quantiles (0.10, 0.50, 0.90) for Correct vs Error trials
# ---------------------------------------------------------------------------
rt_counts <- df |>
  group_by(block_condition, cue_or_advice, response_type) |>
  summarise(n_trials = n(), .groups = "drop")

rt_q <- df |>
  group_by(block_condition, cue_or_advice, response_type) |>
  summarise(
    n_trials = n(),
    q10 = quantile(rt_sec, 0.10, na.rm = TRUE),
    q50 = quantile(rt_sec, 0.50, na.rm = TRUE),
    q90 = quantile(rt_sec, 0.90, na.rm = TRUE),
    .groups = "drop"
  ) |>
  pivot_longer(
    cols = c(q10, q50, q90),
    names_to = "quantile_key",
    values_to = "rt_q_sec"
  ) |>
  mutate(
    quantile_prob = factor(
      recode(quantile_key, q10 = "0.10", q50 = "0.50", q90 = "0.90"),
      levels = c("0.10", "0.50", "0.90")
    ),
    cell_label = paste0(block_condition, "\n", cue_or_advice),
    n_reliability = if_else(n_trials < 10, "n < 10 (caution)", "n >= 10")
  )

# Cell-level trial count annotations for visual transparency
count_labels <- rt_counts |>
  mutate(
    cell_label = paste0(block_condition, "\n", cue_or_advice),
    y_pos = if_else(response_type == "Correct", Inf, Inf)
  ) |>
  group_by(cell_label) |>
  summarise(
    label_text = paste(paste0(response_type, " n=", n_trials), collapse = "\n"),
    .groups = "drop"
  )

fig2 <- ggplot(
  rt_q,
  aes(
    x = quantile_prob,
    y = rt_q_sec,
    colour = response_type,
    shape = response_type,
    group = response_type,
    linetype = n_reliability
  )
) +
  geom_line(linewidth = 0.85) +
  geom_point(size = 3.0) +
  geom_text(
    data = count_labels,
    aes(x = -Inf, y = Inf, label = label_text),
    inherit.aes = FALSE,
    hjust = -0.08,
    vjust = 1.25,
    size = 3.0,
    colour = "grey25"
  ) +
  facet_wrap(~ cell_label, nrow = 1) +
  scale_colour_manual(values = c("Correct" = "#1F6F8B", "Error" = "#C84B31")) +
  scale_linetype_manual(values = c("n >= 10" = "solid", "n < 10 (caution)" = "dashed")) +
  labs(
    title = "RT Quantiles (0.10, 0.50, 0.90) by Response Accuracy and Condition",
    subtitle = subtitle_text,
    x = "RT Quantile",
    y = "Response Time (seconds)",
    colour = "Response",
    shape = "Response",
    linetype = "Cell Count",
    caption = "Pooled across clean trials solely to visualise distributional shape (leading edge, median, tail). Dashed lines flag cells with fewer than 10 trials."
  ) +
  theme_minimal(base_size = 11.5) +
  theme(
    strip.text = element_text(face = "bold"),
    legend.position = "bottom",
    panel.grid.minor = element_blank()
  )

ggsave(
  file.path(out_dir, "fig2_rt_quantiles.png"),
  fig2,
  width = 10.0,
  height = 5.0,
  dpi = 300
)

# 4. Save R environment snapshot
writeLines(capture.output(sessionInfo()), file.path(out_dir, "r_session_info.txt"))
message("Saved descriptive table, figures, and outputs/r_session_info.txt.")

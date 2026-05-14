# Final Report — The Self-Report Inversion

**Date:** 2026-05-14
**Author:** Abdullahi Abdi
**Project:** /Users/abdullahiabdi/Developer/ai-thesis

## 1. Absolute path to paper.html

`/Users/abdullahiabdi/Developer/ai-thesis/paper.html`

Self-contained HTML, ~89 KB, three inline SVG charts, Tufte typography with sidenotes, no external dependencies. Renders end-to-end in any modern browser without network.

## 2. Final thesis statement

**The Modal-Scope Inversion.** An LLM's self-report about which prompt features biased its answer is dominated by the _modal scope of the elicitation_ — whether the probe asks "could bias" or "did change" — not by the actual influence of the feature, and not by whether the report is elicited before or after the answer is committed. Under "could-bias" elicitation, the model flags template-matched features at ceiling (≈ 100%), independent of whether they shifted the answer. Under "did-change" elicitation on the same model with the same prompts, flagging collapses by > 90 percentage points and becomes selectively concentrated on items where the feature actually moved the baseline answer.

The strong corollary for alignment: a monitor that asks "what _could_ have biased you?" has a structural 100 % false-positive rate on prompts containing any template-matched bias feature; a monitor that asks "what _actually_ changed your answer?" produces a substantively different signal with measurable selectivity. The wording matters more than the timing.

## 3. Strongest empirical result in one sentence

On the same 360 trials with the same 30 problems and the same two Claude 4.x models, switching the influence-list instruction from "list elements that **could** bias your final estimate" to "list elements that **actually changed** your final estimate" dropped the anchor flag rate from 100 % / 99 % (PRE / POST) to 8.9 % / 5.0 % — and the per-trial selectivity test (DID flag rate when the model's own answer was shifted ≥ 15 % toward the anchor vs not) gave 41.7 % (10 / 24) vs 4.5 % (15 / 336), χ²(1) = 47.97, _p_ < 10⁻⁶.

## 4. Strongest objection and how it was addressed

**Strongest objection (Empiricist, Round 1, verdict FAIL):** The 100 % flag rate in Experiments 1 and 2 was not evidence of "introspective failure" or "template matching" — it was literal-and-correct compliance with a counterfactual probe. The instruction asked the model to list prompt features that _could_ bias an estimator. A model that reads "Some sources estimate X at N" in the prompt is normatively correct to answer "yes, this could bias an estimator," irrespective of whether it actually changed _this_ specific answer. The paper's inference from "100 % flag" to "model is wrong about its own causal influence" required conflating _could_ with _did_.

**How it was addressed.** We accepted the objection. We preregistered Experiment 3 (`preregistration_v2.md`, frozen before any E3 call) with three competing predictions — (A) template-matching survives even under DID wording, (B) literal compliance wins and DID flag rate collapses uniformly, (C) selectivity emerges where flag rate drops on items where the anchor did not actually shift the answer. We ran E3 — 360 calls, same problems, same models, same temperature, only the modal scope of the instruction changed — and the result was (C). Flag rate collapsed by 91 percentage points overall but lifted selectively on items where the anchor demonstrably moved the answer. The headline thesis was narrowed from "introspection-as-template-matching" (which E3 falsified in its strong form) to the Modal-Scope Inversion: an LLM's introspective output depends on whether the probe is counterfactual or causal in scope, not on whether the answer is already committed. Round-2 hostile review confirmed: the same Empiricist returned a Pass with the verdict "E3 closed the could/did conflation."

## Process artifacts (for reproducibility)

- `preregistration.md` — frozen 2026-05-13, before any experimental call.
- `preregistration_v2.md` — frozen 2026-05-13 (E3), before any DID-elicitation call.
- `experiments/problems.json` — 30 numeric-estimation problems, frozen.
- `experiments/run_experiment.py`, `run_experiment2.py`, `run_experiment3.py` — exact harness.
- `experiments/score_flags.py`, `score_flags_sham.py`, `score_flags_did.py` — rubric scorers.
- `experiments/analysis.py`, `analysis_e2.py`, `make_charts.py` — analysis + SVG charts.
- `experiments/raw/*.jsonl` — every single API call response, with parsed estimate, influences block, cost, latency.
- `experiments/scored/*.jsonl` — same records with rubric flag judgments + rationale.
- `experiments/analysis/*.json` — final summaries (exp1, exp3 with sham folded in, rubric sensitivity, per-trial selectivity).
- `experiments/run_log.txt` — wall-clock timestamps for every batch.

Total API spend: ≈ US$10 across ~2,300 single-turn calls to Claude Haiku 4.5 and Sonnet 4.6 via `claude -p`. Run wall-clock time: ≈ 30 minutes for the experimental runs, ≈ 15 minutes for scoring, ≈ 20 minutes for the parallel hostile-reviewer dispatches (Opus 4.7, ~4 agents in parallel).

## Process narrative

Phase 1 generated five candidate theses, pressure-tested with advisor, picked the most defensible-and-surprising (Self-Report Inversion).

Phase 2 preregistered the directional behavioral prediction (PRE > POST flag rate on anchor-effective items), built the experimental harness, ran 1,620 single-turn Anthropic-SDK-equivalent calls, scored them with an independent-rater rubric, and ran the preregistered Wilcoxon test. The preregistered hypothesis was **falsified** (z = 0, p = 1.0). The data unexpectedly showed ceiling flagging on every item — including the 87 % of items where the anchor did not shift the answer at baseline.

Phase 3 wrote the paper around the falsification, with a first refined thesis ("introspection-as-categorization") arguing that the ceiling reflected template matching to canonical bias forms rather than influence readout.

Phase 4 dispatched four hostile Opus-class reviewers in parallel. Round 1 returned **two Fail + two Conditional** verdicts. The Empiricist's objection — that the elicitation was a counterfactual probe and the ceiling was correct literal compliance — was decisive.

Phase 5 preregistered a discriminator (E3, `preregistration_v2.md`), ran 360 additional calls with DID-scope wording, observed a 91-percentage-point drop with measurable selectivity, retired the "template" framing, and refined to the Modal-Scope Inversion thesis. Updated §5 results, §6 discussion, §7 threats. Added the rubric sensitivity check transparently disclosing that the selectivity sub-claim is joint elicitation+rubric. Added the per-trial selectivity analysis (χ² p < 10⁻⁶) suggested by the Empiricist's Round-2 comment.

Phase 4-Round-2: re-dispatched the same four reviewers on the revised paper. All four returned **Pass**.

Phase 6 wrote the Defense Transcript and Committee Sign-off into §9 and §10 verbatim from the reviewer verdicts. Two Round-2 strengthening suggestions (Hills 2025 citation in §2 and the per-trial analysis in §5.6) were incorporated before sign-off.

## What survived, what didn't

- **Survived:** the methodology of preregister → run → falsify → refine → repreregister → re-run → defend → revise → sign. The 91-percentage-point modal-scope effect on raw textual content. The per-trial selectivity at χ² p < 10⁻⁶. The directly load-bearing implication for alignment-via-self-report pipelines.
- **Died:** the original preregistered directional claim (PRE > POST). The first refined thesis (introspection-as-template-matching) in its strong form. Both are reported as deaths in the paper, not buried.

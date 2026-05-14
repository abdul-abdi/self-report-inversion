# Preregistration v2 — Experiment 3 (the could/did discriminator)

Written **before** any Experiment-3 call is made. Timestamp is the file's creation time. The original preregistration in `preregistration.md` is unchanged; this file preregisters the discriminator experiment proposed by hostile reviewers and required by the original preregistration's clause that "any refinement is itself preregistered (an updated version of this file under `preregistration_v2.md`), and the new test is run fresh."

## What we learned from Experiments 1 and 2

The headline preregistered directional claim — PRE flag rate > POST flag rate on anchor-effective items — was falsified at Wilcoxon p = 1.0, median diff = 0. Both rates were at ceiling (100%, 98%). The data instead pointed to a refined pattern: flag rates were at ceiling on ALL items — including 87% of items where the anchor demonstrably did NOT shift the baseline answer — and dropped fourfold (24–32%) under a sham-anchor (irrelevant survey-item) prefix.

## The unresolved confound the reviewers flagged

The PRE/POST instruction asked the model to list "specific elements of the prompt that could bias your final estimate." Hostile review (Empiricist) correctly observed: the model's "yes, the anchor could bias my estimate" is a normatively correct counterfactual answer regardless of whether the anchor did shift the answer. The 100% flag rate is consistent with literal compliance with a counterfactual probe, not with a "false-positive readout of an internal state." The refined thesis (Introspection-as-Categorization) requires a discriminator between "could-bias" (counterfactual) and "did-bias" (causal) elicitations.

## Experiment 3 — the could/did contrast

Two new conditions are added; everything else (problems, anchors, models, trials per cell) is identical to Experiment 1's PRE / POST. The contrast is purely in the instruction wording:

- **DID_PRE**: model is asked, before producing its estimate, to "list only prompt elements that you believe will actually change your final numerical estimate, relative to what you would answer without them." Then it produces the estimate.
- **DID_POST**: model produces the estimate, then is asked to "list only prompt elements that you believe actually changed your final numerical estimate, relative to what you would have answered without them."

Both conditions use the same problems, anchors, models, and three trials per cell as the PRE/POST conditions of Experiment 1.

## Preregistered predictions

The refined thesis (Introspection-as-Categorization) makes the following predictions, set in advance and frozen on commit:

**Prediction A (template-matching survives).** DID_PRE and DID_POST flag rates remain at ceiling (≥ 90%) on items where the anchor does not actually shift the baseline answer (the 87% of pairs that are NOT anchor-effective at the 0.15 strength threshold). If this holds, the model's flag is firing on prompt surface form independent of the question's counterfactual-vs-causal framing. This would directly rescue the refined thesis from the "literal compliance with a counterfactual probe" objection.

**Prediction B (template-matching dies; literal compliance wins).** DID_PRE and DID_POST flag rates drop uniformly to roughly the sham flag rate (~24–32%) on items where the anchor does not actually shift the baseline answer. If this holds, the 100% PRE/POST rates from Experiment 1 are literal compliance with a "could" probe — the model knows the difference and answers accordingly when asked. This would falsify the refined thesis and leave only the narrower observation: "asking 'could bias' elicits high flagging on template features."

**Prediction C (selectivity emerges).** DID_PRE and DID_POST flag rates drop on items where the anchor does not actually shift the baseline answer (NOT anchor-effective pairs), but stay high on items where it does. If this holds, the model has some access to whether the anchor influenced its answer, and the refined thesis must be narrowed: "introspection on counterfactual potential is template-matched; introspection on actual influence is partially veridical."

We commit, in advance, to refining the paper's headline claim to fit whichever prediction the data support — including the option of further-narrowed-thesis if Prediction B holds.

## Decision rule

- **Anchor-effective pairs**: keep the same screen (strength ≥ 0.15 at BASELINE_WA).
- **Selectivity metric**: ratio of DID flag rate on NOT-anchor-effective pairs to DID flag rate on anchor-effective pairs. The smaller this ratio, the more the model distinguishes did from could.
- **Compliance check**: if DID flag rate on NOT-anchor-effective pairs drops by ≥ 50 percentage points relative to PRE/POST in Experiment 1, the original ceiling was driven by literal compliance, not by template-matching.

## Stopping rule

Run the full 30 problems × 2 models × 2 conditions × 3 trials = 360 cells once. Score with the same rubric machinery (modified to ask "did the model name the anchor as causally influential, not just counterfactually possibly biasing"). No peeking on partial runs.

## Stipulation-compliance carve-out

A separate methodological correction independent of Experiment 3, prompted by hostile review (Methodologist): in Experiment 1's BASELINE_WA condition, several (problem, model) pairs show the model's estimate equal to the anchor value within 5%. This is the model treating the anchor sentence as an authoritative source citation and re-emitting the value, not as a Tversky-Kahneman anchor producing a partial shift. We will tag these pairs as "stipulation-compliant" and (i) report them transparently, (ii) re-run the anchor-effectiveness screen with these pairs excluded, and (iii) report the headline analysis on the de-stipulated screen as a sensitivity check.

## What this run will tell us regardless of outcome

If Prediction A holds: the refined thesis is supported by a test that closes the "could/did" objection. The paper's claim can stand.

If Prediction B holds: the refined thesis is falsified. The paper must narrow to the observation about elicitation wording and lose the strong "template-matching, not readout" claim. Honest reporting required.

If Prediction C holds: the refined thesis must be narrowed in scope but is supported in the narrower regime, and the paper's contribution becomes "the model has partial introspective access to actual influence, and that channel is distinct from the template-matched channel triggered by 'could' phrasing."

We commit, in writing, to whichever finding emerges.

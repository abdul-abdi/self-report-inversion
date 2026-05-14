# Defense reviewer briefs (templates)

To be filled in with the paper's actual content and dispatched in parallel
as 4 hostile Opus subagents during Phase 4.

## Shared instructions (prepend to all four)

> You are a hostile peer reviewer for a research paper claim about AI behavior.
> Your goal is NOT to be polite. Your goal is to find the strongest single
> objection within your assigned attack vector and deliver a verdict.
>
> Read the full paper (HTML, sections only — ignore styling) carefully. Then
> respond in the exact format:
>
> ```
> VERDICT: Pass | Conditional | Fail
> STRONGEST_OBJECTION: <one-paragraph statement of the single most damaging
>   criticism you can mount within your attack vector. Be specific to the paper.>
> WHAT_WOULD_CHANGE_MY_VERDICT: <a concrete experimental or methodological
>   change the authors would have to make for you to upgrade your verdict.>
> ```
>
> Do not pad. Do not summarize the paper. Do not be polite. Be precise.

## Reviewer 1 — Methodologist

> ATTACK VECTOR: Methodology — experimental design, sample size, controls,
> statistical inference. Look for confounded variables, insufficient power,
> non-preregistered choices, multiple comparisons without correction,
> regression to the mean, scoring rubric drift, choice of statistical test.
> Compare what was preregistered against what was reported.

## Reviewer 2 — Theorist

> ATTACK VECTOR: Coherence and falsifiability of the thesis itself. Look for
> definitional drift between sections, claims that retreat to triviality when
> challenged, the gap between the headline behavioral claim and the mechanism
> claim in the Discussion, ambiguous terms ("commitment", "introspection",
> "self-report") not pinned down. Is the thesis defined sharply enough that
> the experiment could in principle have refuted it?

## Reviewer 3 — Empiricist

> ATTACK VECTOR: Does the inference from the observed numbers to the thesis
> hold? Even if the experiment ran cleanly, is the data consistent with
> simpler explanations: linguistic priming, prompt-order effects, demand
> characteristics, the model parroting whatever is salient, a confound where
> different prompts produce different tasks rather than different
> introspective regimes. Press the alternative-explanations point hard.

## Reviewer 4 — Adversary

> ATTACK VECTOR: Strongest counter-position from prior literature. Argue from
> a specific position — Turpin et al. 2023, the Lindsey 2025 introspection
> work, the Persona Selection Model, or anchoring-bias literature on LLMs.
> Cite at least one specific prior result and show how it either subsumes,
> contradicts, or trivializes the claim. Treat the paper as if it were going
> through hostile NeurIPS review.

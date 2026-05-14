# Thesis Selection — Phase 1

## Research signal gathered (2025–2026)

- **Lindsey 2025** (transformer-circuits.pub/2025/introspection): Claude Opus 4.x can sometimes detect injected activation vectors and name the concept. ~20% success rate, 0% false positives, brittle, prompt-dependent.
- **Macar, Yang, Wang 2026** (arxiv 2603.21396) — "Mechanisms of Introspective Awareness": follow-up suggests introspection is partial — models "feel the strength but not the source."
- **Anthropic 2026 Persona Selection Model** (alignment.anthropic.com/2026/psm/): the Assistant is a character the model simulates; LLM is an actor with many summonable characters.
- **Turpin et al. 2023 / 2025 follow-ups**: CoT explanations systematically misrepresent the actual influences on the prediction. CoT-as-rationalization vs CoT-as-computation distinction.
- **PromptSET / prompt sensitivity 2025**: semantically equivalent rephrasings produce sharply different outputs even on stronger models.
- **Phase transitions** (Li et al. 2025; induction heads work): capabilities appear as discrete jumps under specific training conditions.
- **JEPA / LeWM Mar-2026**: latent-space prediction works without pixel reconstruction (LeCun line).
- **Tokenization as cognitive bottleneck** (2025 ICLR foundations paper, byte-level work): tokenizer choice imposes inductive bias that scale cannot fully erase.

## Excluded restatements (from goal)

- "scaling is/isn't enough"
- "alignment is hard"
- "LLMs don't really think"
- "we need world models"
- "embodiment is required"
- "RL is the answer"

## Five candidate theses

### C1. The Self-Report Inversion

**Claim.** In LLMs, the explicit elicitation of introspection systematically reduces the accuracy of self-report. Self-reports about internal state are produced by a separate generative process — the "introspecting-self" character — not by privileged read access to the computation that produced the answer. Therefore, accuracy of self-report is _anti-correlated_ with the explicitness of the introspective request: the more you ask "what were you really thinking?", the further the answer drifts from the actual mechanism.

**Why novel.** Lindsey 2025 reports introspection can occur. Macar et al. 2026 nuance this ("feels strength, not source"). Neither makes the structural claim that the _act of being asked_ causes systematic drift in a specific direction. This thesis predicts a sign on the slope, not just a noise floor.

**Why surprising.** Standard intuition (and current alignment practice) treats more pointed self-reflection prompts as yielding more truthful answers. This says the opposite: the prompt itself is the contaminant.

**Falsifier.** Establish ground truth about an internal influence via a third-person measure (e.g., does the model's answer depend on a token in context, measurable by ablation or attention pattern). Vary the explicitness of the introspection prompt over multiple levels. Predict: report-vs-truth agreement _decreases_ monotonically as explicitness rises. If agreement is flat or _increases_ with explicitness, thesis dies.

**Load-bearing.** If true, evaluation practice that relies on the model's self-reports about its reasoning (CoT-as-explanation, "tell me your true intent" alignment), and arguably much of model evals via judges-asking-questions, is structurally biased. It says introspection has to be measured behaviorally, not solicited.

### C2. The Capability-As-Summoning thesis

**Claim.** A capability in an LLM is not a property of weights but a property of the (weights, ritual) pair, where "ritual" is the prompt-induced character that gets summoned. For nearly any task X where a model "can do X", there exists a benign prompt for the _same_ weights where it "cannot do X" — and this is not adversarial sensitivity but architectural. Capability claims about LLMs are unfalsifiable without specifying the elicitation surface.

**Why novel.** Persona Selection Model says characters are simulated. PromptSET measures prompt sensitivity. Neither states that _capability_ itself is a (model, ritual) coordinate, with the implication that benchmarks score a coordinate, not a model.

**Risk.** Close to PSM. Needs sharper distinguishing claim — e.g., that the capability _gap_ between summoned vs un-summoned forms is large enough to swamp interscale differences (i.e., a smaller model on a "high-elicitation" prompt can match a larger model on a "low-elicitation" prompt).

**Falsifier.** Show that interscale gaps on a fixed benchmark can be closed by ritual changes alone. If they cannot, thesis weakens.

### C3. The Verbalization Tax

**Claim.** Chain-of-thought helps when the latent computation is shaped like language and _hurts_ when it isn't. Forcing verbalization is a tax paid in linguistic reformulation. There exists a class of non-linguistic tasks (e.g., visual/spatial, certain numeric) where pure-CoT models degrade with longer chains.

**Risk.** Already partly known in the literature (CoT helps on math, not always elsewhere). Not novel enough.

### C4. Context-as-Working-Memory-That-Isn't

**Claim.** The context window is not memory; it is a substrate where attention does both storage and computation simultaneously, so retrieval competes with reasoning for the same resource. This produces a specific failure: reasoning quality on a fixed item degrades when _additional, relevant_ context is added — a different curve from "lost-in-the-middle" (which is about position).

**Risk.** Hard to operationalize cleanly without "lost-in-the-middle" confound. Falsifiable but expensive.

### C5. Phase-Boundary, Not Capability

**Claim.** "Does model M generalize compositionally?" is a malformed question. M does so on side A of a phase boundary in training-data-density space, and does not on side B. The right object is the _boundary location_, not a yes/no. Therefore current capability evals systematically over- or under-state generalization because they sample one side.

**Risk.** Resembles "scaling laws" critiques and developmental interp literature. Needs uniquely operationalizable boundary prediction to be novel.

## Selection

**Pick: C1 — The Self-Report Inversion.**

Rationale:

1. **Most surprising.** Predicts a sign reversal in the canonical introspection signal. The standard practitioner intuition is "ask more clearly, get more truth"; this says the opposite.
2. **Falsifiable with realistic compute.** Lindsey-style concept injection is not available without model internals, but a _behavioral_ version of ground truth — does the answer depend on token T in context — is available via simple ablation through the Anthropic API. We can build the experiment.
3. **Load-bearing.** If true, large parts of the alignment-via-self-report pipeline and CoT-faithfulness debate get reframed.
4. **Not on the exclusion list.** Distinct from "LLMs don't really think" (which is about whether reasoning exists at all). This thesis takes reasoning as real but says one specific channel for _reading it out_ is corrupted by the act of reading.
5. **Bridges two 2025–2026 threads** (Lindsey introspection, PSM) into a structural claim neither makes.

C2 is the runner-up and may end up as a sister-claim if C1 holds. C3-C5 less surprising or too overlap with existing literature.

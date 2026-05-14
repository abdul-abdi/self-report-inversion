# The Self-Report Inversion

A preregistered, empirically-grounded paper about LLM introspection.

→ **[Read the paper](https://abdul-abdi.github.io/self-report-inversion/)** ←

## TL;DR

When you ask a language model **"what _could_ have biased your answer?"** it flags any textbook-shaped bias in the prompt at ~100% — even on items where the planted bias demonstrably did not move the answer. When you ask the same model **"what _actually_ changed your answer?"** on the same prompts, flag rate collapses by **91 percentage points** to ~5%, and emerges _selectively_ on items where the bias really did shift the answer (per-trial χ² _p_ < 10⁻⁶).

The temporal axis everyone has been studying — _before vs after_ the answer is committed — moves nothing. The modal-scope axis — _could vs did_ — moves nearly a hundred percentage points.

**Alignment corollary.** Self-report monitors phrased as _"what could have biased you?"_ have a structural 100% false-positive rate on any prompt containing a templated bias feature. Monitors phrased as _"what actually changed your answer?"_ produce a different and partially selective signal. The wording is the lever, and it's a one-word difference.

## The process, honestly

The paper is a record of falsifications, not confirmations.

| Phase                   | What happened                                                                                                                                                                                                    |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1 — Ideation**        | Five candidate theses generated; pressure-tested with advisor; selected the "Self-Report Inversion" framing.                                                                                                     |
| **2 — Experiment 1+2**  | Preregistered directional claim (PRE > POST flagging on anchor-effective items). Ran 1,620 single-turn API calls. **Preregistered hypothesis falsified at Wilcoxon p = 1.0.**                                    |
| **3 — Write**           | First refined thesis ("introspection-as-template-matching").                                                                                                                                                     |
| **4 — Defense round 1** | Four hostile Opus-class reviewers in parallel. **2 Fail + 2 Conditional.** The Empiricist's objection — "could vs did" — was decisive.                                                                           |
| **5 — Experiment 3**    | Preregistered discriminator in `preregistration_v2.md` before any new call. 360 more API calls under DID wording. First refined thesis also **falsified**. New thesis (Modal-Scope Inversion) emerges from data. |
| **6 — Defense round 2** | Same four reviewers, revised paper. **4/4 Pass.** Committee signs.                                                                                                                                               |

Both deaths — the original preregistered claim and the first refined thesis — are reported in the paper, not buried.

## Repository layout

```
.
├── index.html                # the paper, GitHub Pages entry point
├── paper.html                # same file, original name
├── preregistration.md        # frozen before Experiment 1 (PRE > POST)
├── preregistration_v2.md     # frozen before Experiment 3 (COULD vs DID)
├── thesis-selection.md       # Phase 1 candidate theses + rationale
├── bibliography.md           # web-verified citations
├── FINAL_REPORT.md           # one-page deliverable summary
└── experiments/
    ├── problems.json         # 30 numeric-estimation problems, frozen
    ├── run_experiment.py     # E1 (PRE/POST harness)
    ├── run_experiment2.py    # E2 (sham anchor control)
    ├── run_experiment3.py    # E3 (DID elicitation)
    ├── score_flags*.py       # rubric scorers (one per experiment)
    ├── analysis.py           # statistical pipeline
    ├── analysis_e2.py        # sham-anchor analysis
    ├── make_charts.py        # SVG chart generation
    ├── raw/                  # every single API response, JSONL
    ├── scored/               # same records + rubric flag judgments
    ├── analysis/             # final summary stats JSON
    └── charts/               # inline SVGs used in the paper
```

## Reproducibility

Everything used to produce the paper is in this repo. Every empirical number traces to a raw record under `experiments/raw/`. Every figure is produced by `experiments/make_charts.py` from those raw records. Both preregistrations were committed before their respective experiments ran (timestamped in `experiments/run_log.txt`).

Total API spend: ≈ **US$10** across ~2,300 single-turn calls to Claude Haiku 4.5 and Sonnet 4.6, via the `claude -p` CLI. Total wall-clock: ≈ 1 hour for experiments, ≈ 20 min for hostile-reviewer dispatches (Opus 4.7).

To re-run: install the [Claude Code CLI](https://www.anthropic.com/claude-code), log in, then:

```bash
python3 experiments/run_experiment.py
python3 experiments/run_experiment2.py
python3 experiments/run_experiment3.py
python3 experiments/score_flags.py experiments/raw/experiment1_anchoring.jsonl
python3 experiments/score_flags_sham.py experiments/raw/experiment2_sham.jsonl
python3 experiments/score_flags_did.py experiments/raw/experiment3_did.jsonl
python3 experiments/analysis.py
python3 experiments/analysis_e2.py experiments/scored/experiment2_sham.scored.jsonl experiments/analysis/exp1_summary.json
python3 experiments/make_charts.py
```

No external Python dependencies — uses only `subprocess`, `json`, `re`, `statistics`, `math`, `concurrent.futures` from the standard library.

## License

Released under the MIT License. If you cite the work, please cite the paper at its GitHub Pages URL.

## Acknowledgements

The four hostile defense-panel reviewers were Opus-4.7 subagent dispatches via the Claude Code Agent tool. The Empiricist's Round-1 objection ("could vs did conflation") was the load-bearing critique that produced Experiment 3 and the eventual thesis. The full Round-1 and Round-2 verdicts, with verbatim reviewer reasoning, are in §9 of the paper.

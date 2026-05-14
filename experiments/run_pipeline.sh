#!/bin/zsh
# Post-experiment pipeline: score E1, score E2, analyze, generate charts.
# Called once both experiments are confirmed complete.
set -e

cd "$(dirname "$0")/.."

echo "== Score E1 =="
python3 experiments/score_flags.py experiments/raw/experiment1_anchoring.jsonl

echo "== Score E2 (sham) =="
python3 experiments/score_flags_sham.py experiments/raw/experiment2_sham.jsonl

echo "== Analyze E1 =="
python3 experiments/analysis.py experiments/scored/experiment1_anchoring.scored.jsonl

echo "== Analyze E2 (sham) — additive update to summary =="
python3 experiments/analysis_e2.py experiments/scored/experiment2_sham.scored.jsonl experiments/analysis/exp1_summary.json

echo "== Generate charts =="
python3 experiments/make_charts.py

echo "Pipeline complete."
ls -la experiments/analysis/ experiments/charts/

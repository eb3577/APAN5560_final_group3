# Reproduce the local model comparison

Use this branch's Step Five evaluation code. The underlying pipeline snapshot was `db7225b`. The comparison runner imports the repository's existing generation and scoring modules. It reads the parent Step Five directory's `pairs.jsonl` and `metadata.json`, then supplies the candidate model the exact retrieved passage already recorded for each case.

In the repository's Python environment, point `GENERATION_MODEL` to the local Hugging Face snapshot directory for `Qwen/Qwen2.5-1.5B-Instruct` at revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. From the repository root, run the following with absolute paths to the Step Five directory and candidate snapshot.

```sh
export GENERATION_MODEL=/absolute/path/to/candidate/snapshots/989aa7980e4cf806f80c7fef2b1adb7bc71aa306
export GENERATION_DEVICE=mps
export GENERATION_MAX_NEW_TOKENS=128
export HF_HUB_OFFLINE=1
step_five="$PWD/test and comparison"
python "$step_five/model_comparison/compare_generators.py" \
  "$step_five" "$step_five/model_comparison/paired_drafts.jsonl" \
  --candidate Qwen/Qwen2.5-1.5B-Instruct --question-ids Q01 Q03
```

The original drafts were saved during the Step Five pilot and reused. The runner records the candidate initial drafts, citations, readability scores, and generation times. Manual ratings follow the parent directory's rubric. The run does not evaluate readability revision with the candidate.

# Evaluation — Peiqi

Add reviewed test questions to `questions.jsonl` with a question ID, question,
reference answer/source, dataset and split. Keep test answers out of retrieval
and inspect overlap. OneStopEnglish is for readability, not medical evidence.

Compare baseline and improved answers for the same questions, levels and source
context. Record model/settings, retrieved IDs, both answers, readability scores,
revision attempts and latency. `result_template.json` is a starting format.

Review source support, relevance, clarity and audience fit. For revisions, also
check that the meaning and citations are preserved. Agree on a scoring scale
before evaluating, and report failures as well as successes. Use null with a
reason for unavailable metrics; readability scores alone do not prove accuracy.

Save local outputs under `results/`; put the final findings in the report.

## Local pilot

The pilot uses three newly worded, MedlinePlus-referenced questions at all
three levels. The same initial draft and retrieved passage feed each pair.
This isolates readability revision. Reranking is disabled in both modes.

After installing the retrieval dependencies and building the index as
described in [Step 2](../step-2/README.md), run:

```sh
python -m scripts.run_evaluation
python -m pip install matplotlib
python -m scripts.plot_evaluation evaluation/results
```

Review each answer using [the rubric](rubric.md). The raw output preserves the
retrieved text, source URL, model settings, draft and revised scores, and
revision time. SMOG estimates from short text should be treated as exploratory.

The recorded pilot used Apple GPU generation (`GENERATION_DEVICE=mps`, FP16)
and a shared cap of 128 new tokens per generation call
(`GENERATION_MAX_NEW_TOKENS=128`). The default CPU runner uses the existing
FP32 backend. Record device and token settings when repeating the comparison.

[Step Five reports and results](../test%20and%20comparison/REPORT.md) include the original pilot, additional validation, and generator comparison.

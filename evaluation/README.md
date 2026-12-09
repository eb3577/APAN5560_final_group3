# Evaluation — Peiqi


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

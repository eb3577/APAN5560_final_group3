# Step Five · Local RAG comparison

## Design

The pilot evaluated three newly worded questions at Simple, Standard and Advanced, yielding nine pairs and 18 answer reviews. Each pair used the same question, top MedlinePlus passage, and Qwen initial draft. The improved mode ran the repository's readability revision loop on that draft. Reranking was off for both modes. The local Apple GPU run used FP16 and a 128-new-token cap per generation call. Repository snapshot: `db7225b`.

Reference topics are [Migraine](https://medlineplus.gov/migraine.html), [Anemia](https://medlineplus.gov/anemia.html), and [Sleep Apnea](https://medlineplus.gov/sleepapnea.html). These pages overlap with the retrieval corpus by design. The questions were not among the five Step 2 retrieval probes.

## Results

| Measure | Baseline | Improved |
| --- | ---: | ---: |
| Answered | 9/9 | 9/9 |
| Readability target met | 3/9 | 3/9 |
| Simple target met | 0/3 | 0/3 |
| Standard target met | 1/3 | 1/3 |
| Advanced target met | 2/3 | 2/3 |
| Factual accuracy, mean out of 2 | 0.78 | 0.78 |
| Relevance, mean out of 2 | 1.44 | 1.44 |
| Citation support, mean out of 2 | 1.00 | 1.00 |

The revision loop made 12 attempts across six off-target drafts. Two returned answers changed. One change was typographic. The Standard sleep apnea answer moved from Flesch–Kincaid grade 11.64 to 11.45, but it still failed the combined grade and terminology rule and retained an airflow error. The reported manual rubric scores were unchanged. The median additional revision time among the six pairs that attempted revision was 21.35 seconds on this machine.

## Interpretation

This pilot found no increase in target attainment or manual quality scores. Some answers omitted requested material or contained unsupported claims even with a valid citation. Several appeared cut off at the shared token limit. The small sample, a single reviewer, overlap between reference pages and the corpus, and the shared length cap limit generalization. SMOG values were available for these pairs and were estimated on short answers.

## Files

- [Pilot questions](../evaluation/questions.jsonl) and the [rubric](../evaluation/rubric.md) define the pilot.
- `pairs.jsonl` and `metadata.json` preserve paired answers, evidence and settings.
- `manual_review.csv`, `summary.json` and `readability_comparison.png` record the results.
- See the [evaluation instructions](../evaluation/README.md) for commands and the [validation report](VALIDATION.md) for the additional run. The [generator comparison](model_comparison/REPORT.md) evaluates the 0.5B and 1.5B models.

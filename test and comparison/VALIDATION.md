# Step Five · Additional validation

## Independent audit of the original pilot

All nine expected pairs and 18 manual reviews were present and unique. The evidence text and source URLs matched the frozen chunk file. All 18 answer citations resolved to the evidence supplied for that pair. A fresh calculation reproduced the Flesch–Kincaid grades, SMOG grades, word and sentence counts, and the combined readability decisions. The recalculated aggregates matched the plot inputs. Baseline and improved each met the target in 3 of 9 cases.

A resolving citation identifies a passage. The manual review checks whether that passage supports the answer's claims.

## Additional question

A separate run tested a newly worded [kidney stone symptoms question](https://medlineplus.gov/kidneystones.html) in all three levels, with the original pilot's models, top-one retrieval, token limit and revision settings. Reference key points were also checked against the [NIDDK symptom list](https://www.niddk.nih.gov/health-information/urologic-diseases/kidney-stones/symptoms-causes).

| Level | FK baseline → revised | SMOG baseline → revised | Target met |
| --- | --- | --- | --- |
| Simple | 15.07 → 10.95 | N/A → 12.69 | 0 → 0 |
| Standard | 7.22 → 7.22 | 9.61 → 9.61 | 0 → 0 |
| Advanced | 8.46 → 8.47 | 10.61 → 10.61 | 0 → 0 |

The Simple rewrite lowered the estimated grade by 4.12 points and still exceeded the grade ceiling of 7.5. It introduced claims beyond the cited passage and ended mid-sentence. Its factual accuracy and citation support scores each fell from 2 to 1. Standard and Advanced remained below their configured grade ranges.

Across both runs, each mode met the target in **3 of 12** cases. The added question is a separate validation run, so the original chart remains a visualization of the nine-pair pilot. Four questions and one reviewer provide exploratory evidence.

The audit is reproducible with `python validate_results.py <results-directory> <medlineplus-chunks-json>` in an environment with textstat 0.7.13. For the original pilot, add `--questions evaluation/questions.jsonl` when running from the repository root. The additional run's inputs, answers, rubric scores, and audit are in `additional_validation/`.

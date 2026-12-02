# Local generator comparison

The comparison used two existing pilot questions (migraine symptoms and obstructive sleep apnea) at three reading levels. Each pair shared the saved MedlinePlus passage, original level prompt, greedy decoding, 128-token generation cap, and Apple GPU FP16 backend. The test compared initial drafts. Readability revision was outside this run.

| Measure | Qwen2.5-0.5B-Instruct | Qwen2.5-1.5B-Instruct |
| --- | ---: | ---: |
| Answered | 6/6 | 6/6 |
| Readability target met | 2/6 | 3/6 |
| Factual accuracy (mean out of 2) | 0.67 | 1.00 |
| Relevance (mean out of 2) | 1.33 | 1.67 |
| Citation support (mean out of 2) | 1.00 | 1.00 |
| Median observed generation time (seconds) | 12.77 | 143.12 |

The 1.5B model reached the Simple and Standard targets for sleep apnea where the 0.5B model missed both. It missed the Advanced target for that question where the 0.5B model passed. The 1.5B model also produced unsupported details, and some answers ended mid-sentence. The manual rating for every 1.5B answer was 1/2 for citation support.

The 1.5B model is a candidate when answer relevance and readability matter more than local response time. There is insufficient evidence for a default switch from this six-pair, single-reviewer test. Generation times were collected in separate runs and include first-call overhead, so they are observed local timings.

Model revisions, raw answers and evidence, candidate ratings, and aggregate results are in this folder. Original ratings are in the parent Step Five folder. See [reproduction commands](REPRODUCE.md).

# MEDIID research evaluation: expanded synthetic benchmark

## Held-out evidence validation

The [held-out run](../evaluation/results/heldout_validation_results.json) uses eight new synthetic questions (four factual, four expected to abstain, including conflicting measurements and a treatment request). Development tests use separate records. On the four answerable cases, Hybrid Recall@1, @3 and @5 were 100%. No foreign patient's document appeared in the returned rankings (0/8 queries).

| Pipeline | Exact value | Factual | Citation correct | Literal support | Unsupported units | Abstention (all / unanswerable) | Mean / P95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Raw FLAN | 0% | 0% | 0% | 0% | 100% | 50% / 0% | 5,563 / 33,401 ms |
| Raw Qwen | 25% | 75% | 25% | 50% | 50% | 62.5% / 50% | 5,317 / 30,911 ms |
| Validated Qwen application path | 50% | 75% | 75% | 100% | 0% | 87.5% / 100% | 1,279 / 5,167 ms |

The validated path is not raw model performance: it can refuse before generation or return cited extractive fallback. The row contains three scorable answer units and four expected abstentions; one answerable case also abstained. Raw timings add the separately measured shared retrieval latency to model latency; the validated timing measures the application call directly. The runs shared CPU with other processes, so wall-clock values are not a hardware benchmark. Literal support is not clinical entailment, and the small fixture cannot establish clinical safety.

## Why retrieval recall and generation accuracy diverged

The preserved FLAN-T5-small run passed **all** expected sources to generation for 20/20 answerable dense and hybrid cases, but the model missed 16/20 in each. BM25 missed some required evidence in 2/20 and also failed on 16/18 with complete evidence. This separates missing retrieval from failure to use retrieved evidence.

- **Truncation was ruled out on this fixture.** Re-tokenizing every exact original FLAN prompt gave maximum input lengths of 79 (no context), 259 (BM25), 266 (dense), and 265 (hybrid), all well below 512. The model used greedy decoding with a 96-new-token cap. Most observed failures were short wrong spans, not cut-off long answers.
- **Evidence ordering and distractors mattered on some examples, not all.** The original benchmark concatenated ranked chunks with spaces, without record labels or explicit units in the instruction. In the gold-only replay, the January atorvastatin answer switched from the unrelated `108` to `10`, still missing `mg`. March potassium still returned `139` instead of `4.2 mmol/L` with only the correct document. The previously correct fasting-glucose response became wrong under gold-only context. Less context is not uniformly better.
- **Output selection and formatting both contributed.** All five comparison items failed in every original mode. The model often emitted one value instead of both, selected a neighboring measurement despite the correct source being ranked first, or dropped units (`81` instead of `81 mg`). The unchanged factual scorer requires all expected bounded values/aliases and the correct order for comparisons. Exact matching is stricter and can reject semantically correct phrasing; e.g., “Childhood bronchial asthma” meets the factual key but not the exact string “Asthma.”
- **Citation metrics are not model citation counts.** The original prompt did not request numbered citations; neither dense nor hybrid produced bracketed citation markers. Those saved citation scores therefore came from literal provenance tracing. In the new run, the prompt requests citations, but the same scorer still records literal tracing where the model emits none.

The five gold-only probes are retrospective diagnostics, not prompt-training examples. FLAN's small encoder-decoder architecture is a plausible capability limitation, but these observations do not causally isolate parameter count. See [the recorded diagnosis](../evaluation/results/generation_diagnostics.json).

## Preserved a4b8cfd baseline

One local run with FLAN-T5-small (Transformers/PyTorch), 25 prompts per mode, 100 scored generations plus warm-up. All modes used the same prompt template, 512 input tokens, a 96-token generation cap, and greedy decoding. Only the evidence changed: none, or the top five chunks from the named retriever. This intentionally bypasses the application's extractive fallback to isolate the model's actual behavior. No hosted credentials were configured; a live second-model comparison was not run.

## Retrieval only

| Mode | Recall@1 | Recall@3 | Recall@5 |
|---|---:|---:|---:|
| No context | — | — | — |
| BM25 | 72.5% | 90% | 90% |
| Dense | 87.5% | 100% | 100% |
| Hybrid | 87.5% | 100% | 100% |

## Generated answers and latency

| Mode | Exact value | Factual answer | Citation correctness | Literal faithfulness | Unsupported units | Abstention (all / unanswerable) | Mean / P95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| No context | 0% | 0% | — | 38.1% | 61.9% | 80% / 0% | 702 / 1,038 ms |
| BM25 | 5% | 10% | 25% | 56.5% | 43.5% | 84% / 20% | 1,339 / 3,209 ms |
| Dense | 10% | 20% | 30% | 58.3% | 41.7% | 84% / 20% | 4,669 / 31,832 ms |
| Hybrid | 10% | 20% | 35% | 66.7% | 33.3% | 84% / 20% | 2,826 / 16,103 ms |

The shared HTTP authorization layer separately denied 5/5 cross-patient attempts, with 0/5 observed exposures. A positive owner read demonstrated the protected test marker was present. This is one common security measurement, not four independent authorization experiments.

Dense and hybrid retrieved all expected sources by rank 3 in this fixture, yet the generator returned complete factual answers on only 4/20. Hybrid tied dense on retrieval and factual accuracy and traced more complete citation sets (7/20 versus 6/20). These are descriptive results, not evidence of a general ranking. The high overall abstention score is misleading alone: the no-context model never explicitly abstained, and each RAG mode abstained on just one of five unanswerable cases. Dense/hybrid timings include application-style per-query vector upserts, and the large tails are from this single sequential run.

See [DATASET.md](DATASET.md) for scoring and denominator definitions, [expanded_results.json](../evaluation/results/expanded_results.json) for raw per-case outputs, and [access_results.json](../evaluation/results/access_results.json) for recorded API outcomes. The original extractive and no-context smoke-test files are retained separately. Literal occurrence is not semantic entailment; optional hosted inference and clinical validation remain unverified.

## Controlled model comparison

The machine has an Intel Core i3-1115G4 (2 cores / 4 threads), 8 GB installed RAM, Intel UHD integrated graphics, and no CUDA device detected through the system tools. FLAN-T5-small ran in the existing PyTorch/Transformers environment. The local Qwen candidate used Ollama 0.40.21, model `qwen2.5:0.5b` (ID `a8b0c5157701`, 494M parameters, Q4_K_M, 397 MB installed). Ollama reported 100% CPU, 438 MB resident model allocation, and a 512-token context. This avoided downloading a multi-gigabyte checkpoint or requiring a paid service. [FLAN-T5-small model card](https://huggingface.co/google/flan-t5-small) · [Ollama Qwen2.5 model listing](https://ollama.com/library/qwen2.5:0.5b).

Each system receives the same frozen numbered-record instruction and exact ranked document sequences saved at `a4b8cfd`, reloaded through the existing PDF/chunk modules. No-context receives no passages. Both runs cap the input context at 512 tokens and generation at 48 tokens, with deterministic greedy settings. Native formatting and quantization differ across runtimes. The three disjoint development smoke questions are logged, not scored; the comparison prompt was fixed before runs and was not repeatedly tuned against the 25 benchmark prompts. Because the questions were used previously, this is not a blind holdout.

Each score column uses the existing scorer and denominators. Latency is generation-only wall-clock time (including tokenization or loopback transport, after development warm-up), not the earlier end-to-end measure. Retrieval is not rerun during timing; the prior scores remain the retrieval measurements for these exact inputs. A no-response or provider error aborts the study rather than entering an extractive substitute.

| System | Retrieved context | Exact value | Factual | Citation correct | Literal support / unsupported (units scored) | Abstention all / unanswerable | Mean / P95 (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| FLAN | No context | 0.0% | 0.0% | — | 81.0% / 19.0% (21) | 80.0% / 0.0% | 828 / 3285 |
| FLAN | bm25 | 0.0% | 0.0% | 5.0% | 80.0% / 20.0% (5) | 80.0% / 0.0% | 491 / 837 |
| FLAN | dense | 0.0% | 0.0% | 0.0% | — / — (0) | 80.0% / 0.0% | 2813 / 10307 |
| FLAN | hybrid | 0.0% | 0.0% | 5.0% | 100.0% / 0.0% (1) | 80.0% / 0.0% | 955 / 2721 |
| Qwen | No context | 0.0% | 0.0% | — | 0.0% / 100.0% (30) | 68.0% / 0.0% | 922 / 1237 |
| Qwen | bm25 | 5.0% | 60.0% | 20.0% | 12.9% / 87.1% (62) | 76.0% / 0.0% | 2543 / 4545 |
| Qwen | dense | 15.0% | 45.0% | 30.0% | 32.1% / 67.9% (53) | 76.0% / 0.0% | 2344 / 4357 |
| Qwen | hybrid | 5.0% | 55.0% | 30.0% | 29.3% / 70.7% (41) | 76.0% / 0.0% | 2236 / 3612 |

The same saved inputs yielded factual answers on 12/20 BM25, 9/20 dense, and 11/20 hybrid cases for Qwen; FLAN yielded 0/20 in each under this prompt, frequently emitting only a citation marker. That collapse is specific to the numbered prompt and is not the original FLAN result (2/20 BM25, 4/20 dense and hybrid). Within the Qwen run, BM25 had two misses with incomplete evidence and six with complete evidence; dense and hybrid had no missing-evidence cases and 11 and 9 generation misses respectively. More retrieved evidence did not guarantee better answer accuracy.

Neither system supplied the strict abstention token on any unanswerable case in these matched runs. Qwen's unsupported rates are high and include paraphrases or full sentences not matched by the literal scorer, as well as clear errors such as years unsupported by the source. FLAN's apparently high faithfulness in some rows is misleading because citation-only outputs contribute zero answer units: hybrid had just one scorable unit and dense none. The Qwen runtime reported at most 355 prompt tokens; 13 of its contextual responses ended at the output limit, so some answers were cut short. The result supports keeping Qwen opt-in for synthetic experimentation, not making it the default or treating its outputs as clinically reliable.

Raw results, token counts, and per-case evidence/generation failure attribution: [FLAN replay](../evaluation/results/generation_transformers_results.json) and [Qwen replay](../evaluation/results/generation_ollama_results.json).

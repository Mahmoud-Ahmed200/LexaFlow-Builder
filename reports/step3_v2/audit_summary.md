# Step 3 (v2) NL–Workflow Pair Audit Summary

Read-only audit generated with `scripts/audit_nl_pairs.py` against `data/processed/phase1/clean_workflows.jsonl` (**9,971** workflows) and canonical v2 outputs in `data/pairs_v2/` (`nl_pairs.jsonl`, `nl_pairs_failed.csv`), compared against the v1 baseline.

- **Run commit:** `c710290` (`generation_manifest.json`)
- **Model / Engine:** `Qwen/Qwen3-14B` via offline `vllm 0.34.0` on `NVIDIA RTX PRO 6000 Blackwell Server Edition`
- **Generation settings:** `chunk_size=250`, `max_retries=2`, `max_model_len=4096`, `max_output_tokens=512`, `gpu_memory_utilization=0.90`, `top_p=0.9`, `temperature=0.25 + 0.15 * attempt (cap 0.55)`

---

## 1. v1 vs. v2 Core Integrity & Quality Metrics

| Metric | v1 Baseline | v2 Canonical | Delta |
| --- | ---: | ---: | ---: |
| Source workflows (`clean_workflows.jsonl`) | 9,971 | 9,971 | — |
| Passing pairs (`nl_pairs.jsonl`) | 9,852 (98.81%) | **9,785 (98.13%)** | -67 |
| Permanent failures (`nl_pairs_failed.csv`) | 119 (1.19%) | **186 (1.87%)** | +67 *(stricter leak gate)* |
| Unaccounted missing / duplicates / overlap | 0 / 0 / 0 | **0 / 0 / 0** | Clean |
| Empty requests / invalid coverage | 0 / 0 | **0 / 0** | Clean |
| Total retries across passing pairs | — | **785** | — |
| `concise_request` median / mean words | 28.0 / 28.23 | **27.0 / 27.40** | -0.83 words |
| `detailed_request` median / mean words | 104.0 / 105.34 | **100.0 / 100.60** | -4.74 words |
| `detailed / concise` median char ratio | 3.765 | **3.616** | -0.149 |
| `structural_coverage` mean | 0.952 | **0.965** | +0.013 |
| Pairs with `structural_coverage == 1.0` | 8,340 (84.65%) | **8,660 (88.50%)** | +320 (+3.85 pp) |
| Pairs with `structural_coverage == 0.0` | 50 | **44** | -6 |
| **All 8 regression IDs `structural_coverage`** | 2 at `0.0`, 1 at `0.5` | **8 / 8 at `1.0`** | Fixed |

---

## 2. Opener-Family Diversity (Expected SHA-256 vs. v1 Actual vs. v2 Actual)

| Opener Family | Expected (SHA-256) | v1 Actual | v2 Actual |
| --- | ---: | ---: | ---: |
| `i_need` | 1,735 (17.40%) | 41 (0.42%) | **1,711 (17.49%)** |
| `set_up` | 1,673 (16.78%) | 8,698 (88.29%) | **1,642 (16.78%)** |
| `build` | 1,672 (16.77%) | 960 (9.74%) | **1,636 (16.72%)** |
| `create` | 1,674 (16.79%) | 25 (0.25%) | **1,635 (16.71%)** |
| `automatically` | 1,205 (12.09%) | 0 (0.00%) | **1,191 (12.17%)** |
| `schedule_first` | 530 (5.32%) | 11 (0.11%) | **523 (5.34%)** |
| `event_first` | 434 (4.35%) | 116 (1.18%) | **428 (4.37%)** |
| `manual_first` | 306 (3.07%) | 0 (0.00%) | **297 (3.04%)** |
| `webhook_first` | 259 (2.60%) | 0 (0.00%) | **255 (2.61%)** |
| `design` | 260 (2.61%) | 0 (0.00%) | **251 (2.57%)** |
| `mcp_first` *(incl. `expose` MCP prompts)* | 121 (1.21%) | 0 (0.00%) | **115 (1.18%)** |
| `chat_first` | 102 (1.02%) | 0 (0.00%) | **101 (1.03%)** |
| `other` | 0 (0.00%) | 1 (0.01%) | **0 (0.00%)** |

*Note: `set_up` dominance dropped from `88.29%` in v1 to `16.78%` in v2, matching the deterministic SHA-256 target distribution across all trigger-compatible opener families.*

---

## 3. Hard-Leak Audit Results (0 Leaks in v2)

| Hard-Leak Check | v1 Count | v2 Count | Reduction |
| --- | ---: | ---: | ---: |
| `ui_button_click` (`click 'Test/Execute workflow'`) | 657 | **0** | -100% |
| `internal_or_plural_node_phrase` (`Code/Set/If/... node(s)`) | 180 | **0** | -100% |
| `documentation_voice` | 71 | **0** | -100% |
| `disconnected_or_disabled_mention` | 11 | **0** | -100% |
| `digest_meta_term` | 8 | **0** | -100% |
| `markdown_formatting` (`**`, `##`, ```` ``` ````) | 2 | **0** | -100% |
| `assistant_chatter` | 0 | **0** | — |
| `redaction_marker` (`__REQUIRES_CONFIGURATION__`) | 0 | **0** | — |
| `n8n_internal_type_or_prefix` | 0 | **0** | — |
| **Total hard leaks** | **929** | **0** | **-100%** |

---

## 4. Manual-Review Triage Risk Flags (v1 vs. v2)

*Heuristic triage indicators for manual review in [audit_sample_150.md](audit_sample_150.md) — not automated ground-truth accuracy verdicts.*

| Triage Flag | v1 Count | v2 Count | Change |
| --- | ---: | ---: | ---: |
| `missing_provider_or_model` | 1,018 | **160** | -84.3% |
| `timezone_omitted_or_mismatched` | 392 | **57** | -85.5% |
| `potential_invented_side_effect` (`noOp`/dead-error) | 122 | **44** | -63.9% |
| `mcp_called_webhook` | 72 | **45** | -37.5% |
| `missing_response_behavior` | 112 | **95** | -15.2% |
| `incomplete_schedule` | 466 | **408** | -12.4% |
| `parallel_vs_sequential_risk` | 37 | **47** | +27.0% |

---

## 5. Permanent Failure Breakdown (`186` Rows in `data/pairs_v2/nl_pairs_failed.csv`)

A single failed record may trigger more than one validator error (186 unique failed workflows):

| Error Category | Occurrences | Share of Failed Rows |
| --- | ---: | ---: |
| `detailed_request:leaked_internal_node_phrase` | 169 | 90.9% |
| `concise_request:leaked_internal_node_phrase` | 24 | 12.9% |
| `detailed_request:documentation_voice` | 7 | 3.8% |
| `low_structural_coverage` *(rare community nodes)* | 5 | 2.7% |
| `concise_word_count_out_of_bounds` *(46–47 words vs. max 45)* | 4 | 2.2% |
| `concise_request:documentation_voice` | 2 | 1.1% |
| `detailed_request:markdown_bold` | 1 | 0.5% |

Over 90% of the 186 rejected workflows were cleanly filtered by v2's stricter internal/plural node-phrase guard rather than leaking internal node terminology into `nl_pairs.jsonl`.

# LexaFlow Builder — Step-by-Step Implementation & Research Plan

**Goal:** Build an AI system that turns a natural-language request into a correct, importable, well-organized n8n workflow using an 8B–9B language model. Compare different generation approaches experimentally instead of assuming which architecture is best.

**Revised order (November 2026):** Start with the dataset already collected, then build natural-language/workflow pairs and splits, explore inexpensive baselines, and **defer most n8n execution infrastructure until it is needed for meaningful evaluation**. Avoid creating large frameworks for the first stage.

**Minimal scope for now:** Input = a natural-language workflow requirement. Intended output = n8n workflow JSON. The project aims to handle triggers, sequences, conditions/branches, transformations, and eventually loops. Keep **structural validity**, **importability**, **execution success**, **requirement satisfaction**, and **visual layout** as different evaluation questions. A full scope specification is not required yet.

> **Current status:** A raw n8n workflow collection and a Phase 2 cleaning/analysis implementation already exist. The immediate task is to audit and finish that work, **not** download the dataset again or rebuild an extensive Phase 1 environment. Statements about what is complete must be supported by files and reproducible checks.

---

# Phase 1 — Dataset collection, cleaning, and analysis (current priority)

## 1. Confirm the existing dataset and provenance

Work with the workflow files already present in `data/raw/`.

- Confirm the file inventory and distinguish workflow JSON from companion metadata.
- Preserve a link from every processed workflow back to its original source.
- **Do not download more workflows now** unless analysis later shows a specific coverage gap worth addressing.

**Output:** Confirmed raw dataset inventory and concise provenance notes.

## 2. Clean, normalize, and deduplicate workflows

- Parse JSON and identify malformed or non-workflow records.
- Check graph structure, including node IDs/names, references, and connection shapes.
- Keep unknown or unsupported node types **flagged**, rather than silently deleting them or classifying every one as invalid.
- Remove credentials and sensitive values; inspect redaction cases that might alter expressions, code, or workflow behavior.
- Remove non-semantic metadata while preserving nodes, connections, meaningful parameters, and expressions.
- Record runtime requirements (credentials, environment variables, integrations, packages, and other setup).
- Deduplicate exact and conservative semantic/presentation variants; do not merge workflows merely because their graphs look similar when parameters differ.
- Keep originals unchanged and record an exclusion or duplicate reason for each affected record.

**Output:** Cleaned, deduplicated workflow dataset with an audit of the cleaning decisions.

## 3. Analyze dataset distribution and coverage

Calculate and visualize:

- Node-type and **meaningful operation** frequencies (node-specific conventions matter; do not treat a missing `operation` key as one universal operation).
- Workflow lengths and simple/intermediate/complex distributions.
- Common node combinations and repeated subgraphs.
- Branching patterns, actual loop-node usage, and graph cycles **separately**.
- Rare nodes, operations, and integration dependencies.
- Coverage by functional category and workflow complexity.

Use the findings to identify where data is concentrated, what is rare, and what kinds of examples may be difficult to learn. Do not assume every unequal frequency is a defect.

**Output:** Dataset analysis report with charts, grounded findings, and a focused coverage-gap summary.

## 4. Verify the dataset preparation results

Before moving to natural-language/workflow pairs, verify that the existing dataset pipeline produces reliable results.

- Rerun the cleaning and analysis pipeline to confirm reproducibility.
- Run the relevant tests and fix important failures.
- Review a small representative sample of retained, excluded, duplicate, and redacted workflows against their originals.
- Verify that dataset counts and audit decisions are consistent.
- Clearly distinguish structurally valid workflows from those requiring setup or review; only claim execution verification where it was actually performed.
- Document any remaining limitations.

**Completion condition:** The cleaned dataset and analysis are reliable enough to begin generating natural-language/workflow pairs. Full execution testing of the entire dataset is not required.

## **Output:** Verified dataset artifacts and a short summary of the checks, findings, and remaining limitations.

# Phase 2 — Prepare natural-language/workflow training data

## 5. Select a provisional first-experiment scope from the analysis

- Choose a **provisional** subset of roughly 10–20 useful node types and the operations most relevant to the first experiments.
- Cover basic triggers, HTTP requests, conditions, transformations, and a few integrations.
- Identify major unsupported features and dependencies, and tag out-of-scope examples instead of deleting them from the source corpus.
- Keep this as a short scope table; **do not yet** implement exhaustive version-specific node schemas or runtime integration tests.

**Output:** One-page experimental scope and provisional node/operation list.

## 6. Generate and review natural-language/workflow pairs

For each suitable workflow:

- Reuse a trustworthy description where one exists.
- Generate descriptions with a stronger LLM where necessary, based on the **actual** workflow graph and parameters.
- Check that the description does not invent behavior and does not overlook important branches, conditions, or transformations.
- Track whether the description was original, generated, or human-edited.
- Review a diverse sample and all important or ambiguous cases; reject or relabel low-confidence pairs.
- Preserve references to the original and cleaned workflow and record supported-scope/quality flags.

Target relation: **Natural-language requirement → Workflow**.

**Output:** Auditable NL–workflow pairs, quality/review records, and a rejected-or-needs-review queue.

## 7. Create leakage-resistant dataset splits

- Group exact duplicates, near duplicates, and related template/task families **before** splitting.
- Separate training, validation/development, and untouched final test data.
- Tag challenge subsets for unseen node combinations, rare operations, and increasing graph complexity; avoid assuming they are all disjoint.
- Keep source and quality distributions visible across splits.
- Perform augmentation **only on training groups after the split**.
- Save split manifests and a fixed random seed.

**Output:** Reproducible training/validation/test splits with grouping evidence.

## 8. Prepare a small, manually reviewed development set

- Choose approximately 30–50 representative requirements from development data, spanning simple through relatively complex cases.
- Verify their expected graphs and behaviors manually as far as feasible using the available data and static checks.
- Reserve a separate untouched test set for final evaluation.
- At this stage, the set is for **preliminary syntax, structure, and instruction-coverage comparisons**; do not claim execution success unless executed in n8n.

**Output:** Small development benchmark for inexpensive initial model/representation experiments.

---

# Phase 3 — Explore models and workflow representations before training

This phase tests feasibility cheaply. It can run **before** the full n8n Docker setup, but any correctness claims are preliminary until the execution harness exists.

## 9. Identify candidate 8B–9B models

Initial candidates:

- Qwen3-8B.
- Qwen3.5-9B.
- Optionally Llama-3.1-8B-Instruct as a literature-connected comparison.

Check practical inference and later fine-tuning compatibility with available compute. Do not fine-tune multiple models yet.

## 10. Baseline A — Direct n8n JSON generation

**Natural language → untuned model → n8n JSON**

- Test zero-shot and few-shot prompts using the same development examples.
- Define a consistent output format and basic parsing/static validation.
- Record invalid JSON, missing nodes, faulty connections, parameter errors, token usage, and latency.

**Output:** Direct-JSON baseline results.

## 11. Representation B — Compact intermediate graph (IR)

**Natural language → model → compact workflow graph → compiler → n8n JSON**

- Define only the IR fields required for the chosen scope: node type, operation, parameters, connections, branches, and bindings.
- Convert a small set of existing workflows to IR.
- Implement the smallest reliable IR-to-n8n compiler and focused tests.
- Preserve error details so failures can be attributed to the model or compiler.

**Output:** Minimal IR specification and working compiler for supported examples.

## 12. Compare untuned direct JSON and IR

- Test zero-shot/few-shot IR generation under comparable prompts and output budgets.
- Compare valid output rate, graph/parameter correctness, requirement coverage, tokens, and latency.
- Use the same development cases; distinguish static/manual correctness from execution success.

**Research question:** Does an IR help a small model produce better workflow structures than direct JSON?

## 13. Representation C — Hierarchical planning (conditional)

If direct JSON and IR reveal meaningful structural/parameter failures, investigate:

**Natural language → high-level plan → node/graph design → parameter configuration → workflow**

- Reuse the same model initially, rather than adding a multi-agent system.
- Introduce only stages that address observed failure categories.
- Evaluate the benefit against extra complexity and inference cost.

## 14. SDK-based output (optional)

Study n8n's Workflow SDK only if it looks simpler or more reliable for the selected node subset. Do not implement this path merely to fill the roadmap.

## 15. Select a provisional primary model and representation

Compare candidate models and viable representations on the small development set. Choose one main model for SFT and preserve at least one direct-JSON baseline.

**Important:** This is a **provisional selection** based on static/manual and cost evidence. Do not present it as an execution-verified winner yet.

**Output:** Baseline comparison and a documented rationale for which experiments to run next.

---

# Phase 4 — Deferred n8n environment and executable evaluation

**Do this after early dataset/model exploration, but before serious SFT comparisons, final model selection, or publication of execution-correctness claims.** Reuse useful archived code if it is simpler than rebuilding it.

## 16. Finalize the initial supported node/operation catalog

- Take the provisional subset from Task 5 and lock the versions needed for executable evaluation.
- Document required parameters, supported operations, default behaviors, and known integration dependencies.
- Expand beyond this subset only when experiments justify it.

**Output:** Small, version-aware supported-node catalog.

## 17. Prepare a minimal reproducible environment

- Pin an n8n Docker image/version in an isolated local environment.
- Record Python version, dependencies, Git revision, and a minimal command to reproduce evaluation.
- Use controlled fixtures, test credentials, and mocks rather than real accounts where possible.
- Configure Colab Pro and experiment tracking **when training is about to start**, not as a prerequisite to dataset cleaning.
- A short README and simple results files are sufficient; avoid building a deployment platform.

**Output:** Working local n8n test environment and concise setup instructions.

## 18. Create a small trusted executable workflow set

- Aim for 15–20 independently checked reference workflows covering simple, intermediate, and relatively complex cases.
- Reuse any existing authored references only after verifying them against the pinned n8n environment.
- For each, save its requirement, exported JSON, fixture inputs, expected outputs, and execution evidence.
- Avoid workflows that need uncontrolled external side effects to demonstrate correctness.

**Output:** Trusted executable examples with expected behavior.

## 19. Implement or restore the minimum execution evaluation harness

The harness should:

- Parse JSON and check node/connection validity.
- Import the workflow into the pinned n8n instance.
- Execute with controlled inputs or fixtures.
- Capture node-level/runtime failures and final outputs.
- Compare observed results with expected behavior.

Keep **static validity**, **import success**, **execution success**, and **requirement satisfaction** separate. The harness need not execute all 9,969 cleaned workflows.

**Output:** Reproducible executable workflow evaluator and a passing reference suite.

---

# Phase 5 — Fine-tuning experiments

## 20. Prepare a practical Colab Pro training setup

- Install compatible libraries and test model loading, quantization, LoRA/QLoRA adapters, context length, and saving/resumption.
- Run a small smoke test before full training.
- Keep the model, dataset, seeds, training tokens/steps, and checkpoints documented.

Colab Pro GPU availability is not guaranteed. Prefer one focused experiment over multiple expensive, under-controlled runs.

## 21. Fine-tune direct-JSON generation

Train **NL → n8n JSON** using the selected base model and cleaned, reviewed training pairs. Compare against the same model's untuned JSON baseline.

**Output:** Direct-JSON SFT adapter and evaluation results.

## 22. Fine-tune IR generation

Train **NL → workflow IR** with the same base model, comparable data and training budget, then compile generated IR to n8n JSON.

**Output:** IR SFT adapter and evaluation results.

## 23. Experiment E1 — Representation and fine-tuning

| Condition        | Generated representation |
| ---------------- | ------------------------ |
| Base 8B–9B       | Direct JSON              |
| Fine-tuned 8B–9B | Direct JSON              |
| Base 8B–9B       | IR + compiler            |
| Fine-tuned 8B–9B | IR + compiler            |

Compare static/semantic quality and **execution-backed success** where the environment and fixtures permit. Keep evaluation inputs and decoding settings consistent.

**Research question:** Does an IR improve the quality of executable workflows, and how does that benefit change after SFT?

## 24. Hierarchical SFT (optional)

Only if earlier comparisons justify it, construct plan/graph/parameter training targets and compare staged generation against end-to-end IR fine-tuning under a matched budget.

**Research question:** Does hierarchy improve difficult workflow structures enough to justify extra processing?

---

# Phase 6 — RAG and dataset-distribution experiments

## 25. Build focused workflow knowledge retrieval

Use the supported node/operation catalog, version-matched documentation, required parameters, and selected validated examples. Begin with a small searchable collection, not a general retrieval platform.

## 26. Experiment E2 — With vs without RAG

| Model condition  | RAG |
| ---------------- | --- |
| Base model       | No  |
| Base model       | Yes |
| Fine-tuned model | No  |
| Fine-tuned model | Yes |

Test the strongest practical output representation. Measure node/operation selection, parameter errors, success, latency, and retrieval/token costs.

**Research question:** Does grounded node knowledge reduce hallucinations and improve rare-operation performance?

## 27. Create training-distribution variations

- **D1:** Original cleaned training distribution.
- **D2:** Balanced or stratified sampling.
- **D3:** Targeted augmentation for rare nodes/operations and difficult structures.

Make all variations **only inside the training split** and record effective sample and token counts. Never rebalance or augment the final test set.

## 28. Experiment E3 — Effect of dataset composition

Train the same model/representation with comparable budgets for D1, D2, and D3. Measure overall quality, rare-operation performance, unseen combinations, graph complexity, and regressions on common workflows.

**Research question:** Does targeted dataset preparation improve generalization beyond using the original distribution?

---

# Phase 7 — Validation, correction, and presentation

## 29. Extend validation for generated workflows

Validate syntax, node types and versions, graph connections, operation/parameter requirements, expression dependencies, and n8n import compatibility. Return structured, actionable errors rather than a generic fail flag.

## 30. Implement validation-guided correction (conditional)

Compare no correction, whole-workflow regeneration, and selective repair of invalid components with a fixed attempt budget. Start with the simplest useful feedback loop.

## 31. Experiment E4 — Effect of validation feedback

Measure first-pass success, final success, attempts, repair-induced regressions, and additional compute cost.

**Research question:** Can focused validation feedback improve generation efficiently?

## 32. Add deterministic visual layout

Assign readable names and node positions; organize branches and reduce overlaps. **Evaluate visual quality separately** from graph and execution correctness.

## 33. Integrate the approaches justified by evidence

A candidate final pipeline is:

**User request → optional knowledge retrieval → selected 8B–9B model → JSON or IR → optional compiler → validator/limited correction → layout → n8n JSON**

Do not include RAG, hierarchy, correction, or other extra steps by default unless experiments show a worthwhile benefit.

---

# Phase 8 — Final scientific evaluation and delivery

## 34. Finalize the untouched evaluation benchmark

Use independently verified cases covering basic workflows, conditions, branches, transformations, longer graphs, unseen combinations, and rare operations. Keep the final test split separate from development and model selection.

## 35. Run controlled final comparisons

| Experiment | Main comparison                                              |
| ---------- | ------------------------------------------------------------ |
| E1         | Direct JSON vs IR; untuned vs SFT                            |
| E2         | With vs without RAG                                          |
| E3         | Original vs balanced vs targeted training data               |
| E4         | With vs without validation correction                        |
| E5         | Optional hierarchical/SDK representation if pursued          |
| E6         | Performance across workflow complexity and rare/unseen cases |

Report training budgets, decoding settings, retries, latency, and retrieval overhead. Optional branches do not need to be implemented if evidence or time does not justify them.

## 36. Evaluate workflow quality at several levels

| Metric                           | What it tests                                          |
| -------------------------------- | ------------------------------------------------------ |
| JSON/IR validity                 | Is the representation well-formed?                     |
| n8n import success               | Does the pinned n8n version accept it?                 |
| Node/operation selection         | Are appropriate components chosen?                     |
| Graph correctness                | Are dependencies and branches correct?                 |
| Parameter/expression correctness | Are nodes configured consistently?                     |
| Requirement satisfaction         | Does the workflow implement the requested behavior?    |
| Execution success                | Does the tested workflow produce the expected outcome? |
| Generalization                   | Does performance hold on unseen and rare cases?        |
| Cost, latency, visual quality    | What does the result cost, and is it readable?         |

Report results by difficulty, distinguish environment/setup failures from model failures, and use repeated runs or uncertainty estimates where feasible.

## 37. Perform error analysis and write the scientific contribution

Classify failures into wrong/missing nodes, incorrect connections, operations, parameters, expressions, missing requirements, unsupported requests, and environment failures. Explain which interventions reduce which errors, and where they do not help. A well-controlled negative result is still a useful finding.

## 38. Deliver the Builder research prototype

Deliver the selected generation pipeline, model adapters, datasets/manifests and scripts, compiler if selected, validation, n8n integration, visual layout, executable benchmark, results, and concise instructions/limitations. Do not implement a production platform unless it is separately required.

---

# Research flow — revised

1. **Inspect, clean, normalize, deduplicate, and analyze the existing dataset.**
2. **Create verified NL–workflow pairs; group related examples and split without leakage.**
3. **Run cheap zero-shot/few-shot model and JSON-vs-IR comparisons on a small development set.**
4. **Then** lock the supported node catalog and restore a minimal pinned n8n execution benchmark.
5. Fine-tune the chosen model with direct JSON and IR targets under comparable budgets.
6. Test RAG, data distribution, and validation feedback **only where they answer a clear research question**.
7. Select the simplest experimentally supported pipeline and evaluate on an untouched test set.

## Practical priority for limited Colab Pro compute

1. **Now:** Verify current cleaning code and dataset-analysis report. Avoid extra downloads, broad refactoring, and deployment tooling.
2. **Next:** Natural-language/workflow pair creation, quality checks, grouping and splitting, plus a small development benchmark.
3. **Then:** Untuned zero-shot/few-shot experiments and a minimal IR/compiler proof of concept.
4. **Before serious SFT comparisons:** Pin n8n, verify the trusted examples, and make the execution evaluator work.
5. **After that:** Use Colab for one primary model and controlled direct-JSON vs IR QLoRA experiments.
6. **Later:** RAG and dataset-distribution ablations; hierarchy and repair only if justified by observed errors.

## What changed from the previous roadmap?

- The old **Tasks 6–8 (collect, clean, analyze)** became the **first priority**; collection means verifying existing sources, not automatically downloading more.
- The old **Task 1** became a short project contract at the top instead of a long requirements-document milestone.
- The old **Task 2** is now **provisional before pairing (Task 5)** and **finalized for execution later (Task 16)**.
- The old **Tasks 3–5 (environment, authored examples, execution harness)** moved to **Tasks 17–19**. Only minimal Python/Git tooling and static validation are needed in the meantime.
- The old **Tasks 9–10 (NL pairs and splitting)** now come immediately after dataset analysis.
- Baseline model/representation comparisons now precede expensive training, but **execution-backed evaluation is still required before claiming a model is better at producing working workflows**.

**Guiding principle:** Complete the smallest useful piece of work at each step, verify it, and only add complexity when the next research experiment requires it.

# LexaFlow — Codex Project Instructions

## 1. Project Overview

LexaFlow is a university graduation research project that aims to generate, test, execute, diagnose, and repair n8n automation workflows using Large Language Models.

The project consists of three major modules:

1. **Builder:** Convert natural-language requirements into correct, executable n8n workflows.
2. **Tester:** Generate hierarchical tests for nodes, workflow blocks, and complete workflows.
3. **Repairer:** Analyze execution failures and automatically repair workflows.

We are currently implementing only the **Builder** module.

## 2. Builder Research Objectives

The Builder investigates how an approximately 8B–9B parameter language model can generate n8n workflows.

We want to compare multiple approaches experimentally:

- Direct generation of complete n8n JSON.
- Generation of a compact intermediate representation (IR), followed by deterministic compilation into n8n JSON.

We will investigate how dataset composition, structural complexity, node frequency, and training strategies affect workflow generation.

**Important:** These are research hypotheses. Do not assume that one approach is superior before experiments demonstrate it.

## 3. Technology Stack

Use the following initial technologies:

- Python 3.11+ for dataset processing, evaluation, and ML code.
- PyTorch, Hugging Face Transformers and PEFT for future model experiments.
- pytest for automated testing.
- n8n as the target workflow execution engine.
- Docker for a future isolated n8n environment.
- YAML or JSON for configurations.
- Git and GitHub for version control.

## 6. Codex Working Instructions

For every substantial task:

1. Read this file and the relevant project documentation.
2. Inspect the current repository before changing anything.
3. Explain the proposed implementation plan.
4. Implement changes in small, logical increments.
5. Add appropriate tests.
6. Run available tests and report their results.
7. Summarize the files created or modified.
8. Explain assumptions, limitations, and suggested next steps.

Ask for approval before destructive commands, large dataset downloads, paid API usage, publishing external resources, starting model training, or major architectural changes.

---
name: paper-reading
description: Guide for reading and critically evaluating academic papers in machine learning and AI. Covers paper structure, methodology assessment, and common pitfalls.
keywords: abstract, methodology, experiments, contributions, related work, IMRaD, benchmark
---

# Paper Reading Guide

## Standard Paper Structure (IMRaD)

Most ML/AI papers follow the IMRaD structure:

1. **Abstract** — One-paragraph summary of the problem, method, and key results
2. **Introduction** — Motivation, problem statement, and contributions (often numbered list)
3. **Related Work** — Survey of prior approaches and how this work differs
4. **Methodology / Approach** — Technical details of the proposed method
5. **Experiments** — Datasets, baselines, metrics, results tables
6. **Discussion / Analysis** — Ablation studies, limitations, interpretation
7. **Conclusion** — Summary and future work

## How to Critically Read a Paper

### First Pass (skim, ~10 min)
- Read title, abstract, introduction
- Glance at figures and tables
- Read conclusions
- Goal: decide if the paper is relevant

### Second Pass (careful read, ~1 hour)
- Read the full paper but skip detailed proofs
- Study figures, tables, and their captions
- Note unfamiliar references for later reading
- Goal: understand the main contribution and how it compares

### Third Pass (deep read, for implementation)
- Re-implement the method mentally
- Challenge every assumption
- Note how you would improve or extend the work

## Evaluation Criteria

When evaluating a paper, consider:
- **Novelty**: Is this genuinely new or an incremental improvement?
- **Soundness**: Is the methodology correct? Are the experiments fair?
- **Clarity**: Is the paper well-written and easy to follow?
- **Reproducibility**: Are enough details provided to reproduce the results?
- **Impact**: Does this solve an important problem?

## Red Flags
- No comparison to strong baselines
- Cherry-picked results
- Missing error bars or statistical tests
- Overclaiming based on limited experiments
- Code not released

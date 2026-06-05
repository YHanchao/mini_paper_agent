---
name: llm-reasoning
description: Knowledge about LLM reasoning paradigms including chain-of-thought, tree-of-thought, self-consistency, and related techniques.
keywords: chain-of-thought, tree-of-thought, self-consistency, reasoning, prompting, CoT, ToT, inference-time compute
---

# LLM Reasoning Paradigms

## Core Techniques

### Chain-of-Thought (CoT) Prompting
- Prompt the model to generate intermediate reasoning steps before the final answer
- Key paper: Wei et al., "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models" (2022)
- Variants: Zero-shot CoT ("Let's think step by step"), Few-shot CoT
- Works best with models >100B parameters

### Self-Consistency
- Sample multiple reasoning paths and take a majority vote
- Key paper: Wang et al., "Self-Consistency Improves Chain of Thought Reasoning" (2022)
- Particularly effective for mathematical and logical reasoning

### Tree-of-Thought (ToT)
- Explore multiple reasoning branches, evaluate them, and backtrack if needed
- Key paper: Yao et al., "Tree of Thoughts: Deliberate Problem Solving with Large Language Models" (2023)
- Uses BFS or DFS search through reasoning space

### Inference-Time Compute Scaling
- Spending more compute at inference time improves reasoning
- Key paper: Brown et al., "Scaling Scaling Laws with Board Games" / various DeepMind works
- Includes techniques like best-of-N sampling, verifier models, process reward models

## Reasoning Benchmarks
- **GSM8K**: Grade school math word problems
- **MATH**: Competition mathematics problems (AMC, AIME)
- **AQuA**: Algebraic word problems
- **ARC**: AI2 Reasoning Challenge (science questions)
- **BBH**: BIG-Bench Hard
- **MMLU**: Massive Multitask Language Understanding

## Current Research Directions (2024-2025)
1. Process reward models vs outcome reward models
2. Inference-time search strategies (beam search, MCTS for LLMs)
3. Training models to reason (RL on reasoning traces)
4. Reasoning with tool use (calculator, code execution)
5. Multi-agent reasoning debates
6. Long-horizon reasoning (thousands of steps)

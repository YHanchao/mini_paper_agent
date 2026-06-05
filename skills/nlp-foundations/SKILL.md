---
name: nlp-foundations
description: Core NLP concepts and architectures including transformers, attention mechanisms, BERT, GPT, tokenization, and sequence modeling fundamentals.
keywords: transformer, attention, BERT, GPT, embedding, tokenization, sequence modeling, pretraining, fine-tuning
---

# NLP Foundations

## Transformer Architecture

The transformer (Vaswani et al., "Attention Is All You Need", 2017) is the foundation of modern NLP:

### Key Components
1. **Self-Attention**: Each token attends to all other tokens in the sequence
   - Scaled dot-product attention: Attention(Q,K,V) = softmax(QK^T/√d)V
   - Multi-head attention: Run multiple attention heads in parallel, concatenate outputs

2. **Positional Encoding**: Inject position information since attention is position-agnostic
   - Sinusoidal (original), learned, rotary (RoPE), ALiBi

3. **Feed-Forward Network (FFN)**: Position-wise 2-layer MLP
   - Typically 4x expansion: FFN(x) = W2(GELU(W1x))

4. **Layer Normalization**: Pre-norm vs post-norm placement
   - Pre-norm is standard in modern architectures for training stability

### Decoder-only (GPT family)
- Causal attention mask (can only attend to previous tokens)
- Auto-regressive generation
- Scaling laws: performance follows power-law with model size, data, compute

### Encoder-only (BERT family)
- Bidirectional attention
- Masked Language Modeling (MLM) pretraining objective
- Good for classification, NER, sentence-pair tasks

### Encoder-Decoder (T5, BART)
- Full transformer with cross-attention between encoder and decoder
- Text-to-text framework (T5): all tasks as text generation

## Key Concepts

### Tokenization
- BPE (GPT-2), WordPiece (BERT), SentencePiece (T5, LLaMA)
- Subword units balance vocabulary size with coverage
- Modern trend: byte-level tokenization for robustness

### Pretraining Objectives
- **MLM** (BERT): Predict masked tokens
- **CLM/NTP** (GPT): Next token prediction
- **Prefix LM**: Mix of bidirectional and causal attention
- **Span Corruption** (T5): Replace spans with sentinel tokens

### Fine-tuning Paradigms
- Full fine-tuning (all parameters updated)
- Parameter-efficient: LoRA, Adapters, Prefix Tuning, Prompt Tuning
- In-context learning (few-shot prompting)
- Instruction tuning, RLHF, DPO for alignment

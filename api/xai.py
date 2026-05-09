"""
XAI module: extract ESM-2 attention weights and compute per-token importance.
"""
from __future__ import annotations

import numpy as np
from typing import Any


def extract_attention_scores(
    model: Any,
    tokenizer: Any,
    sequence: str,
    max_length: int = 128,
) -> dict:
    """
    Run a forward pass with output_attentions=True and return
    per-token importance scores for the input sequence.

    Returns a dict with:
      - scores: list[float]  (one per input amino acid, not counting special tokens)
      - peak_motif: str      (highest-attention contiguous substring, len 4-8)
      - peak_start: int      (0-indexed position in the original sequence)
    """
    try:
        import torch
    except ImportError as exc:
        raise ImportError("torch is required for XAI") from exc

    # Tokenize
    encoded = tokenizer(
        sequence,
        return_tensors="pt",
        truncation=True,
        max_length=max_length,
        padding=False,
    )

    with torch.no_grad():
        outputs = model(**encoded, output_attentions=True)

    # attentions: tuple of (1, num_heads, seq_len, seq_len) per layer
    # We use the last layer, average over all heads
    last_layer = outputs.attentions[-1]          # (1, num_heads, L, L)
    attn_avg   = last_layer[0].mean(dim=0)       # (L, L)

    # Sum over rows → each token's total "received" attention
    token_importance = attn_avg.sum(dim=0).cpu().numpy()  # (L,)

    # Strip CLS / EOS / PAD tokens
    # ESM tokenizer: token 0 = <cls>, last = <eos>
    input_ids   = encoded["input_ids"][0].tolist()
    special_ids = {tokenizer.cls_token_id, tokenizer.eos_token_id,
                   tokenizer.pad_token_id}
    special_ids.discard(None)

    # Map token indices back to sequence positions
    tokens = tokenizer.convert_ids_to_tokens(input_ids)

    aa_scores: list[float] = []
    token_positions: list[int] = []  # which token index each aa came from
    seq_idx = 0

    for tok_idx, (tok, tok_id) in enumerate(zip(tokens, input_ids)):
        if tok_id in special_ids:
            continue
        # ESM tokens are individual amino acids
        if seq_idx < len(sequence):
            aa_scores.append(float(token_importance[tok_idx]))
            token_positions.append(tok_idx)
            seq_idx += 1

    # Pad or trim to match original sequence length
    orig_len = len(sequence)
    if len(aa_scores) < orig_len:
        aa_scores.extend([0.0] * (orig_len - len(aa_scores)))
    else:
        aa_scores = aa_scores[:orig_len]

    # Normalize to [0, 1]
    arr = np.array(aa_scores, dtype=np.float32)
    mn, mx = arr.min(), arr.max()
    if mx > mn:
        arr = (arr - mn) / (mx - mn)

    # Find peak motif: sliding window 5-8 aa, highest mean attention
    best_score  = -1.0
    best_start  = 0
    best_length = 5

    for win in range(5, 9):
        for start in range(len(arr) - win + 1):
            score = float(arr[start:start + win].mean())
            if score > best_score:
                best_score  = score
                best_start  = start
                best_length = win

    peak_motif = sequence[best_start: best_start + best_length]

    return {
        "scores":     arr.tolist(),
        "peak_motif": peak_motif,
        "peak_start": best_start,
    }

"""End-to-end smoke test for the SSR scoring pipeline.

Proves the full SSR mechanics WITHOUT any external embedding API:
    persona free-text reaction -> embedding -> cosine similarity -> pmf -> ranking.

Uses a self-contained bag-of-words (lexical overlap) embedder as a cheap,
deterministic proxy for a semantic embedding.  This validates the MECHANICS
(normalized pmf, mean score in [1,5], ordering); it is NOT a semantic model.
For real scoring, swap `embed_fn` for `scripts.ssr.openai_embed`
(text-embedding-3-small, needs OPENAI_API_KEY).

Run from the repo root:  python scripts/smoke_e2e.py
"""
import os
import sys

# Make `import scripts.ssr` work regardless of invocation dir.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.ssr as ssr

# ---- anchor sets: copied verbatim from references/viral-anchor-sets.md ----
SET_A = [
    "I would skip this and not engage with it.",
    "This is mildly interesting but I would probably scroll past.",
    "I am not sure whether this is worth engaging with.",
    "This is interesting and I would likely read and upvote it.",
    "This is unmissable and I must read and share it.",
]
SET_B = [
    "This does not grab my attention and I would ignore it.",
    "This catches my eye a little but I would move on.",
    "This might hold my attention but I am undecided.",
    "This holds my attention and I would engage with it.",
    "This is compelling and I would eagerly share it with others.",
]
SET_C = [
    "This is forgettable and I would not share it.",
    "This is somewhat notable but not worth sharing.",
    "This is okay but I am unsure if I would share it.",
    "This is worth sharing and likely to get attention.",
    "This has huge viral potential and I must spread it.",
]
SET_D = [
    "This offers me nothing and I would skip it.",
    "This is of little value to me and I would likely skip it.",
    "This is of uncertain value and I might ignore it.",
    "This is valuable and I would read and upvote it.",
    "This is extremely valuable and I would definitely share it.",
]
ANCHOR_SETS = [SET_A, SET_B, SET_C, SET_D]


def _tokens(text):
    return set(
        text.lower().replace(".", " ").replace(",", " ").replace("'", " ").split()
    )


def make_embed_fn(vocab):
    """Return a deterministic bag-of-words embedder over a fixed vocab."""
    vocab_list = list(vocab)

    def embed_fn(text):
        toks = _tokens(text)
        return [1.0 if w in toks else 0.0 for w in vocab_list]

    return embed_fn


def main():
    topic = "I rewrote my CLI tool in Rust and it starts 11x faster"
    reactions = {
        "positive": "I would definitely read and share this, it is unmissable.",
        "neutral": "I am not sure whether this is worth engaging with.",
        "negative": "I would skip this and not engage with it.",
    }

    # Build shared vocab from all anchors + reactions so vectors align.
    all_texts = [a for s in ANCHOR_SETS for a in s] + list(reactions.values())
    vocab = sorted({w for t in all_texts for w in _tokens(t)})
    embed_fn = make_embed_fn(vocab)

    print("topic:", topic)
    results = []
    for name, text in reactions.items():
        pmf = ssr.ssr_pmf_multi_set(
            text, ANCHOR_SETS, embed_fn, epsilon=0.0, temperature=1.0
        )
        mean = sum((i + 1) * p for i, p in enumerate(pmf))
        top = max(range(1, 6), key=lambda i: pmf[i - 1])
        assert abs(sum(pmf) - 1.0) < 1e-6, f"{name}: pmf not normalized ({sum(pmf)})"
        assert 1.0 <= mean <= 5.0, f"{name}: mean out of range ({mean})"
        results.append((name, mean, top, pmf))
        print(f"\n[{name}] {text}")
        print(f"  pmf (1..5): {[round(p, 4) for p in pmf]}")
        print(f"  mean={round(mean, 3)}  top_category={top}")

    ranked = sorted(results, key=lambda r: -r[1])
    print("\n== ranking by mean gravity score ==")
    for rank, (name, mean, top, _) in enumerate(ranked, 1):
        print(f"  #{rank} {name}: mean={round(mean, 3)} top={top}")

    # Weak but meaningful sanity: positive must outrank negative.
    assert ranked[0][0] == "positive", f"expected positive first, got {ranked[0][0]}"
    assert ranked[-1][0] == "negative", f"expected negative last, got {ranked[-1][0]}"

    print("\nSMOKE TEST PASSED")


if __name__ == "__main__":
    main()

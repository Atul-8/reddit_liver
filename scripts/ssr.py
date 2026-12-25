"""Semantic Similarity Rating (SSR) engine.

Zero-third-party-dependency implementation.  Only the Python standard library
(``math`` for norms, ``urllib`` for the OpenAI embeddings HTTP call) is used.

This is an independent re-implementation from the published formula; no code is
copied from the official ``pymc-labs`` implementation.
"""

from __future__ import annotations

import json
import math
import os
from urllib import request as _request
from urllib.error import HTTPError, URLError


def cosine_similarity(a, b):
    """Return the cosine similarity between two vectors ``a`` and ``b``.

    Returns ``0.0`` for empty or zero-length vectors to avoid division by zero.
    """
    if not a or not b:
        return 0.0

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return dot / (norm_a * norm_b)


# Upvote-specific anchors: 评分维度与"点击/分享"分开，专测"愿不愿意点赞"。
# 5 级梯度对应点赞的 5 个驱动：创新 / 优雅好看 / 解决痛点 / 眼前一亮 / 值得更多人看到。
UPVOTE_ANCHORS = [
    "This is nothing I haven't seen before, and I would not upvote it.",
    "It's a decent build but nothing stands out enough to be worth an upvote.",
    "Neat enough that I'd toss it an upvote while scrolling past.",
    "This is cleanly done and solves a real problem, worth an upvote.",
    "This made me stop and think whoa — upvoted instantly so more people see it.",
]


def ssr_pmf(response_text, anchor_statements, embed_fn, epsilon=0.0, temperature=1.0):
    """Compute the SSR probability mass function over ``anchor_statements``.

    Steps (per the specification):

    1. ``embed_fn(text) -> list[float]`` returns the embedding for a text; the
       function itself performs no network request (the caller injects it).
    2. Cosine similarity between ``embed(response_text)`` and each anchor
       embedding is computed.
    3. ``raw_i = sim_i - min(sim) + epsilon`` (``epsilon`` defaults to ``0.0``).
    4. ``raw_i`` is normalised to sum to one (this is the ``temperature == 1``
       case).
    5. Temperature scaling: ``p_i = raw_i ** (1 / T)``, then re-normalised so
       the probabilities sum to one.  ``T == 1`` leaves the distribution
       unchanged; ``T > 1`` flattens it.
    6. The returned list has the same length as ``anchor_statements`` and sums
       to ``1`` within ``1e-6``.

    If the raw mass is degenerate (all-zero, e.g. identical anchors with
    ``epsilon == 0``), a uniform distribution is returned.
    """
    if temperature <= 0:
        raise ValueError("temperature must be positive")

    resp_vec = embed_fn(response_text)
    anchor_vecs = [embed_fn(a) for a in anchor_statements]

    sims = [cosine_similarity(resp_vec, vec) for vec in anchor_vecs]
    min_sim = min(sims)

    raw = [s - min_sim + epsilon for s in sims]

    inv_t = 1.0 / temperature
    raised = [r ** inv_t for r in raw]

    total = sum(raised)
    n = len(anchor_statements)
    if n == 0:
        return []
    if total == 0.0:
        return [1.0 / n] * n

    return [x / total for x in raised]


def ssr_pmf_multi_set(response_text, anchor_sets, embed_fn, **kw):
    """Average ``ssr_pmf`` over multiple anchor sets.

    ``anchor_sets`` is a ``list[list[str]]`` where every inner list holds the
    anchor statements for one set (typically 5 per set).  ``ssr_pmf`` is run
    once per set and the resulting probability vectors are averaged
    element-wise, yielding a single vector of the same length.
    """
    if not anchor_sets:
        return []

    n = len(anchor_sets[0])
    sums = [0.0] * n
    for anchors in anchor_sets:
        probs = ssr_pmf(response_text, anchors, embed_fn, **kw)
        for i in range(n):
            sums[i] += probs[i]

    m = len(anchor_sets)
    return [s / m for s in sums]


def openai_embed(texts, api_key, model="text-embedding-3-small", base_url=None):
    """Embed a list of texts via the OpenAI embeddings API.

    Uses only the standard-library ``urllib`` (no external pip dependencies).
    ``base_url`` is optional and lets callers point at a proxy or a compatible
    endpoint (e.g. ``https://api.openai.com/v1``); ``/embeddings`` is appended
    to it.  The returned embeddings preserve the input order.
    """
    base = (base_url or "https://api.openai.com/v1").rstrip("/")
    url = base + "/embeddings"

    payload = json.dumps({"model": model, "input": texts}).encode("utf-8")

    req = _request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", "Bearer " + api_key)

    # 大批量走远端时，计算+回传可能远超 120s；EMBED_TIMEOUT 可调（秒）。
    try:
        timeout_s = int(os.environ.get("EMBED_TIMEOUT", "600"))
    except ValueError:
        timeout_s = 600

    try:
        with _request.urlopen(req, timeout=timeout_s) as resp:
            body = resp.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise RuntimeError(
            f"OpenAI embeddings request failed with HTTP {exc.code}: {detail}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"OpenAI embeddings request failed: {exc.reason}") from exc

    data = json.loads(body)

    # The API returns items with an ``index`` field; sort by it to preserve the
    # original input order regardless of response ordering.
    items = sorted(data.get("data", []), key=lambda d: d.get("index", 0))
    return [item["embedding"] for item in items]

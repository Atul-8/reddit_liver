"""Tests for the SSR engine (``scripts/ssr.py``).

The tests are plain ``test_`` functions using ``assert``, so they run both under
pytest and standalone (``python scripts/test_ssr.py``).  No third-party
dependencies are required.
"""

from __future__ import annotations

import os
import sys

# Allow ``python scripts/test_ssr.py`` to import ``ssr`` from the same directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ssr import cosine_similarity, ssr_pmf, ssr_pmf_multi_set  # noqa: E402


def _tbl_embed(table):
    """Build a deterministic embed_fn that maps each text to a fixed vector."""
    return lambda text: table[text]


# --- cosine_similarity -------------------------------------------------------


def test_cosine_orthogonal_is_zero():
    assert cosine_similarity([1, 0, 0], [0, 1, 0]) == 0.0


def test_cosine_identical_is_one():
    assert cosine_similarity([1, 0, 0], [1, 0, 0]) == 1.0


def test_cosine_zero_vector_is_zero():
    assert cosine_similarity([1, 2, 3], [0, 0, 0]) == 0.0


# --- ssr_pmf -----------------------------------------------------------------


def test_pmf_sums_to_one():
    table = {
        "resp": [1.0, 0.0, 0.0, 0.0, 0.0, 1.0],
        "a0": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "a1": [0.0, 1.0, 0.0, 0.0, 0.0, 0.0],
        "a2": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
        "a3": [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
        "a4": [0.0, 0.0, 0.0, 0.0, 1.0, 0.0],
    }
    embed = _tbl_embed(table)
    probs = ssr_pmf("resp", ["a0", "a1", "a2", "a3", "a4"], embed)

    assert len(probs) == 5
    assert abs(sum(probs) - 1.0) < 1e-6
    assert all(p >= 0.0 for p in probs)


def test_pmf_similarity_ordering():
    anchors = ["a", "b", "c", "d", "e"]
    table = {
        "a": [1.0, 0.0, 0.0, 0.0, 0.0],
        "b": [0.0, 1.0, 0.0, 0.0, 0.0],
        "c": [0.0, 0.0, 1.0, 0.0, 0.0],
        "d": [0.0, 0.0, 0.0, 1.0, 0.0],
        "e": [0.0, 0.0, 0.0, 0.0, 1.0],
    }
    embed = _tbl_embed(table)

    for k in range(5):
        probs = ssr_pmf(anchors[k], anchors, embed)
        assert probs.index(max(probs)) == k
        # The matching anchor should be strictly the most probable.
        assert probs[k] > max(p for i, p in enumerate(probs) if i != k)


def test_pmf_temperature_flattening():
    anchors = ["a0", "a1", "a2", "a3", "a4"]
    table = {
        "resp": [3.0, 1.0, 0.0],
        "a0": [2.0, 1.0, 0.0],
        "a1": [1.0, 2.0, 0.0],
        "a2": [0.0, 1.0, 2.0],
        "a3": [0.0, 0.0, 1.0],
        "a4": [-1.0, 0.0, 0.0],
    }
    embed = _tbl_embed(table)

    p_t1 = ssr_pmf("resp", anchors, embed, temperature=1.0)
    p_t10 = ssr_pmf("resp", anchors, embed, temperature=10.0)

    assert max(p_t10) < max(p_t1)
    assert abs(sum(p_t10) - 1.0) < 1e-6


def test_pmf_epsilon_lifts_zero_category():
    anchors = ["a", "b", "c", "d", "e"]
    table = {
        "a": [1.0, 0.0, 0.0, 0.0, 0.0],
        "b": [0.0, 1.0, 0.0, 0.0, 0.0],
        "c": [0.0, 0.0, 1.0, 0.0, 0.0],
        "d": [0.0, 0.0, 0.0, 1.0, 0.0],
        "e": [0.0, 0.0, 0.0, 0.0, 1.0],
    }
    embed = _tbl_embed(table)

    p_no_eps = ssr_pmf("a", anchors, embed, epsilon=0.0)
    p_eps = ssr_pmf("a", anchors, embed, epsilon=0.5)

    # With epsilon=0 the non-matching (min-similarity) categories are zero.
    assert p_no_eps[1] == 0.0
    # With epsilon>0 the previously-zero category becomes positive.
    assert p_eps[1] > 0.0
    assert abs(sum(p_eps) - 1.0) < 1e-6


# --- ssr_pmf_multi_set -------------------------------------------------------


def test_pmf_multi_set_averages_and_sums_to_one():
    set1 = ["a", "b", "c", "d", "e"]
    set2 = ["b", "a", "c", "d", "e"]
    table = {
        "a": [1.0, 0.0, 0.0, 0.0, 0.0],
        "b": [0.0, 1.0, 0.0, 0.0, 0.0],
        "c": [0.0, 0.0, 1.0, 0.0, 0.0],
        "d": [0.0, 0.0, 0.0, 1.0, 0.0],
        "e": [0.0, 0.0, 0.0, 0.0, 1.0],
    }
    embed = _tbl_embed(table)

    probs = ssr_pmf_multi_set("a", [set1, set2], embed)

    assert len(probs) == 5
    assert abs(sum(probs) - 1.0) < 1e-6
    # Averaging the two orderings should still put the matching anchor first.
    assert probs.index(max(probs)) == 0


def _main():
    tests = [
        (name, obj)
        for name, obj in sorted(globals().items())
        if name.startswith("test_") and callable(obj)
    ]
    for name, obj in tests:
        obj()
        print(f"PASS {name}")
    print(f"\n{len(tests)} tests passed")


if __name__ == "__main__":
    _main()

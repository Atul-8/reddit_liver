"""Segment the upvote reactions by persona attributes.

For each persona group (role / ecosystem / ai attitude / tech level), report:
  - upvote rate
  - top UP reasons (verbatim)
  - top NOVOTE reasons (verbatim)
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LIB_DEFAULT = os.path.join(
    os.environ.get("PERSONA_DIR", "references"), "persona-library.json")
LIB = os.environ.get("SEG_LIB", LIB_DEFAULT)


def load_personas():
    if not os.path.exists(LIB):
        fallback = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "references", "persona-sample.json")
        if os.path.exists(fallback):
            print(f"[analyze_segments] 找不到 {LIB}，回退内置样例 {fallback}")
            path = fallback
        else:
            raise FileNotFoundError(f"找不到人才库 {LIB}；设 PERSONA_DIR 或用内置 references/persona-sample.json")
    else:
        path = LIB
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict):
        for k in ("personas", "items", "data"):
            if k in data:
                data = data[k]
                break
    return {p["id"]: p for p in data}


def load_reactions(path):
    out = []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
            t = d["text"]
            if t.startswith("(error:"):
                continue
            low = t.lower().lstrip(" *")
            if low.startswith("upvote"):
                out.append((d["pid"], "UP", t))
            elif low.startswith("novote"):
                out.append((d["pid"], "NOVOTE", t))
        except Exception:
            pass
    return out


def seg_by(reactions, personas, field_fn, top_n=8):
    groups = defaultdict(lambda: {"up": 0, "no": 0, "up_reasons": [], "no_reasons": []})
    for pid, vote, text in reactions:
        p = personas.get(pid)
        if not p:
            continue
        key = field_fn(p)
        g = groups[key]
        if vote == "UP":
            g["up"] += 1
            g["up_reasons"].append(text)
        else:
            g["no"] += 1
            g["no_reasons"].append(text)
    rows = []
    for k, g in groups.items():
        n = g["up"] + g["no"]
        if n < 15:
            continue
        rows.append((k, n, g["up"], g["no"], g["up"] * 100 // n))
    rows.sort(key=lambda r: -r[1])
    return rows, groups


def sample_reasons(reasons, n=3):
    """Pick short, distinct reasons."""
    seen = set()
    out = []
    for r in reasons:
        body = re.sub(r"^(UPVOTE|NOVOTE)\s*[-—:]\s*", "", r, flags=re.I).strip()
        key = body[:40].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(body[:130])
        if len(out) >= n:
            break
    return out


def main():
    reactions_path = sys.argv[1] if len(sys.argv) > 1 else "out/reactions_upvote.jsonl"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "out/upvote_segments.json"
    personas = load_personas()
    reactions = load_reactions(reactions_path)
    print(f"persona library: {len(personas)}  reactions: {len(reactions)}")

    fields = {
        "role": lambda p: p.get("role", "?"),
        "ecosystem": lambda p: p.get("ecosystem", "?"),
        "ai_attitude": lambda p: p.get("ai_attitude", "?"),
        "tech_level": lambda p: p.get("tech", "?"),
    }

    report = {}
    for fname, fn in fields.items():
        rows, groups = seg_by(reactions, personas, fn)
        print(f"\n{'='*78}\n### {fname}")
        seg_out = []
        for k, n, up, no, rate in rows[:12]:
            g = groups[k]
            print(f"\n  {k:<22} n={n:<4} upvote={rate:>2}%  (UP={up} NO={no})")
            if up >= 3:
                for s in sample_reasons(g["up_reasons"], 2):
                    print(f"      👍 {s}")
            if no >= 3:
                for s in sample_reasons(g["no_reasons"], 2):
                    print(f"      👎 {s}")
            seg_out.append({"key": k, "n": n, "upvote_pct": rate,
                            "up_reasons": sample_reasons(g["up_reasons"], 3),
                            "no_reasons": sample_reasons(g["no_reasons"], 3)})
        report[fname] = seg_out

    json.dump(report, open(out_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\nsaved -> {out_path}")


if __name__ == "__main__":
    main()
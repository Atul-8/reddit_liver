"""用 AI 警察人才库（6000 人）审一篇文章的「AI 味」。

与 score_post.py 不同：这里把 persona 的 attack_style / check_criteria / verdict_style /
grammar_stance / trigger_line 全部注入 prompt，让它按各自风格逐条挑 AI 痕迹。

用法:
    python scripts/score_ai_flavor.py --post posts/my-post.json
    python scripts/score_ai_flavor.py --file docs/ARTICLE.md --num 200

Env: PERSONA_DIR / PERSONA_LIB(默认 ai-police) / NUM_PERSONAS / CHAT_* / AIFLAVOR_TAG
输出: out/aiflavor_<tag>.jsonl（逐条，可续跑）、out/aiflavor_<tag>_summary.json
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 必须在 import pipeline_1000 之前设：它在导入时会读 .env 并 setdefault PERSONA_LIB
os.environ["PERSONA_LIB"] = os.environ.get("PERSONA_LIB_OVERRIDE") or "persona-library-ai-police.json"
from scripts.pipeline_1000 import call_chat, load_library  # noqa: E402


def tag_of(text: str) -> str:
    if os.environ.get("AIFLAVOR_TAG"):
        return os.environ["AIFLAVOR_TAG"]
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:8]


def build_prompt(p: dict) -> str:
    checks = p.get("check_criteria") or p.get("ai_hate_targets") or []
    bullets = "\n".join(f"- {c}" for c in checks)
    bio = p.get("bio") or p.get("prompt_line") or ""
    return (
        f"{bio}\n\n"
        f"You are reading a post. You are extremely alert to AI-generated prose.\n"
        f"Your attack style: {p.get('attack_style', 'cold_analysis')}.\n"
        f"You always check these tells, one by one:\n{bullets}\n"
        f"Your verdict style: {p.get('verdict_style', 'one blunt sentence')}.\n"
        f"Your grammar stance: {p.get('grammar_stance', 'flags translation-ese')}.\n"
        f"Your trigger: {p.get('trigger_line', 'anything that smells like a template')}.\n\n"
        f"Read the post below. Reply in EXACTLY two lines:\n"
        f"VERDICT: AI | HUMAN | UNSURE - one sentence why\n"
        f"EVIDENCE: quote the single most AI-smelling fragment verbatim (<=20 words); "
        f"write NONE if you voted HUMAN.\n"
        f"No pleasantries, no summary of the post. Reply in the language of the post."
    )


def parse(text: str) -> tuple[str, str]:
    verdict, evidence = "UNKNOWN", ""
    for line in (text or "").splitlines():
        low = line.strip().lower()
        if low.startswith("verdict"):
            m = re.search(r"(ai|human|unsure)", low)
            if m:
                verdict = m.group(1).upper()
        elif low.startswith("evidence"):
            evidence = line.split(":", 1)[-1].strip()
    return verdict, evidence


def load_post(args) -> tuple[str, str]:
    if args.post:
        d = json.load(open(args.post, encoding="utf-8"))
        return d.get("title", ""), d.get("body") or d.get("opening") or ""
    return "", open(args.file, encoding="utf-8").read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--post", help="帖子 JSON（title/body）")
    ap.add_argument("--file", help="纯文本/Markdown 文章")
    ap.add_argument("--num", type=int, default=int(os.environ.get("NUM_PERSONAS", "200")))
    args = ap.parse_args()
    if not args.post and not args.file:
        raise SystemExit("需要 --post 或 --file")

    title, body = load_post(args)
    article = f'Title: "{title}"\n\n{body}' if title else body
    tag = tag_of(article)
    os.makedirs("out", exist_ok=True)
    jsonl = f"out/aiflavor_{tag}.jsonl"

    personas = load_library(args.num, [], [], [])
    print(f"ai-police personas: {len(personas)}  tag: {tag}", flush=True)

    done = {}
    if os.path.exists(jsonl):
        for line in open(jsonl, encoding="utf-8"):
            try:
                d = json.loads(line)
                if d.get("verdict") in ("AI", "HUMAN", "UNSURE"):
                    done[d["pid"]] = d
            except Exception:
                pass
        print(f"resumed {len(done)}", flush=True)

    todo = [p for p in personas if p["id"] not in done]

    def gen(p):
        try:
            return p["id"], call_chat(build_prompt(p), article)
        except Exception as e:
            return p["id"], f"(error: {e})"

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=int(os.environ.get("CHAT_WORKERS", "20"))) as ex:
        futs = [ex.submit(gen, p) for p in todo]
        for fut in as_completed(futs):
            pid, text = fut.result()
            verdict, evidence = parse(text)
            rec = {"pid": pid, "verdict": verdict, "evidence": evidence, "raw": text}
            done[pid] = rec
            with open(jsonl, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"generated in {time.time()-t0:.0f}s", flush=True)

    by_id = {p["id"]: p for p in personas}
    counts = Counter(r["verdict"] for r in done.values())
    weighted = defaultdict(float)
    per_style = defaultdict(Counter)
    evidences = []
    for pid, r in done.items():
        p = by_id.get(pid, {})
        w = float(p.get("ai_hate_intensity") or 3)
        weighted[r["verdict"]] += w
        per_style[p.get("attack_style", "?")][r["verdict"]] += 1
        if r["verdict"] == "AI" and r["evidence"] and r["evidence"].upper() != "NONE":
            evidences.append(r["evidence"][:120])

    total_w = sum(weighted.values()) or 1.0
    n = sum(counts.values()) or 1
    print(f"\n判定分布: {dict(counts)}")
    print(f"按仇恨强度加权: AI={weighted['AI']/total_w*100:.0f}%  "
          f"HUMAN={weighted['HUMAN']/total_w*100:.0f}%  UNSURE={weighted['UNSURE']/total_w*100:.0f}%")

    print("\n按攻击风格的 AI 判定率:")
    for style, c in sorted(per_style.items(), key=lambda kv: -sum(kv[1].values())):
        s = sum(c.values())
        if s >= 5:
            print(f"  {style:<15} n={s:<4} AI={c['AI']*100//s}%")

    print("\n最常被指出的 AI 痕迹（原话摘录）:")
    for ev, k in Counter(evidences).most_common(10):
        print(f"  {k:>3}x  {ev}")

    json.dump({"tag": tag, "personas": len(personas), "counts": dict(counts),
               "weighted_pct": {k: round(v / total_w * 100, 1) for k, v in weighted.items()},
               "per_style": {k: dict(v) for k, v in per_style.items()},
               "top_evidence": Counter(evidences).most_common(20)},
              open(f"out/aiflavor_{tag}_summary.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\nsaved -> {jsonl} / out/aiflavor_{tag}_summary.json")


if __name__ == "__main__":
    main()

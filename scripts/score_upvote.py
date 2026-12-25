"""Score ONE post's UP-VOTE dimension against the targeted audience pool.

Separate from the click/gravity dimension. The persona reads the post and decides
whether to upvote; reactions embed onto UPVOTE_ANCHORS (innovation / elegance /
pain-point / wow / worth-seeing).

Usage: python scripts/score_upvote.py
Env: NUM_PERSONAS, TARGETED, GIF_MODE, CHAT_*/EMBED_*
"""
import json
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.pipeline_1000 import call_chat, load_library
import scripts.ssr as ssr

POST = {
    "title": "I measured ESPHome vs Matter on pure Thread for HA — can it go any lower? 🤔",
    "gif": (
        "GIF preview (autoplays in the feed): a current trace on the XIAO ESP32-C5 + BME680, "
        "the graph dropping to the 0.16 mA sleep floor, then a bar chart of per-cycle charge for "
        "ESPHome vs Matter deep sleep."
    ),
    "body": (
        "Same XIAO ESP32-C5 + BME680, pure Thread, no Wi-Fi/BLE. 7 firmware variants, 1800s each, "
        "current tapped inline at USB-C, 10kHz sampling archived at 10Hz. All deep-sleep variants run "
        "a 120s cycle. Single board, single run — reference only, a real project should be lower.\n\n"
        "Results 📊\n"
        "Mode | Charge / 120s | Notes\n"
        "Pure sleep | 5.2 µAh | Floor, no wake\n"
        "ESPHome DS @80MHz | 35.0 µAh | 6s awake + 114s asleep\n"
        "ESPHome DS @160MHz | 42.5 µAh | same cycle\n"
        "Matter DS @80MHz | 64.4 µAh | 7s awake + 113s asleep\n"
        "Matter DS @160MHz | 72.0 µAh | same cycle\n"
        "ESPHome always-on | 130 µAh | light sleep + API\n"
        "Matter online | 792 µAh | commissioned, subscriptions live\n\n"
        "About that arithmetic 🧮\n"
        "Yes, 39.46mA × 6s ≈ 66µAh, not 35.0µAh. I know. The awake average is not constant across "
        "the wake window — 35.0 is the integrated charge from the CSV, not avg×time. Matter DS "
        "@80MHz is 28.74mA × 7s ≈ 56µAh + sleep ≈ 61µAh, close to 64.4. So the 35.0 number is real, "
        "but the \"avg current × wake time\" shortcut does not work here. Raw CSV is in the repo if "
        "you want to check the integration.\n\n"
        "What I think I'm seeing 🔍\n"
        "Matter DS @80MHz lands around 64.4 µAh per cycle vs ESPHome 35.0 µAh — roughly 1.8x, but "
        "this is one board, one run, so treat it as a data point not a verdict.\n"
        "Its awake average is actually lower (28.74 vs 39.46mA), which is why the avg×time shortcut "
        "misleads.\n"
        "The gap looks structural rather than radio-related: Matter drops off HA when asleep, "
        "subscriptions don't survive a reboot, so every wake does full boot + Thread re-attach + "
        "CASE round trips.\n"
        "Always-on at 3.9 / 23.8mA doesn't look like a low-power mode to me.\n\n"
        "Clock speed 📉\n"
        "160→80MHz: ESPHome DS ~18% less charge, Matter DS ~11% less, 15–25% overall. Free if you "
        "don't need the clock.\n\n"
        "How I'd save more power in a real project 🔧\n"
        "Stretch the sleep interval — temp/humidity doesn't need 120s. 5–15 min dilutes wake energy a lot.\n"
        "Cut hardware leakage: LDO quiescent current, pull-up resistors, indicator LEDs.\n"
        "Buck-boost PMIC to use the full battery range — usually another 10–25%.\n\n"
        "One thing this test doesn't cover 🤷\n"
        "Matter 1.4+ has ICD for this sleep-then-wake pattern. This repo doesn't test it — partly "
        "because ESPHome doesn't natively support Matter, so a fair ICD comparison inside this same "
        "framework isn't really possible yet. On the HA side, ICD support is still maturing: protocol "
        "handles it, but HA hasn't fully figured out how to show \"sleeping by design\" vs \"actually "
        "offline\" in the UI. So if you're running battery Matter sensors and seeing them drop off HA, "
        "ICD is the spec-level answer, but the ecosystem isn't quite there. Curious what people running "
        "battery Thread devices are actually seeing.\n\n"
        "🔗 https://github.com/Atul-8/thread-power-lab"
    ),
}

if os.environ.get("POST_FILE"):
    _post = json.load(open(os.environ["POST_FILE"], encoding="utf-8"))
    POST = {"title": _post["title"],
            "gif": _post.get("gif", ""),
            "body": _post.get("body", "")}

EB = os.environ.get("EMBED_BASE", "http://127.0.0.1:11434/v1")
EM = os.environ.get("EMBED_MODEL", "bge-m3")
EK = os.environ.get("EMBED_KEY", "ollama")
EBATCH = int(os.environ.get("EMBED_BATCH", "64"))

cache = {}


def warm_embed_cache(texts):
    """批量预嵌入：大批次 + 并发 + 向量落盘缓存 + 重试。

    崩溃重跑时已嵌入的向量直接从 out/emb_<tag>.jsonl 读回，不再重复付费。
    """
    from concurrent.futures import ThreadPoolExecutor
    cache_file = os.environ.get("EMBED_CACHE_FILE")
    if cache_file and os.path.exists(cache_file):
        for line in open(cache_file, encoding="utf-8"):
            try:
                d = json.loads(line)
                cache[d["t"]] = d["v"]
            except Exception:
                pass
        print(f"embed cache: {len(cache)} vectors loaded", flush=True)
    todo = [t for t in dict.fromkeys(texts) if t not in cache]
    if not todo:
        return
    chunks = [todo[i:i + EBATCH] for i in range(0, len(todo), EBATCH)]
    workers = max(1, int(os.environ.get("EMBED_CONCURRENCY", "4")))

    def run_chunk(chunk):
        vecs = None
        for attempt in range(6):
            try:
                vecs = ssr.openai_embed(chunk, api_key=EK, model=EM, base_url=EB)
                break
            except Exception as e:
                print(f"  embed chunk retry {attempt + 1}: {str(e)[:90]}", flush=True)
                time.sleep(8 * (attempt + 1))
        if vecs is None:
            raise RuntimeError("embed chunk failed after 6 retries")
        for t, v in zip(chunk, vecs):
            cache[t] = v
        if cache_file:
            with open(cache_file, "a", encoding="utf-8") as f:
                for t, v in zip(chunk, vecs):
                    f.write(json.dumps({"t": t, "v": v}, ensure_ascii=False) + "\n")
        return len(chunk)

    done_n = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n in ex.map(run_chunk, chunks):
            done_n += n
            print(f"  embed {done_n}/{len(todo)}", flush=True)


def embed_fn(t):
    if t not in cache:
        cache[t] = ssr.openai_embed([t], api_key=EK, model=EM, base_url=EB)[0]
    return cache[t]


def normalize_reaction(text):
    t = (text or "").replace("\u200b", "").strip()
    t = re.sub(r"^(actually|well|honestly)\b[\s,.:;\-—–]*", "", t, flags=re.I).strip()
    return t


def classify_vote(text):
    low = normalize_reaction(text).lower().lstrip(" *")
    if low.startswith("upvote"):
        return "upvote"
    if low.startswith("novote"):
        return "novote"
    return "other"


def main():
    n = int(os.environ.get("NUM_PERSONAS", "5000"))
    regions = [r.strip() for r in os.environ.get("REGIONS", "foreign").split(",") if r.strip()]
    if os.environ.get("TARGETED"):
        ecos = ["esp32", "esp8266", "rtlsdr", "hackrf", "netsec", "reversing", "freertos", "zephyr"]
        personas = load_library(n, [], [], regions, None, ecos)
    else:
        personas = load_library(n, [], [], regions)
    print(f"personas: {len(personas)}", flush=True)

    if os.environ.get("GIF_MODE"):
        stimulus = f'Title: "{POST["title"]}"\n{POST["gif"]}\nBody: {POST["body"]}'
        feed_ctx = ("You are scrolling the r/esp32 feed. A post appears with this title, and the GIF "
                    "preview autoplays right below it. You then read the post. ")
    else:
        stimulus = f'Title: "{POST["title"]}"\nBody: {POST["body"]}'
        feed_ctx = "You read this post. "

    def gen(p):
        st = p.get("stance", "")
        system = (f"{p['desc']} Your stance on this topic: {st}. "
                  f"{feed_ctx}Do you upvote it? Reply in exactly this form on one line: "
                  f"UPVOTE or NOVOTE, then a dash and one sentence why.")
        try:
            return p["id"], call_chat(system, stimulus)
        except Exception as e:
            return p["id"], f"(error: {e})"

    # 断点续跑：每条反应生成后立即 append 到 JSONL；重启时先读回已完成部分。
    # 按帖子标题 hash 隔离，避免不同帖共用同一份缓存导致串味。
    # 分片：SHARD_IDX/SHARD_COUNT 同时设置时，本进程只做 todos[idx::count]，
    # 写入独立分片文件；汇总进程不带 SHARD env，glob 读回全部分片后直接出分。
    import hashlib
    import glob as _glob
    post_tag = os.environ.get("POST_TAG") or hashlib.md5(
        json.dumps(POST, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
    shard_idx = os.environ.get("SHARD_IDX")
    shard_count = os.environ.get("SHARD_COUNT")
    os.makedirs("out", exist_ok=True)
    if shard_idx is not None and shard_count:
        jsonl_path = f"out/reactions_upvote_{post_tag}__s{shard_idx}.jsonl"
    else:
        jsonl_path = f"out/reactions_upvote_{post_tag}.jsonl"
    reactions = {}
    shard_files = sorted(_glob.glob(f"out/reactions_upvote_{post_tag}*.jsonl"))
    for path in shard_files:
        for line in open(path, encoding="utf-8"):
            try:
                d = json.loads(line)
                t = normalize_reaction(d.get("text") or "")
                # 只保留有效 UPVOTE/NOVOTE 记录；error 视为未完成
                if not t.startswith("(error:") and classify_vote(t) in ("upvote", "novote"):
                    reactions[d["pid"]] = t
            except Exception:
                pass
    print(f"resumed {len(reactions)} ok reactions from {len(shard_files)} file(s)", flush=True)

    todos = [p for p in personas if p["id"] not in reactions]
    if shard_idx is not None and shard_count:
        todos = todos[int(shard_idx)::int(shard_count)]
        print(f"shard {shard_idx}/{shard_count}: todo {len(todos)}", flush=True)
    print(f"todo: {len(todos)} remaining ({len(reactions)} already done)", flush=True)

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=int(os.environ.get("CHAT_WORKERS", "32"))) as ex:
        futs = [ex.submit(gen, p) for p in todos]
        done = 0
        for fut in as_completed(futs):
            pid, text = fut.result()
            reactions[pid] = text
            with open(jsonl_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"pid": pid, "text": text}, ensure_ascii=False) + "\n")
            done += 1
            if done % 500 == 0:
                print(f"  gen {done}/{len(todos)}, {time.time() - t0:.0f}s", flush=True)
    print(f"generated {len(reactions)} reactions total in {time.time() - t0:.0f}s", flush=True)

    # 分片模式只负责生成：嵌入与评分由汇总进程（无 SHARD env）统一做，
    # 否则 N 个分片各嵌一遍全量会把远端节点打死。
    if shard_idx is not None and shard_count:
        print(f"shard {shard_idx}/{shard_count} generation done; aggregate will score", flush=True)
        return

    warm_embed_cache(list(reactions.values()) + list(ssr.UPVOTE_ANCHORS))

    up = nov = errs = 0
    scores = []
    reasons_up = Counter()
    reasons_no = Counter()
    for pid, raw in reactions.items():
        text = normalize_reaction(raw)
        if text.startswith("(error:"):
            errs += 1
            continue
        kind = classify_vote(text)
        if kind == "upvote":
            up += 1
            reasons_up[text[:90]] += 1
        elif kind == "novote":
            nov += 1
            reasons_no[text[:90]] += 1
        try:
            pmf = ssr.ssr_pmf(text, ssr.UPVOTE_ANCHORS, embed_fn, epsilon=0.0, temperature=1.0)
            scores.append(sum((i + 1) * p for i, p in enumerate(pmf)))
        except Exception:
            pass

    total = len(reactions) - errs
    mean = sum(scores) / len(scores) if scores else 0.0
    upvotable = sum(1 for s in scores if s >= 3.5) / len(scores) if scores else 0.0
    wow = sum(1 for s in scores if s >= 4.0) / len(scores) if scores else 0.0

    print("\n" + "=" * 72)
    print(f"UPVOTE SCORE — {len(personas)} personas (GIF={bool(os.environ.get('GIF_MODE'))})")
    print("=" * 72)
    print(f"  UPVOTE : {up} ({up * 100 // max(total, 1)}%)")
    print(f"  NOVOTE : {nov} ({nov * 100 // max(total, 1)}%)")
    print(f"  errors : {errs}")
    print(f"  upvote SSR mean : {mean:.3f}")
    print(f"  upvotable% (>=3.5): {upvotable * 100:.0f}%")
    print(f"  whoa%     (>=4.0): {wow * 100:.0f}%")

    print("\n  top UPVOTE reasons:")
    for r, c in reasons_up.most_common(6):
        print(f"    {c:>4}x  {r}")
    print("\n  top NOVOTE reasons:")
    for r, c in reasons_no.most_common(8):
        print(f"    {c:>4}x  {r}")

    os.makedirs("out", exist_ok=True)
    tag = "gif" if os.environ.get("GIF_MODE") else "text"
    out_path = f"out/post_upvote_{post_tag}_{tag}.json"
    json.dump({"post": POST, "personas": len(personas), "upvote": up, "novote": nov,
               "errors": errs, "upvote_mean": mean, "upvotable_pct": upvotable,
               "whoa_pct": wow, "reasons_up": dict(reasons_up), "reasons_no": dict(reasons_no),
               "gif_mode": bool(os.environ.get("GIF_MODE"))},
              open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n  saved -> {out_path}")


if __name__ == "__main__":
    main()
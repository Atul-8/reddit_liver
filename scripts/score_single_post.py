"""Score ONE full post against personas: STOP/SCROLL decision + SSR gravity.

Stimulus = title + opening (what a Reddit feed shows before expanding).
Reactions by a chat LLM, embeddings by bge-m3.

Usage: python scripts/score_single_post.py
Env: NUM_PERSONAS, TARGETED, CHAT_*/EMBED_*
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
    "opening": (
        "Same XIAO ESP32-C5 + BME680, pure Thread, no Wi-Fi/BLE. 7 firmware variants, 1800s each, "
        "current tapped inline at USB-C, 10kHz sampling archived at 10Hz. All deep-sleep variants run "
        "a 120s cycle. Single board, single run — reference only, a real project should be lower.\n\n"
        "Results 📊\n"
        "Mode\tCharge / 120s\tNotes\n"
        "Pure sleep\t5.2 µAh\tFloor, no wake\n"
        "ESPHome DS @80MHz\t35.0 µAh\t6s awake + 114s asleep\n"
        "ESPHome DS @160MHz\t42.5 µAh\tsame cycle\n"
        "Matter DS @80MHz\t64.4 µAh\t7s awake + 113s asleep\n"
        "Matter DS @160MHz\t72.0 µAh\tsame cycle\n"
        "ESPHome always-on\t130 µAh\tlight sleep + API\n"
        "Matter online\t792 µAh\tcommissioned, subscriptions live\n\n"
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
        "CASE round trips."
    ),
}

if os.environ.get("POST_FILE"):
    _post = json.load(open(os.environ["POST_FILE"], encoding="utf-8"))
    POST = {"title": _post["title"],
            "opening": _post.get("opening") or _post.get("body", "")}

EB = os.environ.get("EMBED_BASE", "http://127.0.0.1:11434/v1")
EM = os.environ.get("EMBED_MODEL", "bge-m3")
EK = os.environ.get("EMBED_KEY", "ollama")
EBATCH = int(os.environ.get("EMBED_BATCH", "64"))

ANCHORS = [
    ["I would skip this and not engage with it.",
     "This is mildly interesting but I would probably scroll past.",
     "I am not sure whether this is worth engaging with.",
     "This is interesting and I would likely read and upvote it.",
     "This is unmissable and I must read and share it."],
    ["This does not grab my attention and I would ignore it.",
     "This catches my eye a little but I would move on.",
     "This might hold my attention but I am undecided.",
     "This holds my attention and I would engage with it.",
     "This is compelling and I would eagerly share it with others."],
    ["This is forgettable and I would not share it.",
     "This is somewhat notable but not worth sharing.",
     "This is okay but I am unsure if I would share it.",
     "This is worth sharing and likely to get attention.",
     "This has huge viral potential and I must spread it."],
    ["This offers me nothing and I would skip it.",
     "This is of little value to me and I would likely skip it.",
     "This is of uncertain value and I might ignore it.",
     "This is valuable and I would read and upvote it.",
     "This is extremely valuable and I would definitely share it."],
]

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


def classify_click(text):
    low = normalize_reaction(text).lower().lstrip(" *")
    if low.startswith("stop"):
        return "stop"
    if low.startswith("scroll"):
        return "scroll"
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

    stimulus = f'Title: "{POST["title"]}"\nOpening: {POST["opening"]}'

    def gen(p):
        st = p.get("stance", "")
        system = (f"{p['desc']} Your stance on this topic: {st}. "
                  f"You are scrolling Reddit and a post appears (title + opening). Decide fast. "
                  f"Reply in exactly this form on one line: "
                  f"STOP or SCROLL, then a dash and one sentence why.")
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
        jsonl_path = f"out/reactions_click_{post_tag}__s{shard_idx}.jsonl"
    else:
        jsonl_path = f"out/reactions_click_{post_tag}.jsonl"
    reactions = {}
    shard_files = sorted(_glob.glob(f"out/reactions_click_{post_tag}*.jsonl"))
    for path in shard_files:
        for line in open(path, encoding="utf-8"):
            try:
                d = json.loads(line)
                t = normalize_reaction(d.get("text") or "")
                # 只保留有效 STOP/SCROLL 记录；error 视为未完成
                if not t.startswith("(error:") and classify_click(t) in ("stop", "scroll"):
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

    warm_embed_cache(list(reactions.values()) + [a for _set in ANCHORS for a in _set])

    stops = scrolls = others = errs = 0
    scores = []
    for raw in reactions.values():
        text = normalize_reaction(raw)
        if text.startswith("(error:"):
            errs += 1
            continue
        kind = classify_click(text)
        if kind == "stop":
            stops += 1
        elif kind == "scroll":
            scrolls += 1
        else:
            others += 1
        try:
            pmf = ssr.ssr_pmf_multi_set(text, ANCHORS, embed_fn, epsilon=0.0, temperature=1.0)
            scores.append(sum((i + 1) * p for i, p in enumerate(pmf)))
        except Exception:
            pass

    total = len(reactions) - errs
    mean = sum(scores) / len(scores) if scores else 0.0
    low_pct = sum(1 for s in scores if s < 2.5) / len(scores) if scores else 0.0
    high_pct = sum(1 for s in scores if s > 3.5) / len(scores) if scores else 0.0

    print("\n" + "=" * 72)
    print(f"CLICK/GRAVITY SCORE — {len(personas)} personas")
    print("=" * 72)
    print(f"  STOP   : {stops} ({stops * 100 // max(total, 1)}%)")
    print(f"  SCROLL : {scrolls} ({scrolls * 100 // max(total, 1)}%)")
    print(f"  other  : {others}   errors: {errs}")
    print(f"  SSR mean : {mean:.3f}")
    print(f"  low%={low_pct * 100:.0f}  high%={high_pct * 100:.0f}")

    os.makedirs("out", exist_ok=True)
    json.dump({"post": POST, "personas": len(personas),
               "stop": stops, "scroll": scrolls, "other": others, "errors": errs,
               "ssr_mean": mean, "low_pct": low_pct, "high_pct": high_pct},
              open(f"out/post_score_{post_tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n  saved -> out/post_score_{post_tag}.json")


if __name__ == "__main__":
    main()
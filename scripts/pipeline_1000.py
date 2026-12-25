"""1000-persona multi-polar SSR pipeline.

Persona dimensions are grounded in:
  - Pew Research 2025 (Americans' AI views; 57% high risk vs 25% high benefit)
  - Reddit developer sentiment study (48% positive / 51% neutral / 1% negative)
  - Big Five / Dark Triad as AI-attitude predictors
  - Hofstede national culture moderating AI adoption
  - Technology Acceptance Model (perceived usefulness + ease of use)

Multi-polar: personas span enthusiast -> pragmatic -> cautious -> concerned -> doomer,
crossed with personality (Big Five), culture, community and engagement style.
Reactions are written by the chat model (GLM-5.3-flash); embeddings by bge-m3.

Env:
  CHAT_BASE / CHAT_KEY / CHAT_MODEL  (default GLM-5.3-flash)
  EMBED_BASE / EMBED_MODEL          (default Ollama bge-m3)
  NUM_PERSONAS (default 1000)
"""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.ssr as ssr

def _load_dotenv():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, ".env")
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()

CHAT_BASE = os.environ.get("CHAT_BASE", "https://open.bigmodel.cn/api/paas/v4")
CHAT_KEY = os.environ.get("CHAT_KEY", "")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "glm-5.3-flash")
EMBED_BASE = os.environ.get("EMBED_BASE", "http://127.0.0.1:11434/v1")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")

SET_A = ["I would skip this and not engage with it.",
         "This is mildly interesting but I would probably scroll past.",
         "I am not sure whether this is worth engaging with.",
         "This is interesting and I would likely read and upvote it.",
         "This is unmissable and I must read and share it."]
SET_B = ["This does not grab my attention and I would ignore it.",
         "This catches my eye a little but I would move on.",
         "This might hold my attention but I am undecided.",
         "This holds my attention and I would engage with it.",
         "This is compelling and I would eagerly share it with others."]
SET_C = ["This is forgettable and I would not share it.",
         "This is somewhat notable but not worth sharing.",
         "This is okay but I am unsure if I would share it.",
         "This is worth sharing and likely to get attention.",
         "This has huge viral potential and I must spread it."]
SET_D = ["This offers me nothing and I would skip it.",
         "This is of little value to me and I would likely skip it.",
         "This is of uncertain value and I might ignore it.",
         "This is valuable and I would read and upvote it.",
         "This is extremely valuable and I would definitely share it."]
ANCHOR_SETS = [SET_A, SET_B, SET_C, SET_D]

ANGLES = {
    "A_hidden_sdr": "I found the ESP32-C5's hidden SDR — a $12 pocket spectrum analyzer",
    "B_game_lag":   "I built a $12 RF scanner that accidentally fixed my game lag",
    "C_hidden_cam": "I built a $12 device to spot hidden cameras and rogue WiFi",
    "D_survey":     "I designed a decent inexpensive RF detection survey gadget",
    "E_no_solder":  "No-solder $12 spectrum analyzer kit — 4.5cm, 3D-printed case",
}

# ---- research-grounded dimensions ----
AI_ATTITUDE = [
    ("enthusiast", "AI-positive, excited by new tools", 0.20),
    ("pragmatic", "judges AI by useful output", 0.35),
    ("cautious", "open but worried about risks", 0.25),
    ("concerned", "risk-averse, skeptical of hype", 0.15),
    ("doomer", "hostile to AI hype, mocks it", 0.05),
]
TECH = [
    ("early adopter", "tries new hardware/software first", 0.20),
    ("pragmatic user", "adopts if it clearly helps", 0.40),
    ("skeptic", "needs proof before adopting", 0.30),
    ("laggard", "sticks to proven tools", 0.10),
]
PERSONALITY = [
    ("curious", "high openness, loves to experiment", "You especially love novel technical details."),
    ("careful", "high conscientiousness, wants reproducible detail", "You demand reproducible evidence and numbers."),
    ("easygoing", "high agreeableness, friendly", "You're generally friendly and encouraging."),
    ("contrarian", "low agreeableness, likes to argue", "You like to push back and play devil's advocate."),
    ("anxious", "high neuroticism, risk-averse", "You worry about safety and privacy implications."),
]
CULTURE = ["US", "UK", "EU", "Canada", "Australia", "India", "Singapore"]
PLATFORMS = ["r/esp32", "r/RTLSDR", "r/SideProject", "r/cybersecurity",
             "r/electronics", "r/arduino", "r/programming", "r/embedded"]
STYLES = ["lurker", "commenter", "sharer", "troll"]

STANCE = {
    "enthusiast": "You often get excited, upvote and share new tech.",
    "pragmatic": "You judge by substance: if it's real, you engage; if not, you skip.",
    "cautious": "You are open but worried about gimmicks and risks.",
    "concerned": "You are skeptical and quick to point out flaws or overhyping.",
    "doomer": "You mock AI hype and tend to downvote or skip it.",
}


def weighted_choice(items):
    total = sum(w for _, w in items)
    r = random.random() * total
    acc = 0.0
    for v, w in items:
        acc += w
        if r <= acc:
            return v
    return items[-1][0]


def make_personas(n=1000, seed=42):
    random.seed(seed)
    out = []
    for i in range(n):
        platform = random.choice(PLATFORMS)
        ai = weighted_choice([(a, w) for a, _, w in AI_ATTITUDE])
        ai_desc = next(d for a, d, _ in AI_ATTITUDE if a == ai)
        tech = weighted_choice([(t, w) for t, _, w in TECH])
        tech_desc = next(d for t, d, _ in TECH if t == tech)
        pers, pers_desc, pers_mod = random.choice(PERSONALITY)
        culture = random.choice(CULTURE)
        style = random.choice(STYLES)
        stance = STANCE[ai]
        desc = (f"You are a {culture} {style} on {platform}. {pers_desc}. "
                f"AI attitude: {ai_desc}. Tech: {tech_desc}. {stance} {pers_mod}")
        out.append({"id": f"p{i+1:04d}", "platform": platform, "ai": ai,
                    "tech": tech, "pers": pers, "culture": culture,
                    "style": style, "desc": desc})
    return out


STANCES_EN = [
    "you already own better gear, so cheap claims usually feel like hype to you",
    "you are new to this field and easily impressed by a good demo",
    "you got burned by a hype post before and now demand proof before caring",
    "you only care whether it is useful for the project you are on right now",
    "you think this whole category is a toy and usually scroll past it",
    "you are actively shopping for exactly this kind of thing",
    "you are a professional who wants numbers and measurements, not vibes",
    "you are broke this month and any 'buy this' angle annoys you",
]
STANCES_CN = [
    "你手上已经有更好的设备，所以便宜货的宣传在你看来多半是吹",
    "你是这个领域的新人，一个好演示就能打动你",
    "你被标题党坑过，现在不看到证据不会动心",
    "你只关心这东西对你手上正在做的项目有没有用",
    "你觉得这类玩意儿都是玩具，一般直接划过去",
    "你正好在找这类东西，正在纠结买哪个",
    "你是专业选手，要的是数字和实测，不是感觉",
    "你这个月手头紧，任何“买它”的角度都让你烦",
]


def stance_of(persona, region):
    # id 可能是 p00001 / ah00001 / iot00001，取尾部数字做稳定分配
    digits = "".join(ch for ch in persona["id"] if ch.isdigit())
    n = int(digits) if digits else 0
    pool = STANCES_CN if region == "domestic" else STANCES_EN
    return pool[n % len(pool)]


def load_library(n, domains, platforms, regions=None, focuses=None, ecosystems=None, seed=42,
                 lib_file=None):
    # 人才库：全量库在独立仓库（github.com/Atul-8/persona-library，PERSONA_DIR 指向其 references/）；
    # 本仓库自带 references/persona-sample.json（200 人）与 persona-sample-ai-police.json（80 警察），
    # 没有独立仓库时自动回退样例，保证开箱可跑。
    lib_file = lib_file or os.environ.get("PERSONA_LIB", "persona-library.json")
    lib_dir = os.environ.get("PERSONA_DIR") or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references")
    lib_path = os.path.join(lib_dir, lib_file)
    if not os.path.exists(lib_path):
        sample = "persona-sample-ai-police.json" if "ai-police" in lib_file else "persona-sample.json"
        sample_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references", sample)
        if os.path.exists(sample_path):
            print(f"[load_library] 找不到 {lib_path}，回退内置样例 {sample}（规模小，仅够走通流程）", flush=True)
            lib_path = sample_path
        else:
            raise FileNotFoundError(
                f"找不到人才库 {lib_path}。三种解法：\n"
                f"  1) 用内置样例：PERSONA_LIB=persona-sample.json（或 persona-sample-ai-police.json），"
                f"并清掉 PERSONA_DIR\n"
                f"  2) 克隆全量库（独立私有仓库，需权限）：git clone <persona-library> ../persona-library，"
                f"再设 PERSONA_DIR=../persona-library/references\n"
                f"  3) 自建库：见 .agents/skills/persona-lib-gen/SKILL.md")
    lib = json.load(open(lib_path, encoding="utf-8"))
    plist = lib["personas"] if isinstance(lib, dict) else lib
    pool = [p for p in plist
            if (not regions or p["region"] in regions)
            and (not domains or p["domain"] in domains)
            and (not platforms or p["platform"] in platforms)
            and (not focuses or p.get("focus") in focuses)
            and (not ecosystems or p.get("ecosystem") in ecosystems)]
    rng = random.Random(seed)
    rng.shuffle(pool)
    out = []
    for p in pool[:n]:
        item = {"id": p["id"], "platform": p["platform"], "ai": p["ai_attitude"],
                "tech": p["tech"], "pers": p["personality"], "culture": p["culture"],
                "style": p["engagement"], "desc": p.get("bio") or p["prompt_line"],
                "stance": stance_of(p, p["region"]),
                "domain": p.get("domain"), "focus": p.get("focus"),
                "role": p.get("role"), "ecosystem": p.get("ecosystem")}
        # 特殊库字段透传（AI 厌恶强度/风格、检查项、判定方式、语法立场）
        for k in ("ai_hate_intensity", "attack_style", "trigger_line", "ai_hate_targets",
                  "check_criteria", "verdict_style", "grammar_stance", "hobbies", "taste", "voice"):
            if k in p:
                item[k] = p[k]
        out.append(item)
    return out


CHAT_MODELS = [m.strip() for m in CHAT_MODEL.split(",") if m.strip()]


def call_chat(system, user, temperature=0.9, max_tokens=None, retries=6):
    # glm-5.x burns hundreds of tokens on hidden reasoning before any content, so a
    # small budget truncates the answer to a bare "STOP" and destroys the sample.
    if max_tokens is None:
        max_tokens = int(os.environ.get("CHAT_MAX_TOKENS", "1200"))
    url = CHAT_BASE.rstrip("/") + "/chat/completions"
    # CHAT_MODEL 支持逗号分隔多模型：每次调用随机挑一个，网关侧负载均衡。
    payload = {
        "model": random.choice(CHAT_MODELS),
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if "bigmodel" in CHAT_BASE:
        payload["thinking"] = {"type": "enabled"}
    for attempt in range(retries):
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", "Bearer " + CHAT_KEY)
        try:
            with urllib.request.urlopen(req, timeout=int(os.environ.get("CHAT_TIMEOUT", "60"))) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            msg = body["choices"][0]["message"]
            content = (msg.get("content") or "").strip()
            if not content:
                # 空 content（多为 reasoning 吃光 max_tokens, finish_reason=length）：
                # 不能静默兜底成合法反应，抛错让调用方记 error，续跑时自动重试。
                fr = body["choices"][0].get("finish_reason")
                raise RuntimeError(f"empty content (finish_reason={fr}); raise CHAT_MAX_TOKENS")
            return content
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                backoff = 5 * (2 ** attempt) + random.uniform(0, 2)
                time.sleep(backoff)
                continue
            raise
    raise RuntimeError(f"chat failed after {retries} retries")


def main():
    n = int(os.environ.get("NUM_PERSONAS", "1000"))
    if os.environ.get("USE_LIBRARY"):
        regions = [r for r in os.environ.get("TOPIC_REGIONS", "").split(",") if r.strip()]
        domains = [d for d in os.environ.get("TOPIC_DOMAINS", "").split(",") if d.strip()]
        platforms = [p for p in os.environ.get("TOPIC_PLATFORMS", "").split(",") if p.strip()]
        focuses = [f for f in os.environ.get("TOPIC_FOCUS", "").split("|") if f.strip()]
        ecosystems = [e for e in os.environ.get("TOPIC_ECOSYSTEMS", "").split(",") if e.strip()]
        personas = load_library(n, domains, platforms, regions, focuses, ecosystems)
    else:
        personas = make_personas(n)
    print(f"personas={len(personas)} angles={len(ANGLES)} chat={CHAT_MODEL}", flush=True)

    from collections import Counter
    print("  ai attitude dist:", dict(Counter(p["ai"] for p in personas)), flush=True)

    tasks = [(aid, title, p) for aid, title in ANGLES.items() for p in personas]

    prompt_mode = os.environ.get("PROMPT_MODE", "react")

    def gen(aid, title, p):
        if prompt_mode == "stance":
            st = p.get("stance", "")
            system = (f"{p['desc']} Your stance on this topic: {st}. "
                      f"You are scrolling your feed and a post title appears. Decide fast. "
                      f"Reply in exactly this form on one line: STOP — <one sentence why> "
                      f"or SCROLL — <one sentence why>.")
            user = f'Post title: "{title}"'
        elif prompt_mode == "scroll":
            system = (f"{p['desc']} You are scrolling your feed. A post title appears. "
                      f"In ONE short first-person sentence, say whether you STOP to click/upvote it "
                      f"or KEEP SCROLLING past it, and why.")
            user = f'Post title: "{title}"'
        else:
            system = (f"{p['desc']} You are browsing Reddit. React to a post title in ONE short "
                      f"first-person sentence, in your own voice. No explanation, no rating.")
            user = f'Post title: "{title}"'
        try:
            return (aid, p["id"]), call_chat(system, user)
        except Exception as e:
            return (aid, p["id"]), f"(error: {e})"

    t0 = time.time()
    reactions = {}
    done = 0
    with ThreadPoolExecutor(max_workers=int(os.environ.get("CHAT_WORKERS", "32"))) as ex:
        futs = [ex.submit(gen, aid, title, p) for aid, title, p in tasks]
        for fut in as_completed(futs):
            key, text = fut.result()
            reactions[key] = text
            done += 1
            if done % 200 == 0:
                print(f"  progress {done}/{len(tasks)}, {time.time()-t0:.0f}s", flush=True)
    print(f"generated {len(reactions)} reactions in {time.time()-t0:.0f}s", flush=True)

    cache = {}

    def embed_fn(text):
        if text not in cache:
            cache[text] = ssr.openai_embed([text], api_key="ollama", model=EMBED_MODEL, base_url=EMBED_BASE)[0]
        return cache[text]

    failures = []
    rows = []
    for angle_id in ANGLES:
        pms = []
        for p in personas:
            text = reactions[(angle_id, p["id"])]
            if text.startswith("(error:"):
                continue
            try:
                pms.append(ssr.ssr_pmf_multi_set(text, ANCHOR_SETS, embed_fn, epsilon=0.0, temperature=1.0))
            except Exception as e:
                failures.append(f"{angle_id}|{p['id']}: {type(e).__name__}: {e}")
                continue
        if not pms:
            continue
        n5 = len(pms[0])
        dist = [sum(p[i] for p in pms) / len(pms) for i in range(n5)]
        mean = sum((i + 1) * dist[i] for i in range(n5))
        low = sum(1 for p in pms if sum((i + 1) * p[i] for i in range(n5)) < 2.5) / len(pms)
        high = sum(1 for p in pms if sum((i + 1) * p[i] for i in range(n5)) > 3.5) / len(pms)
        rows.append({"angle": angle_id, "title": ANGLES[angle_id], "mean": mean,
                     "dist": dist, "low": low, "high": high, "n": len(pms)})
    rows.sort(key=lambda r: -r["mean"])

    os.makedirs("out", exist_ok=True)
    with open(f"out/ssr_{n}.json", "w", encoding="utf-8") as f:
        json.dump({"chat": CHAT_MODEL, "embed": EMBED_MODEL, "personas": n, "rows": rows,
                   "personas_detail": personas,
                   "reactions": {f"{k[0]}|{k[1]}": v for k, v in reactions.items()}},
                  f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 96)
    print(f"SSR {n}-persona multi-polar ranking (chat={CHAT_MODEL}, embed={EMBED_MODEL})")
    print("=" * 96)
    if failures:
        print(f"!! {len(failures)} reactions could not be scored; first failure:")
        print("   " + failures[0])
    if not rows:
        print("!! no rows produced — check EMBED_BASE / EMBED_MODEL reachability")
        return
    print(f"{'rank':<5}{'angle':<14}{'mean':>6}{'low%':>7}{'high%':>7}   pmf(1..5)")
    for i, r in enumerate(rows, 1):
        print(f"#{i:<4}{r['angle']:<14}{r['mean']:>6.3f}{r['low']*100:>6.0f}%{r['high']*100:>6.0f}%   [" +
              ", ".join(f"{p:.2f}" for p in r['dist']) + "]")
    print(f"\nsaved -> out/ssr_{n}.json")


if __name__ == "__main__":
    main()

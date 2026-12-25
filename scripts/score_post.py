"""One-command dual-dimension post scoring.

Usage:
    python scripts/score_post.py --post posts/my-post.json

Reads .env (if present) / environment for CHAT_*, EMBED_*, PERSONA_DIR, PERSONA_LIB,
NUM_PERSONAS, REGIONS, CHAT_WORKERS, CHAT_TIMEOUT.

Post JSON fields:
    title    (required)
    body     (required for the upvote dimension)
    opening  (optional; feed snippet for the click dimension; defaults to body)
    gif      (optional; only used when GIF_MODE=1)

Outputs:
    out/post_score_<click_tag>.json
    out/post_upvote_<upvote_tag>_text.json
    out/upvote_segments_<upvote_tag>.json   (unless --skip-segments)
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tag(obj):
    return hashlib.md5(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--post", required=True, help="path to post JSON")
    ap.add_argument("--skip-segments", action="store_true")
    ap.add_argument("--click-only", action="store_true")
    ap.add_argument("--upvote-only", action="store_true")
    args = ap.parse_args()

    post_path = os.path.abspath(args.post)
    post = json.load(open(post_path, encoding="utf-8"))
    if "title" not in post:
        sys.exit("post JSON missing 'title'")

    os.environ["POST_FILE"] = post_path
    click_tag = tag({"title": post["title"],
                     "opening": post.get("opening") or post.get("body", "")})
    up_tag = tag({"title": post["title"], "gif": post.get("gif", ""),
                  "body": post.get("body", "")})

    steps = []
    if not args.upvote_only:
        steps.append(("click", "scripts/score_single_post.py"))
    if not args.click_only:
        steps.append(("upvote", "scripts/score_upvote.py"))

    for name, script in steps:
        print(f"\n=== {name} ({script}) ===", flush=True)
        code = subprocess.call([sys.executable, script], cwd=ROOT)
        if code != 0:
            print(f"[warn] {name} exited with code {code}", flush=True)

    if not args.upvote_only and not args.skip_segments:
        up_jsonl = os.path.join("out", f"reactions_upvote_{up_tag}.jsonl")
        seg_json = os.path.join("out", f"upvote_segments_{up_tag}.json")
        if os.path.exists(os.path.join(ROOT, up_jsonl)):
            print("\n=== segments ===", flush=True)
            subprocess.call([sys.executable, "scripts/analyze_segments.py", up_jsonl, seg_json],
                            cwd=ROOT)

    print("\n=== outputs ===")
    if not args.upvote_only:
        print("click :", f"out/post_score_{click_tag}.json")
    if not args.click_only:
        print("upvote:", f"out/post_upvote_{up_tag}_text.json")
        print("seg   :", f"out/upvote_segments_{up_tag}.json")


if __name__ == "__main__":
    main()

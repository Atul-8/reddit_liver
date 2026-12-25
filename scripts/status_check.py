"""Print current JSONL scoring progress."""
import json
import os
import time

for name in ("out/reactions_click.jsonl", "out/reactions_upvote.jsonl"):
    if not os.path.exists(name):
        print(f"{name}: not created")
        continue
    n = err = 0
    for line in open(name, encoding="utf-8"):
        try:
            d = json.loads(line)
            n += 1
            if d.get("text", "").startswith("(error:"):
                err += 1
        except Exception:
            pass
    mtime = time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(name)))
    print(f"{name}: lines={n} ok={n-err} err={err} last_write={mtime}")
print("now:", time.strftime("%H:%M:%S"))
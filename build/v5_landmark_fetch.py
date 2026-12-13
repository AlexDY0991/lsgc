"""Wait for landmark generations and download both candidates of each."""
import json, subprocess, os, sys
P = "bc786cac-2f37-4041-839b-b950ab19bbfa"
NOTE = "/home/user/lishang-dashiji/notes/landmarks.json"
OUT = "/home/user/lishang-dashiji/assets/landmarks/raw"


def cli(*a, timeout=330):
    r = subprocess.run(["dreamina-canvas", *a, "--format", "json"], capture_output=True, text=True, timeout=timeout)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"ok": False, "raw": r.stdout[-500:], "err": r.stderr[-500:]}


note = json.load(open(NOTE))
for key, n in note.items():
    if sys.argv[1:] and key not in sys.argv[1:]:
        continue
    if not n.get("resources"):
        d = cli("operation", "wait", n["submitId"], "--project-id", P)
        res = (d.get("data") or {}).get("resources") or []
        n["state"] = (d.get("data") or {}).get("state")
        n["resources"] = [r["resourceId"] for r in res if r.get("state") == "succeeded"]
        json.dump(note, open(NOTE, "w"), ensure_ascii=False, indent=1)
    for i, rid in enumerate(n.get("resources", [])):
        path = f"{OUT}/{key}_{'ab'[i]}.png"
        for _ in range(3):
            if os.path.exists(path) and os.path.getsize(path) > 10000:
                break
            cli("resource", "download", rid, "--project-id", P, "--output", path, timeout=180)
    print(key, n.get("state"), [os.path.basename(f) for f in sorted(os.listdir(OUT)) if f.startswith(key + "_")])

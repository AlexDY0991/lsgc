"""v10 background edits with 即梦 (seedream 5.5 i2i, one crop as the only reference = an edit of that crop).

Crops (1080x1920, old scroll rows, ungraded work/bg_landmarks.npy) are in work/v10ref/ and on the canvas:
  C1  rows 1300-3220  spring: more pink cherry trees; right-bank willow row -> benches, flower beds, mixed planting
  C2  rows 3060-4980  spring: same, around 乔迁焕新; also the blurred tile join near the bottom (row 4800)
  C3  rows 4980-6900  summer: right-bank willow row next to 校企合作 -> benches, flower beds, mixed planting;
                      the misaligned tile join at row 6240 (right path jumps, ghost trees)
  C4  rows 6900-8820  only the blurred tile join at row 7680
Only the changed parts are blended back (build/v10_patch.py). Results are recorded in notes/v10_gen.json.
  S1  (run only by name: python3 build/v10_gen.py S1) the strip left at the repaired 6240 join, painted grey on a
      1080x1080 crop of the repaired scroll; 即梦 repaints the strip, build/v10_seam.fill blends it back."""
import json, subprocess, sys, os
P = "bc786cac-2f37-4041-839b-b950ab19bbfa"
CROP = {"C1": "422716c3-bac7-4a07-9849-91c45c8b6501", "C2": "bfbc4184-bbd6-4f7a-8500-a6e6c5bf07ad",
        "C3": "c434fa45-6324-45c4-be44-6bf1f24dce40", "C4": "e9a94b36-4ab3-4880-abd2-a2da57d33b50"}
NOTE = "/home/user/lishang-dashiji/notes/v10_gen.json"
KEEP = ("其余所有内容保持完全不变：构图、视角、比例、河道和驳岸的位置、步道、草地、建筑、宝塔、石塔、荷花池、船、人物、光线、"
        "画风都不变，不要移动、增加或删除其他任何东西，不要改变整体颜色。画面中不要出现任何文字、字母、数字和标志。")
CHERRY = "把画面中大约一半的绿色圆冠树（不包括柳树）改成盛开的粉色樱花树，花团锦簇，粉色明亮清新，树冠大小和位置与原来的树一样；"
BANK = ("河道右岸沿河步道旁那一排一棵接一棵、看起来很单调的柳树，只保留其中两三棵，其余位置改成更丰富的景观："
        "面朝河面的木质长椅（两三张，间隔摆放在步道边）、圆形和长条形花坛（开满红、粉、黄、紫色的小花）、"
        "%s、修剪整齐的低矮灌木球，让沿河步道更有看点，尺度与旁边的人物和步道一致；")
SEAM = "画面中%s有一条横向的模糊接缝，接缝上下的草地、树木、河岸石阶和步道没有对齐、有重影：把这一条重新画清楚，让上下自然连续、步道和驳岸对齐，不要模糊和重影；"
FILL = "04b44fdc-41a3-4a89-b493-358a52b3284b"     # work/v10ref/S6240.png: rows 5775-6855 of the repaired scroll, 6240-6390 grey
FILL_PROMPT = ("在{{res:%s}}这张图上做局部补画：图中间有一条灰色的横条（约在图片高度 43%% 到 57%% 之间），是缺失的画面。"
               "请把灰色横条补画完整，和上下的画面自然连续、无缝衔接：左边的草坪、左岸的石砌河堤、中间的河水、右岸的石堤、"
               "右岸的花木和步道、右边的草坪都要上下对齐，大小比例、光线、画风、清晰度和原图一致，清晰锐利，不要模糊，"
               "不要出现横向的接缝线。灰色横条以外的部分保持完全不变，不要移动、增加或删除任何东西。"
               "画面中不要出现任何文字、字母、数字和标志。" % FILL)
JOBS = [
 ("C1", 2, "在{{res:%s}}这张图上做局部修改：%s%s" % (CROP["C1"], CHERRY, BANK % "几棵樱花树和桂花树") + KEEP),
 ("C2", 2, "在{{res:%s}}这张图上做局部修改：%s%s%s" % (CROP["C2"], CHERRY, BANK % "几棵樱花树和桂花树", SEAM % "靠下约九成高度处") + KEEP),
 ("C3", 2, "在{{res:%s}}这张图上做局部修改：%s%s" % (CROP["C3"], BANK % "紫薇、绣球和桂花树", SEAM % "约三分之二高度处") + KEEP),
 ("C4", 1, "在{{res:%s}}这张图上做局部修改：%s" % (CROP["C4"], SEAM % "约四成高度处") + KEEP),
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(r.stdout), r.returncode
    except Exception:
        return {"raw": r.stdout[-800:], "err": r.stderr[-800:]}, r.returncode


def main(keys):
    note = json.load(open(NOTE)) if os.path.exists(NOTE) else {}
    for key, count, prompt in JOBS + [("S1", 2, FILL_PROMPT)]:
        if (keys and key not in keys) or (key == "S1" and "S1" not in keys):   # S1 only when asked for by name
            continue
        if note.get(key, {}).get("submitId"):
            print(key, "already submitted", note[key]["submitId"]); continue
        ref, ratio = (FILL, "1:1") if key == "S1" else (CROP[key], "9:16")
        cmd = ["dreamina-canvas", "node", "create", "image", "--project-id", P, "--mode", "i2i", "--model", "seedream_5.5",
               "--ratio", ratio, "--resolution", "2K", "--count", str(count), "--ref", "res:" + ref, "--prompt", prompt,
               "--title", "大事记_v10 背景修改 %s" % key, "--run", "--credit-ceiling", str(6 * count), "--non-interactive",
               "--format", "json"]
        d, rc = run(cmd)
        sub = (d.get("data") or {}).get("submission") or {}
        nid = ((d.get("data") or {}).get("node") or {}).get("nodeId") or sub.get("nodeId")
        note[key] = dict(rc=rc, nodeId=nid, submitId=sub.get("submitId"), ok=d.get("ok"), error=d.get("error"), raw=d.get("raw"))
        json.dump(note, open(NOTE, "w"), ensure_ascii=False, indent=1)
        print(key, rc, d.get("ok"), nid, sub.get("submitId"), d.get("error"), d.get("raw"))


if __name__ == "__main__":
    main(sys.argv[1:])

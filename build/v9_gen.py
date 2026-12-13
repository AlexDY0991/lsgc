"""v9 opening: restyle the client's two opening pages into the scroll's look (即梦 seedream 5.5, 2K, 2 candidates each).

  p1  cover base: same composition as the client's 第一页底图 (雷峰塔, 中山桥, 亚欧国际, golden sheep + white horse,
      ribbons), redrawn in the scroll's warm, misty, miniature 3D style; sky left empty for the title
  p2  preface background: warm paper with blossom / willow sprays and faint far hills, centre left empty for the text
Results are recorded in notes/v9_gen.json."""
import json, subprocess, sys, os
P = "bc786cac-2f37-4041-839b-b950ab19bbfa"
STYLE = "e1e00296-27f4-47ed-a9a4-8b7f5d1591b2"      # style reference used for all earlier sprites
BASE = "cf33e39d-70c7-471f-abad-dfd7ed60f78e"       # client's 第一页底图 (composition)
COVER = "17a5f306-7ef4-4cb3-a827-7d2c5aae1884"      # current cover scene (tone and light)
NOTE = "/home/user/lishang-dashiji/notes/v9_gen.json"
LOOK = ("画风与{{res:%s}}和{{res:%s}}完全一致：国风三维动画微缩模型质感，C4D 与 Octane 渲染，柔和的暖色晨光，淡淡的晨雾，"
        "整体色调温暖、清新、柔和，以米白、浅粉、嫩绿、浅青和暖金色为主，低饱和度，不要高饱和的蓝色和强烈反光。" % (COVER, STYLE))
NO_TEXT = "画面中没有任何文字、字母、数字、招牌字、印章和标志。"
JOBS = [
 ("p1", "9:16", [BASE, COVER, STYLE],
  "以{{res:%s}}的构图为准重新绘制这幅画：画面上方约三分之一是开阔干净的天空，天空里没有任何物体，留给标题；中部是开阔平静的江面和层层远山；"
  "左侧是杭州雷峰塔（八角五层楼阁式古塔，朱红立柱、金褐色铜瓦飞檐、金色塔刹）；右侧是一座金色的连续拱形钢桁架桥（兰州中山桥）横跨江面，"
  "桥后是一座玻璃幕墙的高楼；前景是一只金色卷毛山羊和一匹白马，在青山绿水间向右奔跑，造型圆润可爱；几条金色丝带在空中轻轻飘舞；"
  "近处山坡上点缀着粉色樱花和嫩绿垂柳。画面下缘渐渐融入淡淡的白色晨雾。" % BASE + LOOK + NO_TEXT),
 ("p2", "9:16", [COVER, STYLE],
  "一张竖版的国风背景图：画面大部分是干净的暖白色宣纸质感底色，画面中间上下约三分之二的区域完全留空，没有任何物体，用来排版文字；"
  "左上角从画面外斜伸进来几枝盛开的粉色樱花和几条嫩绿的垂柳枝条；右上角有一两片小小的柳叶；画面左右两侧靠下的边缘，是若隐若现的浅青灰色远山和晨雾，颜色很浅，"
  "像水墨晕染一样淡出到白色。没有建筑、人物、船和水面。" + LOOK + NO_TEXT),
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(r.stdout), r.returncode
    except Exception:
        return {"raw": r.stdout[-800:], "err": r.stderr[-800:]}, r.returncode


def main(keys):
    note = json.load(open(NOTE)) if os.path.exists(NOTE) else {}
    for key, ratio, refs, prompt in JOBS:
        if keys and key not in keys:
            continue
        if note.get(key, {}).get("submitId"):
            print(key, "already submitted", note[key]["submitId"]); continue
        cmd = ["dreamina-canvas", "node", "create", "image", "--project-id", P, "--mode", "i2i", "--model", "seedream_5.5",
               "--ratio", ratio, "--resolution", "2K", "--count", "2", "--prompt", prompt,
               "--title", "大事记_v9 开头 %s" % key, "--run", "--credit-ceiling", "12", "--non-interactive", "--format", "json"]
        for r in refs:
            cmd[cmd.index("--prompt"):cmd.index("--prompt")] = ["--ref", "res:" + r]
        d, rc = run(cmd)
        sub = (d.get("data") or {}).get("submission") or {}
        nid = ((d.get("data") or {}).get("node") or {}).get("nodeId") or sub.get("nodeId")
        note[key] = dict(rc=rc, nodeId=nid, submitId=sub.get("submitId"), ok=d.get("ok"), error=d.get("error"),
                         partial=d.get("partialData"), raw=d.get("raw"))
        json.dump(note, open(NOTE, "w"), ensure_ascii=False, indent=1)
        print(key, rc, d.get("ok"), nid, sub.get("submitId"), d.get("error"), d.get("raw"))


if __name__ == "__main__":
    main(sys.argv[1:])

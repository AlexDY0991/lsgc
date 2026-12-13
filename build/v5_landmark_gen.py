"""Submit the 9 city-landmark sprites to 即梦 (seedream 5.5, 2K, 2 candidates each; approved 2026-12-13)."""
import json, subprocess, sys, os
P = "bc786cac-2f37-4041-839b-b950ab19bbfa"
STYLE = "e1e00296-27f4-47ed-a9a4-8b7f5d1591b2"          # style reference used for all earlier sprites
NOTE = "/home/user/lishang-dashiji/notes/landmarks.json"
TAIL = ("45度俯视角，单个物体居中、完整入画，四周留白，纯浅灰色背景，背景上没有阴影、地面和其他物体，"
        "画风与{{res:%s}}一致，微缩模型质感，国风三维动画 C4D 与 Octane 渲染，柔和的暖色晨光从右上方照来。"
        "画面中没有任何文字、招牌字和标志。" % STYLE)
L = [
 ("leifeng", "x1", "1:1", "杭州西湖雷峰塔（春天）：八角形五层楼阁式古塔，每层有朱红色立柱、金褐色铜瓦飞檐和回廊栏杆，塔顶是金色塔刹；塔下是浅灰色石砌八角台基和台阶，台基四周有两三棵盛开的粉色樱花树和几丛嫩绿灌木。"),
 ("santan", "x2", "1:1", "杭州西湖三潭印月（春天）：三座小巧的浅灰色石塔从一小片平静的碧绿湖水中立起，呈品字形排列；每座石塔是圆球形塔身、塔身上开着一圈圆形小孔、顶部是葫芦形塔尖、下面是细圆柱形基座；石塔脚下的水面有一圈圈浅浅的涟漪和三四片圆荷叶。整体是一小块圆形的湖面。"),
 ("duanqiao", "x4", "1:1", "杭州西湖断桥（盛夏）：一座低平的单孔石拱桥，桥身浅灰白色石材，桥面平缓，两侧是低矮的石栏杆；桥两头各连着一小段岸堤，岸上各有一棵枝叶浓密的翠绿垂柳；桥下是一小段平静的碧绿湖水，水面有几片荷叶和一两朵粉色荷花。"),
 ("zhonghua", "x6", "1:1", "南京中华门城堡（盛夏）：明代巨大的瓮城城门，厚重的灰色城砖砌成的高大城墙，正面有一个高大的拱形主城门洞，城墙两侧和内部还能看到多道拱门，城墙顶部是宽阔的平台，边缘是一排垛口，城门顶上没有城楼；城墙脚下有几棵浓绿的大树。"),
 ("bailian", "x7", "1:1", "乌镇西栅白莲塔（深秋）：七层八角形楼阁式古塔，白色塔身，深灰色瓦檐层层飞翘，檐角挂着小铜铃，塔顶是深色塔刹；塔下是浅灰色石砌台基和台阶，台基旁有两棵金黄色的银杏树和一棵红枫。"),
 ("lanyin", "x7", "1:1", "乌镇蓝印花布染坊晾晒场（深秋）：几排高高的木架和竹竿上，垂挂着很多条又长又宽的蓝印花布，布是靛蓝底色上印着白色碎花图案，布条从高处一直垂到接近地面，微微随风飘动；晾晒架旁边是一座小巧的粉墙黛瓦染坊小屋和一个大木染缸。"),
 ("muqin", "x8", "1:1", "兰州黄河母亲雕塑（冬天）：一尊浅米黄色花岗岩石雕，一位长发向后飘逸、面容安详的母亲半躺侧卧，怀里依偎着一个仰头微笑的胖乎乎男婴，两人线条圆润简洁；雕塑放在一个长方形的浅灰色石台座上，台座上覆盖着一层薄薄的白雪，四周有几棵挂雪的小松树。"),
 ("fazi", "x8", "1:1", "兰州黄河羊皮筏子（冬天）：一只小小的方形羊皮筏子漂在一小片黄河水面上，筏子由十几个鼓胀的浅褐色整张羊皮囊整齐排成方阵，上面绑着细木杆框架；筏子上坐着两位穿红色和蓝色棉衣的游客，一位戴毡帽、穿羊皮袄的筏子客站在筏子边上撑着长木桨；筏子周围有一圈浅浅的水波。"),
 ("zhongshan", "x9", "16:9", "兰州中山桥（天下黄河第一桥，冬天）：一座横跨河面的长长的钢铁桥，从正侧面略带俯视看过去，桥身是五个连续的弧形拱形钢桁架，桁架是浅灰绿色的钢梁和斜撑，桥面两侧有铁栏杆，桥面上覆盖着薄薄的白雪；桥下是四个浅灰色石砌桥墩；桥两端各连着一小段石砌桥头。整座桥从画面左边一直延伸到右边，桥下没有水面。"),
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(r.stdout), r.returncode
    except Exception:
        return {"raw": r.stdout[-800:], "err": r.stderr[-800:]}, r.returncode


def main(keys):
    note = json.load(open(NOTE)) if os.path.exists(NOTE) else {}
    for key, sec, ratio, desc in L:
        if keys and key not in keys:
            continue
        if note.get(key, {}).get("submitId"):
            print(key, "already submitted", note[key]["submitId"]); continue
        cmd = ["dreamina-canvas", "node", "create", "image", "--project-id", P, "--mode", "i2i", "--model", "seedream_5.5",
               "--ratio", ratio, "--resolution", "2K", "--count", "2", "--ref", "res:" + STYLE, "--prompt", desc + TAIL,
               "--title", "大事记_地标 %s %s" % (sec, key), "--run", "--credit-ceiling", "12", "--non-interactive", "--format", "json"]
        d, rc = run(cmd)
        sub = (d.get("data") or {}).get("submission") or {}
        nid = ((d.get("data") or {}).get("node") or {}).get("nodeId") or sub.get("nodeId")
        note[key] = dict(section=sec, rc=rc, nodeId=nid, submitId=sub.get("submitId"), ok=d.get("ok"),
                         error=d.get("error"), partial=d.get("partialData"))
        json.dump(note, open(NOTE, "w"), ensure_ascii=False, indent=1)
        print(key, rc, d.get("ok"), nid, sub.get("submitId"), d.get("error"))


if __name__ == "__main__":
    main(sys.argv[1:])

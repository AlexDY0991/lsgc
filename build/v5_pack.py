"""Write the paste-in scripts and previews for a built template (format identical to v4)."""
import os, re, json, base64

REC = "/home/user/lishang-dashiji/recover_v4_zip"


KEY_V4 = 'var KEY="lishang_imgmap";'


def versioned(script, ver):
    """v6+: a per-version storage key, so a map saved by an older version is never reused."""
    if ver in ("v4", "v5"):
        return script
    assert script.count(KEY_V4) == 1
    return script.replace(KEY_V4, 'var KEY="lishang_imgmap_%s";' % ver)


def warn_same_size(reg):
    """v9+: two different uploads with one image's size (e.g. an old version's card left in the same draft) -> say so."""
    for a, b in (("var map={},seen={};", "var map={},seen={},dup={};"),
                 ("if(NEED[key])map[NEED[key]]=u;}", "if(NEED[key]){if(map[NEED[key]]&&map[NEED[key]]!==u)dup[NEED[key]]=1;map[NEED[key]]=u;}}"),
                 ("var all=Object.keys(NEED)", "var dl=Object.keys(dup);if(dl.length)alert('注意：这些图在页面里有两张同样大小的不同图片：'+dl.join('、')+'\\n如果是同一张图传了两次，可以忽略；如果这篇草稿里混有旧版本的图片，请新建一篇草稿，只放这次“图床图片”里的图，再运行一次。');var all=Object.keys(NEED)")):
        assert reg.count(a) == 1, a
        reg = reg.replace(a, b)
    return reg


def pack(tpl, sizes, files, out, ver, key_ver=None):
    key_ver = key_ver or ver
    reg = open(os.path.join(REC, "1_登记图片.txt"), encoding="utf-8").read()
    reg = versioned(reg, key_ver)
    need = {"%dx%d" % sizes[n]: n for n in sorted(sizes)}
    reg = re.sub(r"var NEED=\{.*?\};", lambda m: "var NEED=" + json.dumps(need, ensure_ascii=False) + ";", reg, count=1, flags=re.S)
    reg = warn_same_size(reg)
    open(os.path.join(out, "1_登记图片.txt"), "w", encoding="utf-8").write(reg)

    ins = versioned(open(os.path.join(REC, "2_插入正文.txt"), encoding="utf-8").read(), key_ver)
    m = re.match(r'\(function\(\)\{var T=(".*?[^\\]");', ins, re.S)
    ins = ins[:m.start(1)] + json.dumps(tpl, ensure_ascii=False) + ins[m.end(1):]
    open(os.path.join(out, "2_插入正文.txt"), "w", encoding="utf-8").write(ins)

    head = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>大事记长卷 %s 预览</title></head><body style="margin:0;background:#666;"><div style="width:375px;margin:20px auto;background:#fff;">' % ver)
    tail = "</div></body></html>"
    prev = re.sub(r"__IMG:([A-Za-z0-9_]+)__", lambda m: "图床图片/" + files[m.group(1)], tpl)
    open(os.path.join(out, "preview.html"), "w", encoding="utf-8").write(head + prev + tail)

    def inline(m):
        p = os.path.join(out, "图床图片", files[m.group(1)])
        ext = "png" if p.endswith(".png") else "jpeg"
        return "data:image/%s;base64,%s" % (ext, base64.b64encode(open(p, "rb").read()).decode())
    open(os.path.join(out, "预览_可直接打开.html"), "w", encoding="utf-8").write(head + re.sub(r"__IMG:([A-Za-z0-9_]+)__", inline, tpl) + tail)

    fake = "https://mmbiz.qpic.cn/sz_mmbiz_png/" + "x" * 86 + "/640?wx_fmt=png&amp;from=appmsg"
    open(os.path.join(out, "_sample.wechat.html"), "w", encoding="utf-8").write(re.sub(r"__IMG:[A-Za-z0-9_]+__", fake, tpl))

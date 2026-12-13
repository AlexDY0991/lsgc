"""WeChat-safety checks for a built template (SMIL only; no script/style/id/class/text/image)."""
import re, sys
p = sys.argv[1]
t = open(p, encoding="utf-8").read()
bad = []
for pat, why in [(r"<script", "script"), (r"<style", "style tag"), (r"\sid=", "id attr"), (r"\sclass=", "class attr"),
                 (r"<text", "svg text"), (r"<image", "svg image"), (r"<img", "img"), (r"javascript:", "js url"),
                 (r"on[a-z]+=", "event handler"), (r"<use", "use"), (r"<animateMotion", "animateMotion")]:
    if re.search(pat, t):
        bad.append(why)
anim = len(re.findall(r"<animate(Transform)?\s", t))
loops = t.count('repeatCount="indefinite"')
kb = len(t.encode()) / 1024
print("size %.1f KB, animations %d, loops %d" % (kb, anim, loops))
print("FAIL: " + ", ".join(bad) if bad else "PASS")

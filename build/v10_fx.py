"""v10 station effect: one flat yellow firework ring (礼花圈) everywhere a station used to show a gradient glow, a pulse
ring or a sunburst. Flat colours only (a golden rim under a bright yellow), so nothing turns grey on light ground.
Each ring bursts outwards and fades, two bursts staggered by half a period, looping."""
import math

YEL, RIM = "#FFC52E", "#E89B12"
DUR = 1.8


def _ring(r):
    """16 rays (one path), 16 dots between them (one dotted circle) and a dotted inner circle; rim colour under yellow."""
    n = 16
    out = []
    rd = r * 1.02
    c = 2 * math.pi * rd
    ci = 2 * math.pi * r * 0.4
    for col, extra in ((RIM, 3.0), (YEL, 0.0)):
        d = []
        for k in range(n):
            a = 2 * math.pi * k / n
            co, si = math.cos(a), math.sin(a)
            d.append("M%.1f %.1fL%.1f %.1f" % (co * r * 0.6, si * r * 0.6, co * r * 0.9, si * r * 0.9))
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>' % ("".join(d), col, r * 0.075 + extra))
        out.append('<circle cx="0" cy="0" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f" stroke-dasharray="0 %.2f" '
                   'stroke-dashoffset="%.2f" stroke-linecap="round"/>' % (rd, col, r * 0.1 + extra, c / n, -c / n / 2))
        out.append('<circle cx="0" cy="0" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f" stroke-dasharray="0 %.2f" '
                   'stroke-linecap="round"/>' % (r * 0.4, col, r * 0.05 + extra, ci / 20))
    return "".join(out)


def firework(cx, cy, r, phase=0.0):
    body = _ring(r)
    bursts = []
    for k in range(2):
        b = -(phase + k * DUR / 2) % DUR
        bursts.append('<g><animateTransform attributeName="transform" type="scale" values="0.5;1.12" keyTimes="0;1" calcMode="spline" '
                      'keySplines="0.2 0.7 0.4 1" dur="%gs" begin="-%.2fs" repeatCount="indefinite" additive="sum"/>'
                      '<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.12;0.6;1" dur="%gs" begin="-%.2fs" '
                      'repeatCount="indefinite"/>%s</g>' % (DUR, b, DUR, b, body))
    return '<g transform="translate(%g %g)">%s</g>' % (cx, cy, "".join(bursts))

"""v10 look changes that need no generation.

spring(): the v5 spring grade washed the greens out (less saturation, lifted gamma, 14 % pink haze). The client wants
spring more saturated: greens pushed to a fresh yellow-green (嫩绿) with more saturation, cherry pinks stronger, only a
light haze. Summer / autumn / winter are unchanged."""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
import numpy as np
import v5_season as S


def spring(img):
    h = S.hsv(img)
    H, Sat, V = h[..., 0], h[..., 1], h[..., 2]
    g = S.greens(H, Sat)
    S.pull(H, 88, 0.6 * g)                                 # 嫩绿: fresh yellow-green
    Sat *= 1 + 0.42 * g
    V *= 1 + 0.07 * g
    pink = (S.band(H, 300, 360) + S.band(H, -10, 15)) * np.clip(Sat * 3, 0, 1)
    Sat *= 1 + 0.9 * np.clip(pink, 0, 1)                   # cherry blossom pink
    w = S.band(H, 165, 205) * np.clip(Sat * 4, 0, 1)
    Sat *= 1 + 0.25 * w                                    # clear spring water
    out = S.rgb(h) ** 0.96
    haze = np.array([1.0, 0.9, 0.93], np.float32)
    return out * 0.95 + haze * 0.05


def use():
    S.FN["spring"] = spring

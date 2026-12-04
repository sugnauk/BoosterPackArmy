"""Vector symbols struck into a pack's coin badge (drawn with PIL at canvas scale): the boss skull and shop icons."""
import math

from PIL import Image, ImageDraw

from packlib import CH, CW, from_img


def _c(rgb, a=255):
    return tuple(int(v * 255) for v in rgb[:3]) + (a,)


def skull(cx, cy, r, col, eye):
    im = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, e = _c(col), _c(eye)
    d.ellipse([cx - r, cy - r, cx + r, cy + r * 0.8], fill=c)
    d.rounded_rectangle([cx - r * 0.6, cy + r * 0.3, cx + r * 0.6, cy + r * 1.15], radius=r * 0.2, fill=c)
    for s in (-1, 1):
        d.ellipse([cx + s * r * 0.42 - r * 0.3, cy - r * 0.05, cx + s * r * 0.42 + r * 0.3, cy + r * 0.5], fill=e)
    d.polygon([(cx, cy + r * 0.48), (cx - r * 0.13, cy + r * 0.72), (cx + r * 0.13, cy + r * 0.72)], fill=e)
    for k in (-1, 0, 1):
        d.line([(cx + k * r * 0.25, cy + r * 0.85), (cx + k * r * 0.25, cy + r * 1.15)], fill=e, width=max(1, int(r * 0.08)))
    return from_img(im)



def icon(kind, cx, cy, r, col):
    im = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = _c(col)
    if kind == "sword":
        for s in (-1, 1):
            ang = s * 0.75
            ca, sa = math.cos(ang), math.sin(ang)

            def P(u, v):
                return (cx + u * ca - v * sa, cy + u * sa + v * ca)
            d.polygon([P(-r * 0.09, -r), P(r * 0.09, -r), P(r * 0.09, r * 0.45), P(0, r * 0.62), P(-r * 0.09, r * 0.45)], fill=c)
            d.polygon([P(-r * 0.38, -r * 0.62), P(r * 0.38, -r * 0.62), P(r * 0.38, -r * 0.5), P(-r * 0.38, -r * 0.5)], fill=c)
            d.polygon([P(-r * 0.06, -r * 0.62), P(r * 0.06, -r * 0.62), P(r * 0.06, -r * 1.0), P(-r * 0.06, -r * 1.0)], fill=c)
    elif kind == "banner":
        d.rectangle([cx - r * 0.06, cy - r, cx + r * 0.06, cy + r], fill=c)
        d.polygon([(cx, cy - r * 0.9), (cx + r * 0.9, cy - r * 0.7), (cx + r * 0.5, cy - r * 0.35),
                   (cx + r * 0.9, cy), (cx, cy - r * 0.1)], fill=c)
    elif kind == "star":
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.42
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        d.polygon(pts, fill=c)
    elif kind == "gem":
        d.polygon([(cx - r * 0.8, cy - r * 0.3), (cx - r * 0.4, cy - r * 0.8), (cx + r * 0.4, cy - r * 0.8),
                   (cx + r * 0.8, cy - r * 0.3), (cx, cy + r)], fill=c)
    return from_img(im)

"""Weather and palette on a scene render (the recipe's "post" block): distance fog from the _z pass, a mist band,
rain, snow, dust, sea spray, embers, bloom, colour grade and vignette. Also writes the sky mask (for Starfield)."""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import recipes


def fbm(rng, W, H, octaves=((6, 8), (14, 18), (30, 40)), w=(0.55, 0.3, 0.15)):
    n = np.zeros((H, W), np.float32)
    for (a, b), k in zip(octaves, w):
        n += k * np.asarray(Image.fromarray((rng.random((b, a)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    return n


def smoke(out, plumes, rng, z):
    """Rising smoke columns from projected fire positions: widen and drift as they climb; fire-lit at the base."""
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for p in plumes:
        if not p.get("front", True):
            continue
        u, v, ru = p["u"] * W, p["v"] * H, max(p["ru"] * H, 4)
        drift = p.get("drift", 0.35)
        rise = np.clip((v - yy) / H, 0, None)                       # 0 at the source, grows upward
        cx = u + drift * rise * H * 0.8 + np.sin(rise * 9 + u) * ru * 0.4
        width = ru * (0.6 + rise * 6)
        env = np.exp(-((xx - cx) / width) ** 2) * (yy < v + ru * 0.3) * np.clip(1 - rise * 0.9, 0, 1)
        n = fbm(rng, W, H)
        a = np.clip(env * (n - 0.1) * 1.2, 0, 0.7) * (z > p.get("dist", 0) * 0.97)
        c = np.array(p.get("c", (0.34, 0.3, 0.29)))
        base_glow = np.exp(-rise * 18)[..., None] * np.array([1.0, 0.5, 0.2]) * 0.45
        col = c + base_glow * (n[..., None] > 0.45)
        out = out * (1 - a[..., None]) + col * a[..., None]
    return out


def run(rid, shot="card", seed=1):
    if shot == "battle":
        import battles
        r = battles.B[rid]
    else:
        r = recipes.R[rid]
    P = r.get("post", {})
    base = "s/%s_%s" % (rid, shot)
    im = np.asarray(Image.open(base + ".png").convert("RGB")).astype(np.float32) / 255
    z = np.asarray(Image.open(base + "_z.png").convert("L")).astype(np.float32) / 255
    H, W = z.shape
    sky = (z > min(0.985, z.max() - 0.003)).astype(np.float32)   # the z pass goes through AgX, so the sky is ~0.69, not 1
    Image.fromarray((sky * 255).astype(np.uint8)).save(base + "_sky.png")
    rng = np.random.default_rng(seed)
    out = im.copy()
    # distance fog
    if "fog" in P:
        fc = np.array(P["fog"])
        f = 1 - np.exp(-(z ** 1.25) * P.get("fog_d", 1.0) * 1.1)
        f = f * (1 - sky) * 0.9 + sky * 0.0
        out = out * (1 - f[..., None]) + fc * f[..., None]
    if "mist_band" in P:
        a, b = P["mist_band"]
        v = np.linspace(0, 1, H)[:, None]
        n = np.asarray(Image.fromarray((rng.random((12, 8)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
        band = np.clip(1 - np.abs(v - (a + b) / 2) / ((b - a) / 2), 0, 1) * (0.5 + 0.5 * n) * np.clip(z * 3, 0, 1)
        out = out * (1 - band[..., None] * 0.75) + np.array(P["fog"]) * band[..., None] * 0.75
    if "dust" in P:
        n = np.asarray(Image.fromarray((rng.random((10, 7)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
        v = np.linspace(0, 1, H)[:, None]
        d = np.clip((v - 0.3) * 1.6, 0, 1) * n * 0.45 * np.clip(z * 4, 0, 1)
        out = out * (1 - d[..., None]) + np.array(P["fog"]) * d[..., None]
    if os.path.exists(base + "_meta.json"):
        out = smoke(out, json.load(open(base + "_meta.json")), rng, z)
    g = np.array(P.get("grade", [1, 1, 1]))
    out = np.clip(out * g, 0, 1)
    if P.get("bloom"):
        b = Image.fromarray((np.clip(out - 0.7, 0, 1) / 0.3 * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))
        out = np.clip(out + np.asarray(b).astype(np.float32) / 255 * P["bloom"] * np.array([1.0, 0.7, 0.4]), 0, 1)
    v = np.linspace(-1, 1, H)[:, None]
    u = np.linspace(-1, 1, W)[None, :]
    vig = 1 - P.get("vignette", 0.25) * np.clip(u * u * 0.8 + v * v * 0.6, 0, 1)
    out = out * vig[..., None]
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if P.get("rain"):
        for _ in range(P["rain"]):
            x, y = rng.uniform(-20, W), rng.uniform(-20, H)
            L = rng.uniform(8, 20)
            d.line([x, y, x + L * 0.25, y + L], fill=(215, 225, 235, int(rng.uniform(50, 120))), width=1)
    if P.get("snow"):
        for _ in range(P["snow"]):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            r = rng.uniform(0.6, 2.2)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(rng.uniform(140, 230))))
    if P.get("embers"):
        for _ in range(P["embers"]):
            x, y = rng.uniform(0, W), rng.uniform(H * 0.1, H)
            r = rng.uniform(0.6, 1.6)
            d.ellipse([x - r * 3, y - r * 3, x + r * 3, y + r * 3], fill=(255, 120, 30, 30))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 200, 110, 230))
    if P.get("spray"):
        for _ in range(140):
            x, y = rng.uniform(0, W), rng.uniform(H * 0.2, H * 0.6)
            r = rng.uniform(0.5, 1.5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 235, 250, int(rng.uniform(60, 150))))
            d.line([x, y, x + 6, y - 1], fill=(240, 235, 250, 40))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.4)))
    img.convert("RGB").save(base + "_post.png")
    return img


if __name__ == "__main__":
    for a in sys.argv[1:] or list(recipes.R):
        rid, _, shot = a.partition(":")
        run(rid, shot or "card")
        print("post", rid)

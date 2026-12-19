"""Procedural texture helpers (numpy + PIL). Everything tiles seamlessly."""
import io
import zipfile

import numpy as np
from PIL import Image

PAK0 = r"C:\Users\winrid\Documents\ETLegacy\etmain\pak0.pk3"


def rng(seed):
    return np.random.default_rng(seed)


def noise(size, scale, seed=0):
    """Tileable smooth noise in [0,1]. scale ~ feature size in pixels."""
    r = rng(seed)
    white = r.standard_normal((size, size))
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    sigma = 1.0 / max(scale, 1e-3)
    filt = np.exp(-(fx ** 2 + fy ** 2) / (2 * (sigma / 2.5) ** 2))
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * filt))
    out -= out.min()
    return out / (out.max() or 1)


def fbm(size, base_scale, octaves=4, seed=0):
    total, amp, norm = np.zeros((size, size)), 1.0, 0.0
    for o in range(octaves):
        total += amp * noise(size, base_scale / (2 ** o), seed + o * 17)
        norm += amp
        amp *= 0.5
    return total / norm


def to_img(arr, mode="RGB"):
    return Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), mode)


def from_img(im):
    return np.asarray(im.convert("RGBA" if im.mode in ("RGBA", "LA") else "RGB"), np.float64) / 255.0


def load_pk3_image(pk3, path):
    with zipfile.ZipFile(pk3) as z:
        return Image.open(io.BytesIO(z.read(path))).copy()


def snow_layer(size, seed=1):
    """Bright, slightly blue snow with soft drifts and sparkles."""
    n = fbm(size, size / 3, 5, seed)
    fine = fbm(size, 6, 2, seed + 5)
    base = 0.86 + 0.10 * n + 0.04 * fine
    col = np.stack([base * 0.96, base * 0.98, base * 1.02], -1)
    sparkle = rng(seed + 9).random((size, size)) > 0.9985
    col[sparkle] = 1.0
    return np.clip(col, 0, 1)


def overlay_snow(src, coverage, seed=3, edge=0.08, dust=0.12, crevice_bias=0.5, feature=4):
    """Lay snow over an RGB float image. coverage ~ fraction of area that is snow.
    feature: snow patch size as a fraction of the tile (size / feature)."""
    h, w = src.shape[:2]
    size = max(h, w)
    n = fbm(size, size / feature, 4, seed)[:h, :w]
    lum = src[..., :3].mean(-1)
    # snow collects in dark gaps (mortar, crevices) first
    field = n + crevice_bias * (lum.mean() - lum)
    thresh = np.quantile(field, 1 - coverage)
    mask = np.clip((field - thresh) / edge + 0.5, 0, 1)
    snow = snow_layer(size, seed + 1)[:h, :w]
    dusted = src[..., :3] * (1 - dust) + snow * dust
    # cool the exposed material a touch
    dusted = dusted * np.array([0.95, 0.97, 1.02])
    out = dusted * (1 - mask[..., None]) + snow * mask[..., None]
    return np.clip(out, 0, 1)


def radial_glow(size, color, falloff=2.2, core=0.25):
    y, x = np.mgrid[0:size, 0:size]
    c = (size - 1) / 2
    d = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    a = np.clip(1 - d, 0, 1) ** falloff
    hot = np.clip(1 - d / core, 0, 1) ** 2
    rgb = np.clip(np.array(color)[None, None, :] * a[..., None] + hot[..., None] * 0.9, 0, 1)
    return rgb


def glow_sprite(size, color, falloff=2.2, core=0.25):
    """radial_glow split into (rgb, alpha) for a `blendFunc GL_SRC_ALPHA GL_ONE` sprite: alpha
    carries the glow's shape and rgb its colour, so rgb * alpha is the additive glow. Additive
    (`blendFunc add`) glows go wrong in ET's distance fog: GL fog pulls every fragment towards the
    fog colour before it is added, so the black corners of the sprite light up as a square. With the
    shape in alpha, a fogged corner still adds nothing. Fully transparent texels keep the glow colour
    so filtering never darkens the edge."""
    glow = radial_glow(size, color, falloff, core)
    alpha = glow.max(-1)
    rgb = np.where(alpha[..., None] > 1e-3, glow / np.maximum(alpha[..., None], 1e-3), np.array(color)[None, None, :])
    return np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)


def gift_paper(size, base, accent, ribbon, pattern="dots", seed=0, ribbon_width=0.13, ribbons=True):
    """Wrapping paper with a ribbon cross through the middle of the tile."""
    y, x = np.mgrid[0:size, 0:size] / size
    col = np.ones((size, size, 3)) * np.array(base)
    # paper sheen
    col *= (0.92 + 0.08 * fbm(size, size / 3, 3, seed))[..., None]
    k = 8
    if pattern == "dots":
        d = np.sqrt(((x * k) % 1 - 0.5) ** 2 + ((y * k) % 1 - 0.5) ** 2)
        m = np.clip((0.18 - d) * 60, 0, 1)
    elif pattern == "stripes":
        m = (((x + y) * k) % 1 < 0.28).astype(float)
    elif pattern == "stars":
        gx, gy = (x * k) % 1 - 0.5, (y * k) % 1 - 0.5
        ang = np.arctan2(gy, gx)
        r = np.sqrt(gx ** 2 + gy ** 2)
        star_r = 0.22 * (0.55 + 0.45 * np.cos(5 * ang) ** 2)
        m = np.clip((star_r - r) * 50, 0, 1)
    else:
        m = np.zeros_like(x)
    col = col * (1 - m[..., None]) + np.array(accent) * m[..., None]
    if ribbons:
        for coord in (x, y):
            dist = np.abs(coord - 0.5)
            band = np.clip((ribbon_width / 2 - dist) * size * 0.5, 0, 1)
            shade = 0.85 + 0.25 * np.cos(dist / (ribbon_width / 2) * np.pi / 2)
            edge = np.clip(1 - np.abs(dist - ribbon_width * 0.36) * size * 0.4, 0, 1) * 0.25
            rib = np.array(ribbon)[None, None, :] * shade[..., None] + edge[..., None]
            col = col * (1 - band[..., None]) + rib * band[..., None]
    return np.clip(col, 0, 1)


def needles(size, seed=0):
    """Fir needle texture: dark green strokes, lighter tips, a little snow on top edges."""
    r = rng(seed)
    col = np.zeros((size, size, 3)) + np.array([0.05, 0.16, 0.07])
    img = to_img(col)
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    for _ in range(size * 14):
        x0, y0 = r.random() * size, r.random() * size
        ln = size * (0.03 + r.random() * 0.05)
        ang = (r.random() - 0.5) * 1.2 + np.pi / 2
        x1, y1 = x0 + np.cos(ang) * ln * (1 if r.random() > 0.5 else -1), y0 + np.sin(ang) * ln
        g = 0.18 + r.random() * 0.35
        c = (int(255 * g * 0.35), int(255 * g), int(255 * g * 0.45))
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d.line([(x0 + ox, y0 + oy), (x1 + ox, y1 + oy)], fill=c, width=2)
    arr = from_img(img)
    # snow dusting near the top of the tile (top of each cone row)
    y = np.mgrid[0:size, 0:size][0] / size
    n = fbm(size, size / 10, 3, seed + 3)
    snow = np.clip((0.22 - y) * 6 + (n - 0.55) * 2.5, 0, 1) * 0.8
    arr = arr * (1 - snow[..., None]) + np.array([0.92, 0.95, 1.0]) * snow[..., None]
    return np.clip(arr, 0, 1)


def pine_spray(w=256, h=128, seed=0):
    """A fir branch seen from above, base at the left edge and tip at the right: a twig down the
    middle with side twigs, all covered in needles, a little snow on some. Returns (rgb, alpha)
    for an alpha-tested card."""
    from PIL import ImageDraw
    r = rng(seed)
    S = 2  # draw large and downsample for soft edges
    W, H = w * S, h * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = H / 2

    def half_width(x):
        f = x / W
        return H * 0.47 * (1 - 0.5 * f) * min(1.0, (1 - f) / 0.12)

    def needle_col():
        if r.random() < 0.1:
            g = 0.75 + 0.2 * r.random()
            return (int(255 * g * 0.92), int(255 * g * 0.96), int(255 * g), 255)
        g = 0.08 + r.random() * 0.20
        return (int(255 * g * 0.30), int(255 * g * 0.9), int(255 * g * 0.55), 255)

    twigs = [((0, cy), (W * 0.97, cy + r.uniform(-3, 3) * S))]
    for x in np.arange(W * 0.03, W * 0.86, W * 0.045):
        for side in (-1, 1):
            hw = half_width(x) * r.uniform(0.7, 1.0)
            ang = np.radians(r.uniform(35, 55))
            ln = hw / np.sin(ang)
            twigs.append(((x + r.uniform(-4, 4) * S, cy), (x + np.cos(ang) * ln, cy + side * hw)))
    for (x0, y0), (x1, y1) in twigs:
        d.line([(x0, y0), (x1, y1)], fill=(40, 28, 16, 255), width=S)
    for (x0, y0), (x1, y1) in twigs:
        ln = np.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / ln, (y1 - y0) / ln
        for t in np.arange(0, ln, 1.3 * S):
            px, py = x0 + dx * t, y0 + dy * t
            nl = S * r.uniform(8, 14) * (1 - 0.4 * t / ln)
            for side in (-1, 1):
                a = np.arctan2(dy, dx) + side * np.radians(r.uniform(30, 75))
                d.line([(px, py), (px + np.cos(a) * nl, py + np.sin(a) * nl)], fill=needle_col(), width=S)
    arr = from_img(img.resize((w, h), Image.LANCZOS))
    rgb, alpha = arr[..., :3], arr[..., 3]
    # transparent texels take the needle colour so mipmaps don't fringe dark
    mean = (rgb * alpha[..., None]).sum((0, 1)) / max(alpha.sum(), 1)
    rgb = np.where(alpha[..., None] > 0.05, rgb / np.maximum(alpha[..., None], 1.0), mean)
    return np.clip(rgb, 0, 1), np.clip(alpha * 1.3, 0, 1)


def candy_stripes(size, turns=3):
    y, x = np.mgrid[0:size, 0:size] / size
    t = (x + y * turns) % 1.0
    red = (t < 0.33)
    thin = (np.abs(t - 0.5) < 0.04)
    col = np.ones((size, size, 3)) * np.array([0.97, 0.96, 0.94])
    col[red] = [0.82, 0.05, 0.08]
    col[thin] = [0.25, 0.6, 0.25]
    return col


def save(arr, path, alpha=None):
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if alpha is not None:
        rgba = np.concatenate([arr, alpha[..., None]], -1)
        to_img(rgba, "RGBA").save(path)
    elif path.endswith(".jpg"):
        to_img(arr).save(path, quality=90)
    else:
        to_img(arr).save(path)

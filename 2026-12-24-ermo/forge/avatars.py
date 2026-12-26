"""Fetches Rocketbox avatars and clips into the cache, and takes every readable mark off their clothes. Works inside and outside Blender."""
import hashlib, json, os, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROOM = ROOT / ".build/sources/people"
RAW = "https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/Assets"


# Lettering, badges, cards and brand marks in the textures: left, top, right, bottom in thousandths.
# A fifth value of 0 lays plain cloth there, where nothing nearby fits.
MARKS = {
    "m016_body": ((257, 766, 290, 823), (708, 766, 741, 823),),
    "m018_body": ((68, 56, 126, 126), (882, 56, 944, 126),),
    "m103_body": ((840, 124, 857, 152), (562, 699, 578, 725),),
    "m103_tools": ((0, 754, 497, 865), (427, 431, 497, 468),),
    "f004_body": ((853, 615, 903, 642),),
    "f008_body": ((429, 474, 569, 619), (474, 801, 542, 857), (930, 373, 959, 416),),
    "f019_body": ((566, 642, 598, 658),),
    "m131_body": ((435, 234, 466, 288), (462, 230, 538, 253), (509, 244, 534, 267), (683, 265, 708, 319), (335, 292, 369, 325),),
    "m131_helmet": ((787, 758, 952, 944),),
    "m131_flashlight": ((203, 406, 294, 729),),
    "m135_flashlight": ((203, 406, 294, 729),),
    "m138_body": ((443, 224, 559, 259), (400, 484, 451, 505), (122, 571, 188, 644), (822, 571, 888, 644),),
    "m135_body": ((110, 580, 168, 650), (830, 580, 890, 650), (435, 234, 466, 288), (462, 230, 538, 253), (509, 244, 534, 267), (683, 265, 708, 319), (335, 292, 369, 325),),
    "m106_body": ((837, 124, 857, 151), (629, 561, 650, 589),),
    "m003_body": ((248, 778, 300, 818), (706, 778, 758, 818),),
    "m006_body": ((81, 23, 124, 52), (464, 499, 528, 567),),
    "m011_body": ((596, 807, 619, 830),),
    "m013_body": ((62, 4, 101, 31),),
    "m012_body": ((62, 0, 130, 28),),
    "f012_body": ((514, 558, 616, 640), (68, 568, 150, 628), (850, 568, 930, 628), (238, 244, 272, 270), (160, 954, 188, 982),),
    "f012_head": ((458, 660, 540, 722), (172, 372, 214, 458)),
    "m019_body": ((428, 526, 574, 740), (488, 418, 513, 442), (58, 48, 136, 128), (876, 48, 958, 128), (308, 898, 346, 938), (654, 898, 692, 938), (254, 780, 296, 806), (710, 780, 756, 806),),
    "m001_body": ((52, 54, 126, 118), (878, 56, 950, 120),),
    "m007_body": ((64, 62, 130, 116), (884, 62, 946, 116),),
    "m023_body": ((68, 35, 118, 60), (280, 973, 313, 996), (692, 973, 729, 996),),
    "f153_body": ((559, 6, 634, 52),),
    "m152_body": ((526, 905, 602, 952),),
    "sm024_body": ((128, 526, 211, 621), (795, 528, 867, 621), (393, 545, 453, 571), (484, 582, 522, 623),),
    "sm024_head": ((824, 567, 948, 617),),
    "m157_body": ((433, 427, 522, 464), (118, 518, 184, 551), (824, 518, 890, 551), (499, 830, 582, 975),),
    "m157_equipment": ((70, 50, 161, 91),),
    "m158_equipment": ((70, 50, 161, 91),),
    "m156_equipment": ((70, 50, 161, 91),),
    "m220_body": ((109, 497, 182, 551), (816, 493, 886, 563), (385, 360, 458, 400), (540, 360, 617, 400),),
    "m158_body": ((433, 255, 563, 317, 0), (393, 422, 484, 470),),
    "m172_body": ((429, 186, 571, 251), (578, 545, 642, 588),),
    "m172_head": ((646, 907, 745, 961),),
    "m156_body": ((104, 468, 178, 555), (824, 466, 899, 555), (410, 455, 466, 478), (540, 416, 594, 478),),
    "m156_head": ((646, 729, 741, 828),),
    "f170_body": ((422, 226, 578, 280), (373, 464, 439, 503),),
    "f170_hat": ((513, 741, 687, 845),),
    "f013_body": ((422, 903, 474, 973),),
    "m157_pistol": ((460, 576, 563, 613),),
    "m158_pistol": ((460, 576, 563, 613),),
    "m172_pistol": ((460, 576, 563, 613),),
    "m156_pistol": ((460, 576, 563, 613),),
    "m220_pistol": ((460, 576, 563, 613),),
    "f170_pistol": ((460, 576, 563, 613),),
}


def patch(a, box, others, plain=False):
    """Covers a box with the piece of cloth beside it that fits its rim best, and closes the seam."""
    import numpy as np
    H, W = a.shape[:2]; x0, y0, x1, y1 = box; m = 3; x0, y0, x1, y1 = max(m, x0), max(m, y0), min(W - m, x1), min(H - m, y1); w, h = x1 - x0, y1 - y0
    def rim(x, y): p = a[y - m:y + h + m, x - m:x + w + m]; return np.concatenate([p[:m].reshape(-1, p.shape[2]), p[-m:].reshape(-1, p.shape[2]), p[m:-m, :m].reshape(-1, p.shape[2]), p[m:-m, -m:].reshape(-1, p.shape[2])])
    here = rim(x0, y0); best = None
    for dy in range(-3 * h - 24, 3 * h + 25, max(2, h // 6)):
        for dx in range(-2 * w - 24, 2 * w + 25, max(2, w // 6)):
            x, y = x0 + dx, y0 + dy
            if x < m or y < m or x + w + m > W or y + h + m > H or any(x < b[2] + 2 and x + w > b[0] - 2 and y < b[3] + 2 and y + h > b[1] - 2 for b in others): continue
            c = float(np.abs(rim(x, y) - here).mean()) + 0.25 * float(np.abs(a[y:y + h, x:x + w].std((0, 1)) - here.std(0)).mean())
            if best is None or c < best[0]: best = (c, x, y)
    if best is None or plain: src = np.random.default_rng(1).normal(0, 0.006, (h + 2, w + 2, 1)) * np.ones(a.shape[2], "f") if a.shape[2] < 4 else np.zeros((h + 2, w + 2, a.shape[2]), "f")
    else: _, x, y = best; src = a[y - 1:y + h + 1, x - 1:x + w + 1].copy()
    gap = a[y0 - 1:y1 + 1, x0 - 1:x1 + 1] - src; fill = gap.copy(); fill[1:-1, 1:-1] = gap[[0, -1]].mean((0, 1)) * 0.5 + gap[:, [0, -1]].mean((0, 1)) * 0.5
    for _ in range(4 * max(w, h)): fill[1:-1, 1:-1] = (fill[:-2, 1:-1] + fill[2:, 1:-1] + fill[1:-1, :-2] + fill[1:-1, 2:]) * 0.25
    a[y0:y1, x0:x1] = np.clip((src + fill)[1:-1, 1:-1], 0, 1)


def clean(f):
    """Takes the marks off one cached texture, colour or normal. The texture as it came stays in `marked/`."""
    key = f.stem.split("_color")[0].split("_normal")[0]; boxes = MARKS.get(key)
    if not boxes: return
    stamp = ROOM / "marked" / f"{f.stem}.txt"; now = hashlib.sha1(repr(boxes).encode()).hexdigest()
    if stamp.exists() and stamp.read_text() == now: return
    import OpenImageIO as oiio
    old = ROOM / "marked" / f.name; old.parent.mkdir(exist_ok=True)
    if not old.exists(): shutil.copy(f, old)
    b = oiio.ImageBuf(str(old)); a = b.get_pixels(oiio.FLOAT); H, W = a.shape[:2]; at = [(l * W // 1000, t * H // 1000, r * W // 1000 + 1, u * H // 1000 + 1) for l, t, r, u, *_ in boxes]
    for q, box in zip(at, boxes): patch(a, q, at, len(box) > 4)
    o = oiio.ImageBuf(oiio.ImageSpec(W, H, a.shape[2], oiio.UINT8)); o.set_pixels(oiio.ROI(), a); tmp = f.with_name(f".{os.getpid()}_{f.name}"); o.write(str(tmp)); os.replace(tmp, f); stamp.write_text(now)


def listing():
    f = ROOM / "tree.json"
    if not f.exists():
        ROOM.mkdir(parents=True, exist_ok=True)
        f.write_bytes(subprocess.run(["curl", "-sSfL", "-A", "asset-fetcher/1.0", "https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1"], check=True, capture_output=True).stdout)
    return [t["path"] for t in json.loads(f.read_text())["tree"]]


def get(paths):
    """Paths below Assets/. Downloads side by side what is missing."""
    todo = [p for p in paths if not (ROOM / p).exists()]
    if todo:
        lines = []
        for p in todo:
            (ROOM / p).parent.mkdir(parents=True, exist_ok=True); lines += [f'url="{RAW}/{p.replace(" ", "%20")}"', f'output="{ROOM / p}.part"']
        subprocess.run(["curl", "-sSfL", "--retry", "3", "--parallel", "--parallel-max", "4", "-A", "asset-fetcher/1.0", "-K", "-"], input="\n".join(lines), text=True, check=True)
        for p in todo: os.replace(f"{ROOM / p}.part", ROOM / p)
    return [ROOM / p for p in paths]


def avatar(name):
    """The rig and its colour and normal maps, kept at 1024 pixels."""
    head = next(p for p in listing() if p.startswith("Assets/Avatars/") and p.endswith(f"/{name}/Export/{name}.fbx")).removeprefix("Assets/")
    base = head.rsplit("/Export/", 1)[0]
    maps = [p.removeprefix("Assets/") for p in listing() if p.startswith(f"Assets/{base}/Textures/") and not p.endswith(("specular.tga", ".meta"))]
    small = [ROOM / (p.removesuffix(".tga") + ".png") for p in maps]
    if not all(f.exists() for f in small):
        import OpenImageIO as oiio
        for src, f in zip(get(maps), small):
            b = oiio.ImageBuf(str(src)); s = b.spec(); k = max(1, max(s.width, s.height) // 1024)
            oiio.ImageBufAlgo.resize(b, roi=oiio.ROI(0, s.width // k, 0, s.height // k, 0, 1, 0, s.nchannels)).write(str(f), "uint8"); src.unlink()
    for f in small: clean(f)
    return [*get([head]), *small]


def clip(name):
    path = next(p for p in listing() if p.startswith("Assets/Animations/all_animations_max") and p.endswith(f"/{name}.max.fbx")).removeprefix("Assets/")
    return get([path])[0]


if __name__ == "__main__":
    import sys
    for n in sys.argv[1:]: print(*(avatar(n) if "_" in n and n[0].isupper() else [clip(n)]), sep="\n")

#!/usr/bin/env python3
"""주차각 앱 아이콘 '각' — 정밀 플랫 SVG 벡터 + PNG 세트 생성기.

디자인(1024 그리드, stroke 기반):
  · 흰색 초성 'ㄱ'  — 가로획 + 오른쪽 세로획이 90도 직각(miter join)
  · 흰색 중성 'ㅏ'  — 세로획 + 짧은 가로획
  · 청록 받침 'ㄱ'  — 초성 'ㄱ'과 같은 획 두께·같은 직각 (위/아래 두 ㄱ이 주차칸 양쪽 모서리)
모든 획은 axis-aligned(수평/수직)이고 양 끝만 둥근 캡, 꺾임은 칼각.
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

NAVY = (0x0F, 0x17, 0x2A)
WHITE = (0xFF, 0xFF, 0xFF)
TEAL = (0x0F, 0xB5, 0xA6)

T = 104.0           # 획 두께
WHITE_PATHS = [
    [(263, 274), (457, 274), (457, 460)],   # 초성 ㄱ (직각)
    [(626, 252), (626, 500)],               # ㅏ 세로획
    [(626, 407), (761, 407)],               # ㅏ 가로획
]
TEAL_PATHS = [
    [(316, 645), (611, 645), (611, 772)],   # 받침 ㄱ (직각)
]


# ---------- SVG ----------
def svg_paths(stroke=T, indent="    "):
    out = []
    for p in WHITE_PATHS:
        d = "M " + " ".join(("L %s %s" % pt if i else "%s %s" % pt) for i, pt in enumerate(p))
        out.append('%s<path d="%s" fill="none" stroke="#FFFFFF" stroke-width="%g" stroke-linecap="round" stroke-linejoin="miter"/>' % (indent, d, stroke))
    for p in TEAL_PATHS:
        d = "M " + " ".join(("L %s %s" % pt if i else "%s %s" % pt) for i, pt in enumerate(p))
        out.append('%s<path d="%s" fill="none" stroke="#0FB5A6" stroke-width="%g" stroke-linecap="round" stroke-linejoin="miter"/>' % (indent, d, stroke))
    return "\n".join(out)


def svg_doc(radius=0, scale=1.0):
    """radius 0 = full-bleed(OS가 모서리 자름). scale = 글리프 확대 배율(중심 기준)."""
    rect = ('<rect width="1024" height="1024" fill="#0F172A"/>' if radius <= 0
            else '<rect width="1024" height="1024" rx="%g" ry="%g" fill="#0F172A"/>' % (radius, radius))
    glyph = svg_paths()
    if scale != 1.0:
        s = scale
        tx = 512 * (1 - s)
        glyph = '    <g transform="translate(%g %g) scale(%g)">\n%s\n    </g>' % (tx, tx, s, glyph)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024" role="img" aria-label="주차각">\n'
            '  <title>주차각</title>\n'
            '  %s\n%s\n</svg>\n' % (rect, glyph))


# ---------- PNG (PIL, 4x 슈퍼샘플) ----------
def draw_glyph(d, scale_pts, s, ox, oy, color):
    """scale_pts(points) -> supersampled 좌표."""
    w = T * s
    for p in scale_pts:
        pts = [(x, y) for x, y in p]
        nseg = len(pts) - 1
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            x0, y0 = a
            x1, y1 = b
            # 꺾임(내부 정점) 쪽은 w/2 만큼 연장해 칼각(miter) 모서리를 완성
            sx = 0 if i == 0 else w / 2
            ex = 0 if i == nseg - 1 else w / 2
            if y0 == y1:      # 수평
                xa, xb = min(x0, x1), max(x0, x1)
                if x0 > x1:
                    sx, ex = ex, sx
                d.rectangle([xa - sx, y0 - w / 2, xb + ex, y0 + w / 2], fill=color)
            elif x0 == x1:    # 수직
                ya, yb = min(y0, y1), max(y0, y1)
                if y0 > y1:
                    sx, ex = ex, sx
                d.rectangle([x0 - w / 2, ya - sx, x0 + w / 2, yb + ex], fill=color)
            else:
                d.line([a, b], fill=color, width=int(round(w)))
        for cx, cy in (pts[0], pts[-1]):   # 둥근 캡
            d.ellipse([cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2], fill=color)


def render(size, radius=0, scale=1.0, ss=4):
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = big / 1024.0
    r = radius * k
    if r > 0:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=r, fill=NAVY + (255,))
    else:
        d.rectangle([0, 0, big, big], fill=NAVY + (255,))

    def scale_pts(p):
        cx = cy = 512.0
        return [((((x - cx) * scale + cx) * k), (((y - cy) * scale + cy) * k)) for x, y in p]

    kw = dict(s=k)
    draw_glyph(d, [scale_pts(p) for p in WHITE_PATHS], k, 0, 0, WHITE + (255,))
    draw_glyph(d, [scale_pts(p) for p in TEAL_PATHS], k, 0, 0, TEAL + (255,))
    return img.resize((size, size), Image.LANCZOS)


def main():
    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)

    # SVG
    open(os.path.join(assets, "icon-gak.svg"), "w").write(svg_doc())
    open(os.path.join(assets, "icon-gak-favicon.svg"), "w").write(svg_doc(radius=224, scale=1.10))

    # PNG 세트 (앱 아이콘·매니페스트·애플터치: full-bleed)
    jobs = [(1024, 0, 1.0), (512, 0, 1.0), (192, 0, 1.0), (180, 0, 1.0)]
    for size, radius, scale in jobs:
        render(size, radius, scale).save(os.path.join(assets, "icon-gak-%d.png" % size))
    # 파비콘(16~32px): 둥근 모서리 + 글리프 확대
    for size in (32, 16):
        render(size, 224, 1.10).save(os.path.join(assets, "icon-gak-%d.png" % size))

    print("wrote:", sorted(os.listdir(assets)))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""주차각 앱 아이콘 '각' — 정밀 플랫 SVG 벡터 + PNG 세트 생성기 (v2, 제미나이 교차검수 반영).

제미나이 리뷰(2026-12-17) 반영 사항:
  1) 둥근 캡(round cap) 제거 → 모든 획 끝·모서리를 같은 미세 라운드(r=10/1024 ≈ 1%)로 통일
  2) 초성 'ㄱ' 세로획 연장 → '가'의 바닥선을 'ㅏ' 바닥(y=552)과 수평에 가깝게(y=545)
  3) 자모 간격 축소 → ㄱ–ㅏ 가로 58px(획 두께의 56%), 가–받침 세로 33px(32%)
  4) 받침 'ㄱ' 우측 외곽선을 'ㅏ' 우측 외곽선(x=678)과 0px 오차로 일치
  5) 사방 여백 19.9% 균등(캔버스 1024, 심볼 bbox 211~813 × 200~824, 중심 512,512)

도형은 모두 axis-aligned 폴리곤이며, 꼭짓점만 r=10 으로 둥글린 '정밀 벡터'입니다(스트로크 미사용).
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

NAVY = (0x0F, 0x17, 0x2A)
WHITE = (0xFF, 0xFF, 0xFF)
TEAL = (0x0F, 0xB5, 0xA6)

T = 104.0          # 획 두께
H = T / 2.0        # 52
R = 10.0           # 모서리 미세 라운드 (제미나이 권장 8~10 / 1024)

# --- 폴리곤(시계방향) ------------------------------------------------------
# 초성 'ㄱ' : 가로획 top y=222, 오른쪽 세로획 외곽 x=516, 세로획 끝 y=545
G1 = [(211, 222), (516, 222), (516, 545), (412, 545), (412, 326), (211, 326)]
# 'ㅏ' 세로획 : x 574~678, y 200~552
V = [(574, 200), (678, 200), (678, 552), (574, 552)]
# 'ㅏ' 가로획 : y 333~437, x 626(세로획 안쪽에서 겹침)~813
TICK = [(626, 333), (813, 333), (813, 437), (626, 437)]
# 받침 'ㄱ' : 가로획 top y=585, 오른쪽 외곽 x=678, 세로획 끝 y=824, 왼쪽 끝 x=264
G2 = [(264, 585), (678, 585), (678, 824), (574, 824), (574, 689), (264, 689)]

WHITE_SHAPES = [G1, V, TICK]
TEAL_SHAPES = [G2]


# ---------- 기하 ----------
def _rounded(poly, r):
    """폴리곤 -> (꼭짓점별 진입점/이탈점, 반경) 리스트."""
    n = len(poly)
    out = []
    for i in range(n):
        px, py = poly[i - 1]
        vx, vy = poly[i]
        nx, ny = poly[(i + 1) % n]
        d1 = (vx - px, vy - py)
        d2 = (nx - vx, ny - vy)
        l1 = (d1[0] ** 2 + d1[1] ** 2) ** .5
        l2 = (d2[0] ** 2 + d2[1] ** 2) ** .5
        u1 = (d1[0] / l1, d1[1] / l1)
        u2 = (d2[0] / l2, d2[1] / l2)
        rr = min(r, l1 / 2, l2 / 2)
        a = (vx - u1[0] * rr, vy - u1[1] * rr)
        b = (vx + u2[0] * rr, vy + u2[1] * rr)
        cross = u1[0] * u2[1] - u1[1] * u2[0]
        out.append((a, b, rr, 1 if cross > 0 else 0, (vx, vy)))
    return out


def flatten(poly, r=R, n=8):
    """둥근 폴리곤을 선분으로 평탄화한 점 목록(PIL 래스터용). 모든 꼭짓점은 90도."""
    import math
    out = []
    for a, b, rr, sweep, v in _rounded(poly, r):
        out.append(a)
        if rr <= 0:
            continue
        # 직각 모서리: 호 중심 c = a + b - v (한 변 rr 인 정사각형의 안쪽 꼭짓점)
        c = (a[0] + b[0] - v[0], a[1] + b[1] - v[1])
        ang_a = math.atan2(a[1] - c[1], a[0] - c[0])
        ang_b = math.atan2(b[1] - c[1], b[0] - c[0])
        d = ang_b - ang_a
        while d > math.pi:
            d -= 2 * math.pi
        while d < -math.pi:
            d += 2 * math.pi
        for k in range(1, n + 1):
            ang = ang_a + d * (k / float(n))
            out.append((c[0] + rr * math.cos(ang), c[1] + rr * math.sin(ang)))
    return out


def path_d(poly, r=R, scale=1.0, dx=0.0, dy=0.0):
    v = _rounded(poly, r)
    def f(p):
        return "%.2f %.2f" % (p[0] * scale + dx, p[1] * scale + dy)
    a0 = v[0][0]
    d = "M" + f(a0)
    for i, (a, b, rr, sweep, _v) in enumerate(v):
        d += " L" + f(a)
        if rr > 0:
            d += " A%.2f %.2f 0 0 %d %s" % (rr * scale, rr * scale, sweep, f(b))
        else:
            d += " L" + f(b)
    return d + " Z"


def svg_shapes(r=R, scale=1.0, dx=0.0, dy=0.0, indent="    "):
    out = []
    for poly in WHITE_SHAPES:
        out.append('%s<path d="%s" fill="#FFFFFF"/>' % (indent, path_d(poly, r, scale, dx, dy)))
    for poly in TEAL_SHAPES:
        out.append('%s<path d="%s" fill="#0FB5A6"/>' % (indent, path_d(poly, r, scale, dx, dy)))
    return "\n".join(out)


# ---------- SVG ----------
def svg_doc(radius=0, scale=1.0):
    rect = ('<rect width="1024" height="1024" fill="#0F172A"/>' if radius <= 0 else
            '<rect width="1024" height="1024" rx="%g" ry="%g" fill="#0F172A"/>' % (radius, radius))
    if scale == 1.0:
        glyph = svg_shapes()
    else:
        tx = 512 * (1 - scale)
        glyph = ('    <g transform="translate(%.2f %.2f) scale(%.3f)" '
                 'stroke-linejoin="round">\n%s\n    </g>' % (tx, tx, scale, svg_shapes()))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024" role="img" aria-label="주차각">\n'
            '  <title>주차각</title>\n'
            '  %s\n%s\n</svg>\n' % (rect, glyph))


def mark_inline(indent="        "):
    """헤더 브랜드 마크용 인라인 SVG(둥근 사각 배경 + 심볼)."""
    return ('<svg class="mark" viewBox="0 0 1024 1024" aria-hidden="true" focusable="false">\n'
            '%s  <rect width="1024" height="1024" rx="224" fill="#0F172A"/>\n%s\n%s</svg>'
            % (indent, svg_shapes(indent=indent + "  "), indent))


# ---------- PNG ----------
def render(size, radius=0, scale=1.0, ss=4):
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = big / 1024.0
    if radius > 0:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=radius * k, fill=NAVY + (255,))
    else:
        d.rectangle([0, 0, big, big], fill=NAVY + (255,))

    def tf(p):
        x = ((p[0] - 512) * scale + 512) * k
        y = ((p[1] - 512) * scale + 512) * k
        return (x, y)

    def draw_poly(poly, color):
        pts = [tf(p) for p in flatten(poly, R)]
        d.polygon(pts, fill=color)

    for poly in WHITE_SHAPES:
        draw_poly(poly, WHITE + (255,))
    for poly in TEAL_SHAPES:
        draw_poly(poly, TEAL + (255,))
    return img.resize((size, size), Image.LANCZOS)


def main():
    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)

    open(os.path.join(assets, "icon-gak.svg"), "w").write(svg_doc())
    open(os.path.join(assets, "icon-gak-favicon.svg"), "w").write(svg_doc(radius=224, scale=1.10))
    open(os.path.join(assets, "icon-gak-mark.svg"), "w").write(svg_doc(radius=224, scale=1.0))

    for size in (1024, 512, 192, 180):
        render(size).save(os.path.join(assets, "icon-gak-%d.png" % size))
    for size in (32, 16):
        render(size, radius=224, scale=1.10).save(os.path.join(assets, "icon-gak-%d.png" % size))

    snippet = os.path.join(ROOT, "tools", "mark_inline.html")
    open(snippet, "w").write(mark_inline())
    print("wrote icons +", os.path.basename(snippet))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""주차각 v6.6 Open Graph 이미지(1200x630) 생성.

공식 슬로건만 담습니다.
  리드: 도착할 때 막히면 짜증 나니까
  메인: 공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷
옛 좁은 문구나 하단에서 잘리는 안내 줄은 넣지 않습니다.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "og-juchagak.png")
ICON = os.path.join(ROOT, "assets", "icon-gak-192.png")
FONT_B = "/workspace/fonts/NanumGothic-Bold.ttf"
FONT_R = "/workspace/fonts/NanumGothic-Regular.ttf"
W, H = 1200, 630


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient_bg():
    img = Image.new("RGB", (W, H), "#F7FCFB")
    px = img.load()
    c1 = (247, 252, 251)
    c2 = (229, 246, 243)
    for y in range(H):
        for x in range(W):
            t = (x / W * 0.45 + y / H * 0.55)
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    return img.convert("RGBA")


def soft_circle(base, cx, cy, r, color, blur=45, alpha=120):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def main():
    img = gradient_bg()
    # 은은한 민트 글로우 — 글자 가독성을 해치지 않도록 가장자리만
    soft_circle(img, 1065, 78, 190, (15, 181, 166), 55, 60)
    soft_circle(img, 120, 580, 210, (47, 107, 255), 65, 26)
    soft_circle(img, 1080, 570, 150, (15, 181, 166), 50, 34)

    d = ImageDraw.Draw(img)
    # 상단 브랜딩: 각 로고 + 주차각
    icon_size = 88
    icon = Image.open(ICON).convert("RGBA").resize((icon_size, icon_size), Image.LANCZOS)
    mask = Image.new("L", (icon_size, icon_size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, icon_size - 1, icon_size - 1), radius=22, fill=255)
    icon.putalpha(mask)
    brand_font = font(FONT_B, 46)
    brand = "주차각"
    brand_w = d.textlength(brand, font=brand_font)
    lock_w = icon_size + 16 + brand_w
    bx = int((W - lock_w) / 2)
    by = 78
    img.alpha_composite(icon, (bx, by))
    d.text((bx + icon_size + 16, by + icon_size / 2 - 2), brand, font=brand_font, fill=(13, 27, 42, 255), anchor="lm")
    # 브랜드 아래 짧은 민트 액센트
    d.rounded_rectangle((W / 2 - 30, by + icon_size + 22, W / 2 + 30, by + icon_size + 27), radius=3, fill=(15, 181, 166, 255))

    # 리드 슬로건
    lead_font = font(FONT_R, 36)
    lead = "도착할 때 막히면 짜증 나니까"
    d.text((W / 2, 262), lead, font=lead_font, fill=(66, 89, 106, 255), anchor="mm")

    # 메인 슬로건 — 한 줄, '3초 컷'만 민트 강조
    main_font = font(FONT_B, 62)
    seg1 = "공연·핫플 갈 때, 주차장 뺑뺑이 "
    seg2 = "3초 컷"
    w1 = d.textlength(seg1, font=main_font)
    w2 = d.textlength(seg2, font=main_font)
    total = w1 + w2
    x0 = (W - total) / 2
    y_main = 350
    # 강조 알약(3초 컷) 뒤에 아주 옅은 민트
    pad_x, pad_y = 16, 12
    d.rounded_rectangle((x0 + w1 - pad_x, y_main - main_font.size / 2 - pad_y,
                         x0 + total + pad_x, y_main + main_font.size / 2 + pad_y + 4),
                        radius=24, fill=(213, 247, 242, 235))
    d.text((x0, y_main), seg1, font=main_font, fill=(13, 27, 42, 255), anchor="lm")
    d.text((x0 + w1, y_main), seg2, font=main_font, fill=(6, 145, 133, 255), anchor="lm")

    # 하단 안전 여백 장식 — 글자 없이 가는 길 모양 라인 하나 (하단 70px 이상 비움)
    line_y = 482
    d.rounded_rectangle((W / 2 - 190, line_y, W / 2 + 190, line_y + 4), radius=2, fill=(15, 181, 166, 70))
    d.ellipse((W / 2 - 9, line_y - 7, W / 2 + 9, line_y + 11), fill=(15, 181, 166, 255))

    # RGBA → RGB 저장
    img.convert("RGB").save(OUT, "PNG", optimize=True)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    main()

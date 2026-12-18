#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
# ============================================================
# 小红书图文卡片 PNG 生成器
# 作者：宋忠利 | 许可：禁止商用 | 版本：v1.0.0
# ============================================================
"""
make_cards.py —— 小红书图文卡片 PNG 生成器（Pillow 版）

原 skill 的核心逻辑编译在 Linux .so 二进制里，Windows 无法运行。
本脚本参考原 skill 的 canvas-schemas.md 规格，用 Pillow 从零重写，
只依赖 Pillow，可在 Windows / macOS / Linux 直接运行。

卡片规格（3:4 竖版 1080×1440）：
  - 养生类（yangsheng）：内容页草绿背景 #3EC254，主标题白色，小标题/正文黑色
  - 攻略类（gonglue）：内容页白色背景，主标题黑色，小标题/正文黑色，不加 emoji
  - 每篇笔记生成 1 张封面 + N 张内容页

用法示例：
  # 1) 生成养生类封面（标题 + 副标题）
  python make_cards.py cover --style yangsheng --title "处暑养生食谱" --subtitle "一周吃什么" --out ./cards/

  # 2) 生成攻略类内容页（第 1 页，3 条要点）
  python make_cards.py content --style gonglue --page 1 --title "租房避坑" \
      --items '[["1、押金","签约前看清押金退还条件"],["2、水电","问清民用还是商用"],["3、维修","家具损坏谁修写进合同"]]' \
      --out ./cards/

  # 3) 养生类内容页（第 2 页，3 条要点）
  python make_cards.py content --style yangsheng --page 2 --title "处暑养生" \
      --items '[["1、早睡","比夏天多睡半小时"],["2、少辛增酸","少吃辣多吃酸"],["3、秋冻","薄衣过渡不要立刻厚被"]]' \
      --out ./cards/

输出：out 目录下生成 card_cover.png / card_p1.png / card_p2.png ...

依赖：pip install Pillow>=10.0.0
"""

import argparse
import json
import os
import sys
import textwrap
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("错误：需要 Pillow 库。请先运行：pip install Pillow>=10.0.0", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# 卡片规格常量（1080×1440 画布）
# ---------------------------------------------------------------------------
CANVAS_W = 1080
CANVAS_H = 1440

# 配色
COLORS = {
    "yangsheng": {
        "bg_content": (62, 194, 84, 255),      # #3EC254 草绿
        "bg_cover": (255, 255, 255, 255),      # 白底
        "title_color": (255, 255, 255, 255),   # 内容页白字
        "title_color_cover": (62, 194, 84, 255),  # 封面绿字
        "subtitle_color_cover": (62, 194, 84, 255),
        "heading_color": (0, 0, 0, 255),       # 小标题黑
        "body_color": (0, 0, 0, 255),          # 正文黑
        "watermark": (99, 127, 31, 200),       # 底部水印
    },
    "gonglue": {
        "bg_content": (255, 255, 255, 255),    # 白底
        "bg_cover": (253, 244, 167, 255),      # #fdf4a7 浅黄
        "title_color": (0, 0, 0, 255),         # 内容页黑字
        "title_color_cover": (0, 0, 0, 255),   # 封面黑字
        "subtitle_color_cover": (0, 0, 0, 255),
        "heading_color": (0, 0, 0, 255),
        "body_color": (0, 0, 0, 255),
        "watermark": (120, 120, 120, 180),
    },
}

# 字号（px，1080×1440 画布下）
FONT_SIZES = {
    "cover_title": 110,    # 封面主标题
    "cover_subtitle": 52,  # 封面副标题
    "content_title": 72,    # 内容页主标题
    "heading": 40,          # 小标题
    "body": 28,             # 正文
    "watermark": 28,
}

# 边距
MARGIN_X = 80
MARGIN_TOP = 100
MARGIN_BOTTOM = 120


# ---------------------------------------------------------------------------
# 字体加载（带 fallback）
# ---------------------------------------------------------------------------
def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """尝试加载系统中文字体，按优先级 fallback。"""
    candidates = []
    if os.name == "nt":
        # Windows
        if bold:
            candidates = [
                r"C:\Windows\Fonts\msyhbd.ttc",   # 微软雅黑 Bold
                r"C:\Windows\Fonts\simhei.ttf",   # 黑体
                r"C:\Windows\Fonts\msyh.ttc",
            ]
        else:
            candidates = [
                r"C:\Windows\Fonts\msyh.ttc",    # 微软雅黑
                r"C:\Windows\Fonts\simhei.ttf",
                r"C:\Windows\Fonts\simsun.ttc",
            ]
    else:
        # macOS / Linux
        if bold:
            candidates = [
                "/System/Library/Fonts/PingFang.ttc",
                "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            ]
        else:
            candidates = [
                "/System/Library/Fonts/PingFang.ttc",
                "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            ]

    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    # 最后 fallback 到默认字体
    print(f"警告：未找到中文字体，使用默认字体（可能显示方块）", file=sys.stderr)
    return ImageFont.load_default()


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw) -> list:
    """按像素宽度自动换行，返回行列表。"""
    lines = []
    current = ""
    for ch in text:
        test = current + ch
        bbox = draw.textbbox((0, 0), test, font=font)
        w = bbox[2] - bbox[0]
        if w > max_width and current:
            lines.append(current)
            current = ch
        else:
            current = test
    if current:
        lines.append(current)
    return lines


def draw_watermark(draw, style: str, account: str = "@小红书"):
    """底部水印。"""
    font = load_font(FONT_SIZES["watermark"], bold=False)
    color = COLORS[style]["watermark"]
    bbox = draw.textbbox((0, 0), account, font=font)
    w = bbox[2] - bbox[0]
    x = (CANVAS_W - w) // 2
    y = CANVAS_H - 60
    draw.text((x, y), account, fill=color, font=font)


# ---------------------------------------------------------------------------
# 封面
# ---------------------------------------------------------------------------
def make_cover(style: str, title: str, subtitle: str, out_path: str,
               account: str = "@小红书"):
    """生成封面 PNG。"""
    colors = COLORS[style]
    bg = colors["bg_cover"]
    img = Image.new("RGB", (CANVAS_W, CANVAS_H), bg[:3])
    draw = ImageDraw.Draw(img)

    # 主标题：自动拆两行（养生前7字、攻略前8字）
    title_font = load_font(FONT_SIZES["cover_title"], bold=True)
    split_n = 7 if style == "yangsheng" else 8
    if len(title) > split_n:
        line1 = title[:split_n]
        line2 = title[split_n:]
    else:
        line1 = title
        line2 = ""

    title_color = colors["title_color_cover"]
    y = MARGIN_TOP + 80
    for line in [line1, line2]:
        if not line:
            continue
        bbox = draw.textbbox((0, 0), line, font=title_font)
        w = bbox[2] - bbox[0]
        x = (CANVAS_W - w) // 2
        draw.text((x, y), line, fill=title_color, font=title_font)
        y += FONT_SIZES["cover_title"] + 20

    # 副标题
    if subtitle:
        sub_font = load_font(FONT_SIZES["cover_subtitle"], bold=False)
        sub_color = colors["subtitle_color_cover"]
        y += 40
        # 副标题也按宽度换行
        max_w = CANVAS_W - 2 * MARGIN_X
        lines = wrap_text(f"（{subtitle}）", sub_font, max_w, draw)
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=sub_font)
            w = bbox[2] - bbox[0]
            x = (CANVAS_W - w) // 2
            draw.text((x, y), line, fill=sub_color, font=sub_font)
            y += FONT_SIZES["cover_subtitle"] + 10

    draw_watermark(draw, style, account)
    img.save(out_path, "PNG")
    print(f"✅ 封面已生成：{out_path}")


# ---------------------------------------------------------------------------
# 内容页
# ---------------------------------------------------------------------------
def make_content(style: str, page: int, title: str, items: list,
                 out_path: str, account: str = "@小红书"):
    """
    生成内容页 PNG。
    items: [[heading, body], ...]  每条 = [小标题, 正文]
    """
    colors = COLORS[style]
    bg = colors["bg_content"]
    img = Image.new("RGB", (CANVAS_W, CANVAS_H), bg[:3])
    draw = ImageDraw.Draw(img)

    # 内容页主标题
    title_font = load_font(FONT_SIZES["content_title"], bold=True)
    title_color = colors["title_color"]
    y = MARGIN_TOP
    # 标题按宽度换行
    max_w = CANVAS_W - 2 * MARGIN_X
    title_lines = wrap_text(title, title_font, max_w, draw)
    for line in title_lines:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        w = bbox[2] - bbox[0]
        x = (CANVAS_W - w) // 2
        draw.text((x, y), line, fill=title_color, font=title_font)
        y += FONT_SIZES["content_title"] + 15

    y += 40  # 标题与第一条要点间距

    # 要点
    heading_font = load_font(FONT_SIZES["heading"], bold=True)
    body_font = load_font(FONT_SIZES["body"], bold=False)
    heading_color = colors["heading_color"]
    body_color = colors["body_color"]

    available_h = CANVAS_H - MARGIN_TOP - MARGIN_BOTTOM - y
    n = len(items)
    slot_h = available_h // max(n, 1)

    for heading, body in items:
        # 小标题
        draw.text((MARGIN_X, y), heading, fill=heading_color, font=heading_font)
        y += FONT_SIZES["heading"] + 10

        # 正文（自动换行）
        body_lines = wrap_text(body, body_font, max_w - 20, draw)
        for line in body_lines:
            draw.text((MARGIN_X + 10, y), line, fill=body_color, font=body_font)
            y += FONT_SIZES["body"] + 8

        y += slot_h - (FONT_SIZES["heading"] + 10 + len(body_lines) * (FONT_SIZES["body"] + 8))

    draw_watermark(draw, style, account)
    img.save(out_path, "PNG")
    print(f"✅ 内容页第{page}页已生成：{out_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="小红书图文卡片 PNG 生成器（Pillow 重写版）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：python make_cards.py cover --style yangsheng --title 处暑养生食谱 --out ./cards/",
    )
    sub = ap.add_subparsers(dest="command", required=True)

    # cover
    p_cover = sub.add_parser("cover", help="生成封面")
    p_cover.add_argument("--style", choices=["yangsheng", "gonglue"], required=True)
    p_cover.add_argument("--title", required=True, help="主标题")
    p_cover.add_argument("--subtitle", default="", help="副标题")
    p_cover.add_argument("--out", required=True, help="输出目录")
    p_cover.add_argument("--account", default="@小红书", help="底部水印账号名")

    # content
    p_content = sub.add_parser("content", help="生成内容页")
    p_content.add_argument("--style", choices=["yangsheng", "gonglue"], required=True)
    p_content.add_argument("--page", type=int, required=True, help="页码")
    p_content.add_argument("--title", required=True, help="本页标题")
    p_content.add_argument("--items", required=True,
                           help='JSON 数组：[["小标题","正文"], ...]')
    p_content.add_argument("--out", required=True, help="输出目录")
    p_content.add_argument("--account", default="@小红书", help="底部水印账号名")

    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.command == "cover":
        out_path = out_dir / "card_cover.png"
        make_cover(args.style, args.title, args.subtitle, str(out_path), args.account)
    elif args.command == "content":
        try:
            items = json.loads(args.items)
        except json.JSONDecodeError as e:
            print(f"错误：--items JSON 解析失败：{e}", file=sys.stderr)
            sys.exit(1)
        out_path = out_dir / f"card_p{args.page}.png"
        make_content(args.style, args.page, args.title, items, str(out_path), args.account)


if __name__ == "__main__":
    main()

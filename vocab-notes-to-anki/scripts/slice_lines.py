#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按墨迹行带切分手写笔记照片，输出放大后的行图，便于逐行核对。

整页一眼扫过去最容易错在连笔（r/n、c/e、m/rn）。切成单行放大 3~5 倍再读，
准确率明显高于整页识别。

用法：
    python slice_lines.py page1.jpg --outdir crops --scale 3
    python slice_lines.py page1.jpg --rotate 90 --group 3

依赖：pip install pillow
"""
import argparse
import os
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("需要 Pillow：pip install pillow")


def ink_profile(img, thr):
    """返回每行「墨迹占比」列表（0~255，越大越黑）。"""
    g = img.convert("L")
    w, h = g.size
    bw = g.point(lambda v: 255 if v < thr else 0, mode="L")
    # 压成 1 像素宽，每行的值正比于该行暗像素比例
    col = bw.resize((1, h), Image.BOX)
    try:  # Pillow 12+ 用 get_flattened_data，旧版用 getdata
        return list(col.get_flattened_data())
    except AttributeError:
        return list(col.getdata())


def find_bands(prof, min_ratio, min_height, gap):
    """把连续墨迹行合并成行带。"""
    rows = [v > min_ratio for v in prof]
    bands, start = [], None
    for y, on in enumerate(rows):
        if on and start is None:
            start = y
        elif not on and start is not None:
            bands.append([start, y])
            start = None
    if start is not None:
        bands.append([start, len(rows)])

    # 合并被笔锋断开的小间隙
    merged = []
    for b in bands:
        if merged and b[0] - merged[-1][1] <= gap:
            merged[-1][1] = b[1]
        else:
            merged.append(b)
    return [b for b in merged if b[1] - b[0] >= min_height]


def main():
    ap = argparse.ArgumentParser(description="切分手写笔记照片的行")
    ap.add_argument("image")
    ap.add_argument("--outdir", default="crops")
    ap.add_argument("--scale", type=float, default=3.0, help="放大倍数，默认 3")
    ap.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270])
    ap.add_argument("--threshold", type=int, default=110, help="二值化阈值，默认 110")
    ap.add_argument("--min-ratio", type=float, default=0.02, help="判定为墨迹行的最小暗像素占比")
    ap.add_argument("--min-height", type=int, default=10, help="最小行高，过滤噪点")
    ap.add_argument("--gap", type=int, default=6, help="行内断裂的最大间隙像素")
    ap.add_argument("--pad", type=int, default=8, help="上下留白")
    ap.add_argument("--group", type=int, default=1, help="每次合并几行输出一张图，默认 1 行")
    args = ap.parse_args()

    img = Image.open(args.image)
    if args.rotate:
        img = img.rotate(-args.rotate, expand=True)
    w, h = img.size
    print("图片尺寸: %dx%d  旋转: %d" % (w, h, args.rotate))

    prof = ink_profile(img, args.threshold)
    bands = find_bands(prof, args.min_ratio * 255, args.min_height, args.gap)
    print("检测到行带: %d" % len(bands))

    os.makedirs(args.outdir, exist_ok=True)
    step = max(1, args.group)
    for i in range(0, len(bands), step):
        chunk = bands[i:i + step]
        y0 = max(0, chunk[0][0] - args.pad)
        y1 = min(h, chunk[-1][1] + args.pad)
        crop = img.crop((0, y0, w, y1))
        crop = crop.resize(
            (int(crop.width * args.scale), int(crop.height * args.scale)),
            Image.LANCZOS,
        )
        name = os.path.join(args.outdir, "L%02d_%02d.png" % (i + 1, i + len(chunk)))
        crop.save(name)
        print("  %s  y=%d..%d  %dx%d" % (name, y0, y1, crop.width, crop.height))

    print("\n下一步：逐张读图转录。行带数应等于实际书写行数，"
          "若明显偏多/偏少，调整 --min-ratio 或 --threshold。")


if __name__ == "__main__":
    main()

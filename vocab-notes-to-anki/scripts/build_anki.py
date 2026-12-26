#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 4 列词表编译成可直接导入 Anki 的 TSV，并做完整性校验。

源文件：制表符分隔，4 列 —— 单词 / 释义 / 例句 / 例句翻译
        表头可有可无（自动识别），字段内不得含制表符或换行。

输出：
    --cols 2  单词 / 背面（释义<br><br>例句<br>翻译）  ← 默认，配合「问答题」模板零配置导入
    --cols 4  单词 / 释义 / 例句 / 例句翻译            ← 需自建 4 字段笔记类型

顺序：默认保持源表顺序（= 原照片的页序 / 行序 / 行内从左到右），不按字母序重排；
      仅显式 --sort 才按字母序输出，且需用户明确要求。

用法：
    python build_anki.py source.tsv --out anki_vocab.tsv
    python build_anki.py source.tsv --out out.tsv --cols 4 --sort
    python build_anki.py source.tsv --check-only
"""
import argparse
import io
import os
import sys

HEADERS = {"单词", "word", "front", "正面", "释义", "meaning", "back", "背面"}


def read_source(path):
    with io.open(path, encoding="utf-8-sig") as f:
        raw = [ln.rstrip("\r\n") for ln in f if ln.strip()]
    rows, dropped_header = [], False
    for i, ln in enumerate(raw):
        cells = [c.strip() for c in ln.split("\t")]
        if i == 0 and cells and cells[0].lower() in HEADERS:
            dropped_header = True
            continue
        rows.append(cells)
    return rows, dropped_header


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    ap = argparse.ArgumentParser(description="编译 Anki 导入用 TSV")
    ap.add_argument("source")
    ap.add_argument("--out", help="输出文件；--check-only 时可省")
    ap.add_argument("--cols", type=int, default=2, choices=[2, 4])
    ap.add_argument("--sort", action="store_true", help="按字母序重排（默认保持源表顺序 = 原照片顺序；仅用户明确要求时使用）")
    ap.add_argument("--max-words", type=int, default=15, help="例句词数上限告警阈值")
    ap.add_argument("--allow-dup", action="store_true", help="原稿确有重复词条时（如同一词出现在不同页），把重复从错误降为提示，保留全部条目与顺序")
    ap.add_argument("--warn-single-sense", action="store_true", help="对释义只有 1 个义项（不含「；」）的词条给出提示，提醒确认是否漏补常用义项")
    ap.add_argument("--check-only", action="store_true", help="只校验，不写文件")
    args = ap.parse_args()

    rows, has_header = read_source(args.source)
    errors, warns = [], []

    seen = {}
    clean = []
    for n, cells in enumerate(rows, start=2 if has_header else 1):
        if len(cells) < 4:
            errors.append("第 %d 行只有 %d 列，需要 4 列：%s" % (n, len(cells), cells[0][:30]))
            continue
        w, d, ex, tr = cells[0], cells[1], cells[2], cells[3]
        if not w:
            errors.append("第 %d 行单词为空" % n)
            continue
        for label, val in (("释义", d), ("例句", ex), ("翻译", tr)):
            if not val:
                warns.append("第 %d 行「%s」的%s为空" % (n, w, label))
        key = w.lower()
        if key in seen:
            msg = "重复词条：%s（第 %d 行与第 %d 行）" % (w, seen[key], n)
            (warns if args.allow_dup else errors).append(msg + ("；原稿重复，已保留" if args.allow_dup else ""))
        seen[key] = n
        if args.warn_single_sense and "；" not in d and ";" not in d:
            warns.append("第 %d 行「%s」释义只有 1 个义项，确认是否漏补常用义：%s" % (n, w, d))
        if len(ex.split()) > args.max_words:
            warns.append("第 %d 行「%s」例句 %d 词，超过 %d 词上限" % (n, w, len(ex.split()), args.max_words))
        clean.append((w, d, ex, tr))

    print("源文件: %s" % os.path.basename(args.source))
    print("表头: %s" % ("已识别并跳过" if has_header else "无"))
    print("有效词条: %d" % len(clean))

    if args.sort:
        clean.sort(key=lambda r: r[0].lower().replace("-", ""))

    if errors:
        print("\n[错误] %d 项" % len(errors))
        for e in errors:
            print("  - " + e)
    if warns:
        print("\n[提示] %d 项" % len(warns))
        for w_ in warns:
            print("  - " + w_)
    if not errors and not warns:
        print("校验通过，未发现问题。")

    if errors:
        sys.exit(1)
    if args.check_only:
        return
    if not args.out:
        sys.exit("缺少 --out")

    lines = []
    if args.cols == 2:
        lines.append("单词\t背面")
        for w, d, ex, tr in clean:
            back = "%s<br><br>%s<br>%s" % (esc(d), esc(ex), esc(tr))
            lines.append("%s\t%s" % (esc(w), back))
    else:
        lines.append("单词\t释义\t例句\t例句翻译")
        for w, d, ex, tr in clean:
            lines.append("\t".join(esc(x) for x in (w, d, ex, tr)))

    with io.open(args.out, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")

    print("\n已写入 %s（%d 列，%d 条）" % (args.out, args.cols, len(clean)))
    print("导入 Anki 时：制表符分隔 / 勾选「第一行为字段名」"
          + (" / 必须开启「允许在字段中使用 HTML」" if args.cols == 2 else ""))


if __name__ == "__main__":
    main()

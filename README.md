# anki-vocab-from-photos

把**手写单词笔记的照片**变成**可直接导入 Anki 的背诵文件**。

> Turn photos of handwritten vocabulary notes into Anki-ready TSV decks — with Chinese definitions, one example sentence and its translation per entry.

不是 OCR 工具的替代品，而是 OCR 之后的**校验层**。手写体里 `rule out` 会写成 `role out`、`conserve` 会写成 `can serve`、`dam` 会写成 `damn`——直接转录等于把错误做成卡片，背得越熟错得越牢。

## 它做什么

```
手写照片  →  逐行切图核对  →  转录  →  计数  →  交叉校验  →  配例句  →  Anki TSV
                    ↑ 这一步决定了准确率
```

以一次真实使用为例：两页笔记、26 行、126 个词条。

- 查出 1 处初稿实质错误（`damn` 应为 `dam`，词尾是句点不是 n）
- 订正 5 处原稿笔误（`acchor`→`anchor`、`adenda`→`agenda`、`bctray`→`betray`、`chegue`→`cheque`、`highrise`→`high-rise`）
- 补全 126 条例句 + 翻译（每条 ≤15 词）
- 输出 2 列 TSV，配合现成「问答题」模板零配置导入

## 安装

克隆到 skills 目录即可（WorkBuddy / Claude 均适用）：

```bash
git clone https://github.com/play1216/anki-vocab-from-photos.git
cp -r anki-vocab-from-photos/vocab-notes-to-anki ~/.workbuddy-ai/skills/
```

Windows PowerShell：

```powershell
git clone https://github.com/play1216/anki-vocab-from-photos.git
Copy-Item -Recurse anki-vocab-from-photos\vocab-notes-to-anki "$env:USERPROFILE\.workbuddy-ai\skills\"
```

## 用法

直接把照片发过去说「把这个做成 anki」即可。也可以只用脚本：

```bash
pip install pillow

# 1. 按行切图，逐张核对（整页扫一眼最容易错在连笔）
python scripts/slice_lines.py page1.jpg --outdir crops --scale 3

# 2. 把 4 列源表编译成 Anki 文件
python scripts/build_anki.py source.tsv --out anki_vocab.tsv --cols 2
```

`source.tsv` 是制表符分隔的 4 列：`单词 / 释义 / 例句 / 例句翻译`（表头可有可无，见 `examples/sample_entries.tsv`）。

脚本会自动校验：重复词条、字段内制表符、缺失单元格、例句超长，并转义 HTML 特殊字符后再插入 `<br>`。

## 两个关键细节

**1. 2 列版必须开启「允许在字段中使用 HTML」**

否则 `<br>` 会原样显示成乱码。这是导入失败的最高频原因。

**2. 牌组要手动选已有的**

导入对话框里牌组默认是「系统默认」，不改会新建一个牌组，卡片事后找不到。

完整的导入设置与排错见 [`references/anki-import.md`](vocab-notes-to-anki/references/anki-import.md)。

## 输出格式

| 版本 | 字段 | 适用 |
|---|---|---|
| **2 列（默认）** | `单词` / `背面`＝`释义<br><br>例句<br>翻译` | 现成「问答题」模板，零配置 |
| 4 列 | `单词` / `释义` / `例句` / `例句翻译` | 需自建 4 字段笔记类型 |

**顺序**：默认严格保持原照片顺序 —— 页序 → 每页行序 → 行内从左到右，不按字母序重排。`build_anki.py` 默认保序，只有显式传 `--sort` 才按字母序输出。卡片释义默认完整涵盖手写笔记里的中文释义（多义项一条不漏），不精确处用「XX（笔记）；本义：YY」补充而非替换。

**释义必须补齐常用义项**：笔记释义即使完全正确，也不能只写笔记义 —— 笔记义排第一，后面用「；」接该词的其他常用义项（如 `sensible 合理的` → `合理的；明智的；意识到的`）。只写一个义项的词条要确认它是单义词。可用 `build_anki.py --warn-single-sense` 列出单义项词条逐个复核。

## 仓库结构

```
anki-vocab-from-photos/
├── vocab-notes-to-anki/        ← 技能本体，复制这个目录到 skills/
│   ├── SKILL.md                ← 六步工作流 + 手写易混字表
│   ├── scripts/
│   │   ├── slice_lines.py      ← 按墨迹行带切图放大
│   │   └── build_anki.py       ← 编译 TSV + 校验
│   └── references/
│       └── anki-import.md      ← 导入设置与常见坑
└── examples/
    └── sample_entries.tsv      ← 10 条 4 列示例
```

## 适用与不适用

- ✅ 横格纸上的英文单词表、1~4 词一行、多张照片对应多页
- ✅ 已有初稿（Excel/TSV）需要核对释义、补例句
- ❌ 印刷体书页扫描（直接 OCR 更省事）
- ❌ 图片质量差到无法辨认的行——这类会标 `(?)` 交回给你确认，脚本不会替你猜

## License

MIT

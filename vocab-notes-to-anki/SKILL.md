---
name: vocab-notes-to-anki
description: Convert photos of handwritten vocabulary notes (English word lists on lined paper) into Anki-importable TSV files, with Chinese definitions, one example sentence and its translation per entry. Use when the user uploads photos of a handwritten word list, says "图片转 anki", "把这些单词做成卡片", "整理成背诵文件", or asks to turn a vocabulary notebook into Anki cards.
agent_created: true
---

# 词汇笔记照片 → Anki

把「手写单词笔记的照片」变成「可直接导入 Anki 的 TSV」。核心不是 OCR，是**校验**：手写体的拼写和释义错误很多，直接转录等于把错误做成卡片，背得越熟错得越牢。

## 何时使用

- 用户发来手写单词表照片（横格纸、1~4 词一行），要求做成背诵材料
- 用户已有初稿（TSV/Excel/表格）要求核对或补例句
- 用户要求从已有牌组里删掉/修改某些词条后重新出文件

## 六步流程

### 第 0 步：确认输入

- 照片常常是**旋转的**（手机竖拍横格纸）。先判断朝向，必要时 `--rotate 90`，不要对着歪图硬读。
- 一页通常多行，每行 1~4 个词条。多张照片默认「一张 = 一页」，按文件名顺序定页码。
- 问清目标：只要单词+释义，还是要例句？要不要分页拆文件？**不确定时按 2 列版（含例句）出**，这是最常用的。

### 第 1 步：识别转录

**不要整页一眼扫完就写。** 用手写体识别最稳的做法是按行切图放大：

```bash
python scripts/slice_lines.py page1.jpg --outdir crops --scale 3
```

脚本按墨迹行带切分（检测暗像素行），输出 `crops/L01.png …`，逐张读图核对。这一步比整页 OCR 可靠得多，尤其是 `r/n`、`c/e`、`m/rn` 这类连笔。

输出逐页 Markdown 表格（单词 | 释义），页间用标题分隔。字迹实在不清的标 `(?)`，**不要编造**，最后统一请用户对照原稿确认。

手写体高频易混（都是实际踩过的）：

| 原稿写法 | 实际单词 | 判据 |
|---|---|---|
| acchor | anchor | n 写成 c，多一个 c |
| adenda | agenda | g 掉了下伸笔画 |
| bctray | betray | e 写成 c |
| chegue | cheque | q 的下伸笔画像 g |
| cloer | closer | 漏 s；词尾是 r 不是 t，所以不是 closet |
| dam / damn | 看词尾 | 句点在基线上 → dam；多一个驼峰 → damn |
| highrise | high-rise | 连写 |
| role out | rule out | 释义是「排除」必是 rule |
| can serve | conserve | 释义是「保护/保存」 |
| orally / oral | 看词尾 | -ly 是副词 |
| sweuar | swear | 连笔 r 像 uar |

**判定原则**：拼写与释义对不上时，以中文反推英文（释义「排除」→ rule out）。仍无法判定的，列进「待用户确认」表，不替用户拍板。

### 第 2 步：计数

逐页报数并给总数，**用代码累加，不要手算**：

```python
sum(len(line.split()) for line in page_lines)
```

用户可能拿别的 OCR 工具的结果来质疑。此时逐条比对两份清单，明确指出多报/漏报的具体词，而不是只说「我这边是对的」。

### 第 3 步：交叉校验（核心增值步骤，不可省略）

对每条检查三类问题：

1. **拼写错误**：中文释义对应的正确英文 ≠ 笔记拼写
2. **释义错误/不精确**：英文真实义项 ≠ 笔记中文。典型：`dismiss` 不是「否认」而是「驳回/不予理会」；`guarantee` 不是「一定会发生的」而是「保证」；`shut down` 不是「赶走」而是「关闭」；`settle` 不是「降临」而是「定居/解决」；`hatred` 不是「招致」而是「仇恨」；`level` 的「清醒的」几乎必是「水平的」误读
3. **双方存疑**：字迹 ambiguous 且无法靠语义判定 → 列为「需查原稿」

报告用表格给，分「必须改」「已订正笔误」「待你确认」三块，别混成一段话。

### 第 4 步：生成背诵内容

每个词条配**一个简短例句**（高中可理解、≤15 词）+ 汉语翻译。

- 释义用校验后的修正版；多义词优先保留笔记里记录的那个义项，可再补一个常见义项
- 例句避免生词堆叠，优先高考高频语境（校园、家庭、环保、科技、人际）
- 例句里尽量让目标词的典型搭配出现（`accuse sb of`、`cater for`、`be inferior to`），背句子顺带记搭配

### 第 5 步：输出 Anki 文件

两种格式，**默认 2 列**：

| 版本 | 字段 | 适用 |
|---|---|---|
| 2 列（推荐） | `单词` / `背面`，背面 = `释义<br><br>例句<br>翻译` | 配合现成「问答题」模板，零配置导入 |
| 4 列 | `单词` / `释义` / `例句` / `例句翻译` | 需自建 4 字段笔记类型 |

用脚本生成，别手写文件（手写必出制表符错位）：

```bash
python scripts/build_anki.py source.tsv --out anki_vocab.tsv --cols 2
```

源文件是 4 列 TSV（`单词 释义 例句 例句翻译`，可带表头），脚本会做校验：重复词条、字段内制表符/换行、缺失单元格、例句超长，并自动转义 HTML 特殊字符后再插入 `<br>`。

详细导入设置见 `references/anki-import.md`。

### 第 6 步：迭代操作

- **删减子集**：用户补拍某页局部清晰图、要求删掉该部分时，先列出该图覆盖的词条范围（从 X 到 Y，共 N 条）请用户确认边界，再从总表删除并输出剩余文件，命名体现剩余条数（`anki_vocab_105.tsv`）。一页可能只有部分被新图覆盖，边界要说清楚。
- **修订重导**：只改个别词条时直接改数据重新输出同结构文件，提醒导入时「现有笔记」选**更新**。
- **换词**：用户否掉某个判定时，只改那一条，其余一字不动，并明确告知改了什么、没动什么。

## 输出风格

- 中文回复；校验报告用表格；给文件时附导入步骤
- 不暴露 skill 文件路径细节，除非用户问「工作流存在哪」
- 用户要结构化、直接的回答，厌恶营销腔和 AI 味
- 交付前自己逐条核一遍再发，别等用户挑错

## 环境注意

- 图片处理需要 Pillow：`pip install pillow`（切行脚本依赖）
- 代码工具的变量在会话内持久但可能被重置，重新生成文件时若 `NameError` 需重建数据

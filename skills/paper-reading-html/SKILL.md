---
name: paper-reading-html
description: 深度学术论文阅读与分析助手（HTML 输出版）。用于阅读和分析学术论文PDF文件，生成交互式HTML格式的结构化论文笔记。相比 paper-reading（Markdown输出），此技能支持图片嵌入、KaTeX公式渲染、可折叠章节、图片灯箱、标签导航、目录侧边栏等交互功能，以由浅入深的方式组织内容。当用户提供论文PDF路径并请求"读论文"、"分析论文"、"总结论文"、"阅读这篇论文"等任务，且需要HTML输出时触发此技能。
---

# 论文阅读分析技能（HTML 输出）

本技能用于深度阅读和分析学术论文，生成交互式 HTML 格式的结构化阅读笔记。

## 使用流程

### 1. 输入验证
- 检查用户是否提供了论文PDF文件路径
- 如果未提供，明确要求用户提供PDF路径后再进行分析

### 2. 读取论文内容

#### 2.1 提取文本（使用 pypdf）

首先确保 `pypdf` 已安装：`pip3 install pypdf`

```python
from pypdf import PdfReader

reader = PdfReader("论文路径.pdf")
for i, page in enumerate(reader.pages):
    text = page.extract_text()
    print(f'\n=== PAGE {i+1} ===\n{text}')
```

如果 `pypdf` 提取效果不佳（如排版混乱），可回退使用 `pdfplumber`：

```python
import pdfplumber

with pdfplumber.open("论文路径.pdf") as pdf:
    for i, page in enumerate(pdf.pages):
        text = page.extract_text()
        print(f'\n=== PAGE {i+1} ===\n{text}')
```

> **重要：** 必须逐页提取并保留页码标记，以便后续定位引用信息。特别关注：标题、摘要、引言、方法章节、实验章节。

#### 2.2 按需精准裁剪论文图表（禁止整页截图）

**禁止用 `pdftoppm` 或任何工具渲染/保存整页 PDF 到 `figures/`。** 整页截图浪费 HTML 版面（混入双栏正文和大片留白）且占用大量磁盘。使用内置脚本 `<skill_dir>/scripts/pdf_figures.py`（基于 PyMuPDF 按坐标直接从矢量 PDF 渲染局部区域），**只生成 HTML 中真正引用的 Figure/Table 局部图**。

先确认依赖（已装则跳过）：`python3 -c "import fitz, PIL"`，缺失时 `pip3 install pymupdf pillow`。

**工作流程：**

1. **列出候选图表及自动推断的裁剪框**（`bbox` 为 PDF points 坐标，左上角原点，页码 1-based）：
   ```bash
   SKILL_DIR="<本技能所在目录>"
   SCRIPT="$SKILL_DIR/scripts/pdf_figures.py"
   python3 "$SCRIPT" "<论文.pdf>" list --pages 1-12
   ```
2. **核对不确定的裁剪框**（多子图、纯矢量文字图、相邻图表间距近时）：仅在临时目录（如 `$COMMANDCODE_SCRATCHPAD` 或 `/tmp`，**绝不放进 `figures/`**）生成带坐标网格和候选红框的单页预览，用视觉工具查看并微调坐标，用完删除：
   ```bash
   python3 "$SCRIPT" "<论文.pdf>" preview --page 4 --bbox "48,76,300,220" --out /tmp/p4-grid.png
   ```
3. **按 caption 或精确坐标批量裁剪**（默认 200 DPI、WebP quality=88，单图通常仅 10–60KB）：
   - `--caption "Figure 1"`：按图表编号自动定位（可重复传入多个）
   - `--box "页码:x0,y0,x1,y1:名称"`：按精确坐标裁剪页面任意局部区域（可重复传入，支持自定义名称）
   - 默认把 caption 一并裁入便于读者对照编号；不需要时加 `--no-caption`

   ```bash
   PAPER="论文名-kebab-case"
   python3 "$SCRIPT" "<论文.pdf>" crop \
     --caption "Figure 1" --caption "Figure 2" \
     --box "8:310,70,545,205:fig-3-right" \
     --out-dir "<output_dir>/figures" --prefix "$PAPER"
   ```
   命令输出 JSON 列表，其中 `file` 字段即为 HTML 中应引用的相对路径。若需无损位图可加 `--format png`。

4. **（可选）完全无外部图片目录模式**：在 `crop` 时加 `--data-uri`（可同时指定 `--manifest /tmp/figs.json`，不指定则写到 `<out-dir>/data_uris.json`）。脚本把 base64 写入 manifest 而不打印到 stdout（避免撑爆上下文），stdout 只返回每项的 `placeholder`（如 `{{data_uri:figure-1}}`）。生成 HTML 时先用 `{{data_uri:...}}` 作 `<img src>` 占位符，最后用一段 Python 读取 manifest 替换占位符并删除临时 manifest 和空目录，实现单文件彻底自包含：
   ```python
   import json, pathlib
   m = json.loads(pathlib.Path("/tmp/figs.json").read_text())
   p = pathlib.Path("笔记.html")
   html = p.read_text(encoding="utf-8")
   for item in m:
       html = html.replace(item["placeholder"], item["data_uri"])
   p.write_text(html, encoding="utf-8")
   ```

> **嵌入 HTML 建议格式：** 使用模板中的 `.paper-figure` 结构，并在 `figcaption` 注明原始页码方便回溯，例如 `<figure class="paper-figure"><img src="figures/{PAPER}-figure-1.webp" alt="Figure 1"><figcaption>Figure 1（原文第 3 页）：...简短说明</figcaption></figure>`。图片必须在 HTML 中显著位置嵌入关键 Figure/Table，不可省略，但也只保存被嵌入的那些局部图。

### 3. 生成 HTML 输出

> **核心要求：** 生成的 HTML 必须参考 `assets/template.html` 的完整结构和交互代码，将所有 CSS、JS 内联到单个文件中。只有 KaTeX 通过 CDN 加载。

#### 3.1 HTML 结构（由浅入深，六层递进）

所有内容包裹在以下结构中：

```html
<main class="paper-reader">
  <!-- 顶部标题区 -->
  <header class="paper-header">...</header>
  
  <!-- 侧边栏目录 -->
  <nav class="toc-sidebar" id="toc">...</nav>
  
  <!-- 手机端目录按钮 -->
  <button class="toc-toggle" id="tocToggle">☰</button>
  
  <!-- 主体内容 -->
  <div class="content">
    <section id="tldr">     <!-- 1. TL;DR 默认展开 --> </section>
    <section id="overview"> <!-- 2. 论文概览 --> </section>
    <section id="method">   <!-- 3. 方法详解 --> </section>
    <section id="experiments"> <!-- 4. 实验分析 --> </section>
    <section id="insights"> <!-- 5. 核心启示 --> </section>
    <section id="original"> <!-- 6. 原始摘要与元数据 --> </section>
  </div>
  
  <!-- 图片灯箱 -->
  <div class="lightbox" id="lightbox">...</div>
  
  <!-- 回到顶部 -->
  <button class="back-to-top" id="backToTop">↑</button>
</main>
```

#### 3.2 各章节内容要求

**0️⃣ TL;DR（默认展开，全宽高亮区域）**
- 一句话核心思想（≤20 字，大字号）
- 3 个要点速览（图标 + 简短文字）
- 论文标签（如：LLM、Recommendation、Generative Pretraining）

**1️⃣ 论文概览** 
- 作者提出的核心问题
- 现有方法的痛点
- 本文的解决方案（1-2段）
- 关键贡献列表（编号列表）
- 如有相关图片，嵌入 Figure 1
- 尽量控制在 1500 字以内

**2️⃣ 方法详解（重点章节）**
- 使用 Tab 切换组织内容：
  - **总览（Pipeline）**：输入→处理→输出的步骤描述，可用 HTML 流程图
  - **架构（Architecture）**：模块拆解，数据流说明
  - **公式（Formulas）**：关键公式用 KaTeX 渲染，附带通俗解释
- 每个子节如有对应图片，嵌入相关 Figure/Table
- 公式示例：`$$ \mathcal{L} = -\sum \log P(y|x) $$`
- 每个子节尽量以讲清楚做法为基本要求，每个子节字数不超过 3000 字

**3️⃣ 实验分析**
- 实验设置：数据集、对比方法、评估指标
- 关键结果以 HTML 表格呈现
- 指出本文方法在哪些场景优势最明显
- 嵌入关键实验结果图（Figure/Table）
- 局限性分析

**4️⃣ 核心启示**
- 方法论可复用的技术（标签 Badge 样式）
- 实现注意事项（关键超参数、训练技巧）
- 可迁移性分析
- 一句话总结（Callout 样式高亮）

**5️⃣ 原始摘要与元数据**
- 英文摘要原文（blockquote 样式）
- 论文元数据（标题、作者、年份、出处）
- 关键词

#### 3.3 交互功能要求

HTML 中必须包含以下 JavaScript 交互：

1. **章节折叠/展开**：点击章节标题切换 `open` 状态（除 TL;DR）
2. **图片灯箱**：点击图片全屏查看，ESC 或点击背景关闭
3. **Tab 切换**：方法详解章节中的子标签切换
4. **目录导航**：侧边栏目录点击平滑滚动到对应章节
5. **滚动监听（Scroll Spy）**：滚动时高亮当前章节的目录项
6. **回到顶部按钮**：滚动超过一屏时显示
7. **目录按钮（移动端）**：小屏幕下切换侧边栏目录的显示

#### 3.4 样式要求

- **学术严谨风格**：白色背景、深色文字、蓝色链接强调色
- **字体**：系统字体栈（`system-ui, -apple-system, sans-serif`），标题可用衬线体 `Georgia, serif`
- **布局**：桌面端侧边栏（240px）+ 主体内容区，移动端侧边栏折叠为浮层
- **打印友好**：`@media print` 隐藏侧边栏、按钮、灯箱，展开所有折叠内容
- **响应式**：断点 `768px`，移动端侧边栏改为全宽折叠式
- **图片**：`max-width: 100%`，圆角边框，轻微阴影

### 4. 输出规范

#### 4.1 文件名与位置
- 文件名与论文标题相同（去除特殊字符），后缀为 `.html`
- 保存到论文 PDF 所在目录
- 示例：`2025-Scaling Transformers for Discriminative Recommendation via Generative Pretraining.html`

#### 4.2 图片资源
- 仅保存被 HTML 实际引用的局部裁剪图，位于同目录下的 `figures/` 子目录（或使用 `--data-uri` 完全内联，不建目录）
- HTML 中使用相对路径引用：`figures/{论文名-kebab-case}-figure-1.webp`
- 图片名称默认带论文名前缀和 Figure/Table 编号（如 `{PAPER}-figure-1.webp`），禁止保存整页截图

#### 4.3 HTML 要求
- **完全自包含**：所有 CSS 和 JS 内联在单个 HTML 文件中
- 仅 KaTeX 通过 CDN 加载，**必须使用非渲染阻塞方式**（`<link rel="preload">` + `onload` 回退），避免因 CDN 不可达导致页面白屏。参考 `assets/template.html` 中的实现。
- 同时添加 minimal KaTeX fallback 内联样式，确保极端情况下公式仍可阅读
- UTF-8 编码
- 兼容主流浏览器（Chrome, Safari, Firefox, Edge）

#### 4.4 语言风格
- 全中文输出（除原始摘要保留英文）
- 专业、严谨、逻辑清晰
- 避免过度意译，保留技术准确性

### 5. 注意事项

1. **信息来源**：仅基于用户提供的论文内容，不得臆测
2. **关注重点**：Methodology > 实验 > 应用
3. **目标读者**：假设用户不会再阅读全文，只依赖你的分析理解论文
4. **复现级别**：方法设计部分必须详细到可以复现的程度
5. **批判性思维**：既要总结优点，也要分析局限性和潜在问题
6. **HTML 生成**：**必须参考 `assets/template.html` 的完整结构来生成**，确保所有 CSS/JS 交互代码完整可用
7. **图片处理**：必须使用 `scripts/pdf_figures.py` 只裁剪并保存 HTML 实际引用的图表局部区域（默认 200 DPI WebP，命名 `{论文名-kebab-case}-figure-X.webp`），通过 `figures/{论文名-kebab-case}-figure-X.webp` 相对路径或 `--data-uri` 内联引用。自动裁剪框不准时用 `preview` 在临时目录核对坐标并用 `--box` 精确指定。严禁整页渲染保存，严禁把预览网格图留在 `figures/` 中
8. **KaTeX 公式**：所有数学公式必须使用 KaTeX 语法（`$...$` / `$$...$$`），不要使用纯文本或 Unicode 替代

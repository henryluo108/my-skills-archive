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

#### 2.2 提取论文中的图片

优先使用 `pdfimages`（poppler-utils 自带，速度最快、保留原始质量）：

```bash
# 确保输出目录存在
mkdir -p "<output_dir>/figures"

# 提取所有嵌入图片
pdfimages -all -png "<论文路径.pdf>" "<output_dir>/figures/img"
# 生成文件：img-000.png, img-001.png, ...

# 同时列出图片信息（含尺寸、类型）
pdfimages -list "<论文路径.pdf>"
```

如果 `pdfimages` 不可用，回退方案：使用 `pdftoppm` 渲染页面为图片，然后使用 PyMuPDF 按标题文本自动裁剪图表区域：

```python
import fitz  # PyMuPDF
import os, re

doc = fitz.open("论文路径.pdf")
output_dir = "<output_dir>/figures"
os.makedirs(output_dir, exist_ok=True)

for page_num in range(len(doc)):
    page = doc[page_num]
    text = page.get_text()
    
    # 搜索 Figure/Table 标题
    for match in re.finditer(r'(Figure|Fig\.|Table)\s*(\d+)[\s:：.\-]*(.+?)(?=\n|$)', text, re.IGNORECASE):
        fig_type = match.group(1)
        fig_num = match.group(2)
        caption = match.group(3).strip()
        
        # 定位标题在页面上的位置
        search_results = page.search_for(match.group(0))
        if not search_results:
            continue
        
        caption_rect = search_results[0]
        
        # 向上扩展裁剪区域（图表通常在标题上方）
        crop_height = 500 if fig_type.lower().startswith('fig') else 350
        y0 = max(0, caption_rect.y0 - crop_height)
        y1 = caption_rect.y1 + 20
        x0 = max(0, caption_rect.x0 - 20)
        x1 = min(page.rect.width, caption_rect.x1 + 20)
        
        clip = fitz.Rect(x0, y0, x1, y1)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=clip)
        
        filename = f"{'fig' if 'fig' in fig_type.lower() else 'tbl'}{fig_num}.png"
        pix.save(os.path.join(output_dir, filename))
```

**第三步回退方案（pdftoppm 渲染整页）：**
```bash
# 逐页渲染为PNG
pdftoppm -r 200 -png "<论文路径.pdf>" "<output_dir>/figures/page"
# 生成文件：page-1.png, page-2.png, ...
```

> **重要：** 所有图片必须保存到与输出 HTML 同目录的 `figures/` 子目录下。HTML 中使用相对路径 `figures/xxx.png` 引用。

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

**2️⃣ 方法详解（重点章节）**
- 使用 Tab 切换组织内容：
  - **总览（Pipeline）**：输入→处理→输出的步骤描述，可用 HTML 流程图
  - **架构（Architecture）**：模块拆解，数据流说明
  - **公式（Formulas）**：关键公式用 KaTeX 渲染，附带通俗解释
- 每个子节如有对应图片，嵌入相关 Figure/Table
- 公式示例：`$$ \mathcal{L} = -\sum \log P(y|x) $$`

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
- 论文图片保存在同目录下的 `figures/` 子目录
- HTML 中使用相对路径引用：`figures/fig1.png`
- 图片名称使用数字索引或 Figure 编号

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
7. **图片处理**：尽量提取并使用论文中的图表，显著位置嵌入，不可省略
8. **KaTeX 公式**：所有数学公式必须使用 KaTeX 语法（`$...$` / `$$...$$`），不要使用纯文本或 Unicode 替代

# 本地制作与版式

[English](build.md) · 简体中文

## 项目

以下命令的 `SKILL` 代表当前 skill 的绝对目录，`PROJECT` 是用户选择的报告工作目录。路径含空格时加引号。项目版的 `python ppt_agent.py` 与安装版的 `python SKILL/scripts/project.py` 共用实现。

```bash
python SKILL/scripts/project.py doctor
python SKILL/scripts/project.py init PROJECT --paper paper.pdf --assets figures --language en --minutes 5
python SKILL/scripts/project.py outline PROJECT
python SKILL/scripts/project.py build PROJECT
python SKILL/scripts/project.py check PROJECT/versions/v001/deck.pptx
```

幻灯片与讲稿默认用英文。需要中文时，直接告诉 Agent，或在初始化时将 `--language en` 改为 `--language zh`。该参数将语言偏好写入 `brief.json`。Agent 按要求写稿，渲染器按 `talk.json` 原文排版。

仅在新建项目时执行 init。可省略没有的 --paper 或 --assets。它复制指定论文和素材目录第一层的常用图片、PDF 和数据表，记录到 brief.json。子目录按需单独整理。**在 init 和 build 之间**，直接看论文和图片，再将计划写为 PROJECT/talk.json。已有项目直接修改稿件。运行 outline，按页通读投影上能看到的文字、表格和图表值，按[口头报告指南](oral.zh-CN.md)检查前后逻辑，修改后再 build。outline 不会读取图片，图中标注和内容另看原图。

需要 Python 3.10+ 和 Codex 本地演示文稿运行时。doctor 自动找 Node、Artifact Tool 和 Presentations 辅助脚本。必要时从当前客户端的工作区依赖工具取得真实目录，在进程内设置 RUNTIME_NODE、RUNTIME_NODE_MODULES、RUNTIME_PYTHON 及 PRESENTATIONS_SKILL_DIR。最后一项指向包含 container_tools 的 Presentations 技能目录。缺失时可使用可用的原生演示文稿工具，单独的 check 只需 Python 标准库。

## 编写 talk.json

使用 UTF-8 JSON。只把可信、需要放进幻灯片的本地图片放在项目内。下例展示字段及英文口语风格，数字来自 DINOv2 表 3b。另做论文时换成实证材料。

```json
{
  "font": "Cambria",
  "accent": "#A13621",
  "slides": [
    {
      "kind": "cover",
      "title": "DINOv2",
      "subtitle": "What do masked patches teach a vision model?",
      "byline": "Maxime Oquab et al., TMLR 2024",
      "notes": ["How do we train a model to tell where an object ends?"],
      "sources": ["Oquab et al., DINOv2. https://arxiv.org/pdf/2304.07193v2"]
    },
    {
      "kind": "table",
      "title": "Masked prediction improves segmentation",
      "subtitle": "Both models trained for the same number of steps",
      "rows": [["iBOT masking", "ADE20K mIoU"], ["Off", "44.2"], ["On", "47.1"]],
      "emphasis": [[2, 1]],
      "credit": "Oquab et al., DINOv2 (2024), Table 3b. CC BY 4.0.",
      "notes": ["Read down the second column. The gain is 2.9 points."],
      "sources": ["Oquab et al., DINOv2, p. 9, Table 3b, selected columns. https://arxiv.org/pdf/2304.07193v2", "https://creativecommons.org/licenses/by/4.0/"]
    }
  ]
}
```

顶层选填 font、accent、coverPt 和 numbers。英文先试 Cambria，设备缺字时换为已安装的字体，中文按本机字体选择微软雅黑、苹方或思源黑体。accent 只接受 #RRGGBB。长封面可用 coverPt 指定整磅或半磅字号，先试 42–52。numbers 为 false 时取消页码。

每页都有 kind、title、notes。notes 是非空字符串数组，每段写一段能说出口的讲稿。sources 为字符串数组，含证据页必填，列明图表编号、页码、链接或原始数据位置。空值省略。subtitle 和 credit 是可选的单行副题和页脚。标题和副题省去末尾句号。检查实际宽度，不要用缩字掩盖溢出。

| kind | 专用字段与用途 |
| --- | --- |
| cover | 第一页，题目、可选的署名 byline。长题按语义断行。可选 image 与 alt 配右侧研究对象，dark 为 true 时用纯黑底。 |
| figure | image 填项目内图片路径，如 figures/method.png。alt 描述原图。PNG、JPEG 或自包含 SVG。caption 可在下方写短图注，核对 SVG 在目标软件中的显示。 |
| detail | 左侧 image 与 alt，右侧用短标题、可选斜体 caption 和必填 aside 解释图中细节。省略 subtitle。适合单个局部对照。 |
| pair | images 和 labels 各为两个字符串，按左右顺序成对出现。比较样本时先保证裁切尺度相同。 |
| contrast | headers 为两个列名，pairs 为两到三组 [困难, 对应设计]，左列加粗。适合动机、已有方法的局限与作者做法逐项对照。caption 可选。 |
| views | image、alt 指向同一幅原图，headers 给两个列名，crops 按先行后列给四组裁切比例。pairs 按行给两组 [小标题, 解释]。可选 mask 按右下图内部的 [左, 上, 宽, 高] 比例添加可移除的遮挡示意。caption 可选。明确标注教学示意，禁止在实验结果上添加遮挡。 |
| strip | image、alt 加可选 crop，从同一幅原始图版取出横向排列的 2–4 个等宽面板，labels 按顺序逐个写明含义。caption 说明观众应看哪里。 |
| table | rows 为等长字符串数组，首行表头。widths 可按列给相对宽度，align 可逐列指定 left、center、right。emphasis 用从零开始的 [行,列] 数组标出重点。 |
| chart | categories 为类别数组。series 为 1–3 组带 name 和 values 的对象，values 为等长非负数数组。分组柱图从零起，max 可定上限。比例用 0.858 和 format 为 0.0% 表示 85.8%。首条来源会写入嵌入的工作表。需要让关键差值先入眼时，在左边配 delta 短字符串及 meaning 单位和比较对象，省略 aside。 |
| text | lead 放一条短发现、问题或主要结果，body 写一到两句解释。适合收束或讲清关键假设。 |
| close | 右侧 image 原图与 alt，左侧 title 说明量的含义，lead 放短结果，也可改用 pairs 给出两组 [结果, 指标或条件]。body 写结论。省略 subtitle。dark 设为 true 时用黑底。 |

cover、figure、detail、strip、close 里的单幅图支持可选 crop。按原图左、上、右、下各裁去的比例填写，如 `[0, 0, 0.5, 0]` 保留左半张。仅对看过原图且已明确边界的分图使用。原始图片整体嵌入，PowerPoint 保留可逆裁切。留意文档可能仍包含未显示的部分，公开前确认原件可以分享。views 中 crops 的每一项使用同一规则。裁切读取尺寸需要运行时自带的 sharp。

figure、chart、table 可用 caption 补一句观察或未解决的问题，也可选 aside，写右侧短解释。添加后左侧证据区收窄，重新检查图中文字。原图和数据声称不同趋势时回到来源。不要靠截图模拟复杂可编辑图表。需要不同构图、原生公式或自定义母版时改用相应原生工具。

## 检查与版本

每次 build 创建新的 versions/vNNN，包含 deck.pptx、previews/、check.json、talk.json、screen.md 和 manifest.json。screen.md 保存本版的屏幕文稿，讲稿和详细来源另存于 talk.json 及演讲者备注。自定义数字格式在 screen.md 中可能以原始值出现，最终效果以渲染为准。只把有 manifest.json 且检查完整的版本当成成功构建。版本保存稿件与素材摘要，原件保持在项目内。新增、删除或更改原图均需核查。工作中的 .build/ 及本机路径不要加入公开包。

核对源论文、计划、PPTX 和渲染图。完整演示建议在 PowerPoint 中放映一次，尤其留意图表标签、公式和跨系统字体。check 根据 PPTX 结构统计可编辑内容和备注，检查破损引用，提示模板词、疑似整页位图、常见装饰和顶层越界。它不会检测所有字形、旋转或组内遮挡。实际使用过的检查才可写入交付说明。

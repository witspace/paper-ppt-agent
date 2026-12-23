# Paper PPT Agent

把论文和原图做成一场能讲清楚的学术报告。默认制作英文 oral，PowerPoint 中可以编辑标题、结果表和图表数据。每页的讲稿和来源都保存在演讲者备注里。

![DINOv2 英文 oral，共 12 页，约 8 分钟](examples/dinov2/preview.png)

[DINOv2 演示稿](examples/dinov2/DINOv2-Oral.pptx) · [查看 PDF](examples/dinov2/DINOv2-Oral.pdf) · [英文讲稿](examples/dinov2/speaker-notes.md) · [屏幕文稿](examples/dinov2/screen.md) · [制作源稿](examples/dinov2/talk.json)

## 直接在 Codex 里使用

在项目根目录运行以下命令。需要 Python 3.10+。本地生成器调用 Codex 桌面端自带的演示文稿运行时，使用当前会话读论文，无需另配 API Key。

```bash
python install.py
python ppt_agent.py doctor
```

打开新的 Codex 会话，附上论文和原图，然后发一条消息。

> 请让 paper_ppt Agent 使用 $academic-ppt-agent，把 paper.pdf 和 figures/ 做成 5 分钟英文 oral。听众熟悉计算机视觉。放大最有说服力的定性对照，保留消融实验。给我可编辑的 PPTX 和逐页英文讲稿。

也可以只用 `$academic-ppt-agent`。普通对话中的 Codex 可以直接执行相同的制作流程。

[paper_ppt Agent](.codex/agents/paper_ppt.toml) 读论文、选取证据、安排时间，并检查导出的文件。[academic-ppt-agent Skill](skills/academic-ppt-agent/SKILL.md) 包含版式、讲稿写法、原图裁切和核验工具。安装脚本默认写入 `~/.codex/agents` 和 `~/.codex/skills`，设置过 CODEX_HOME 时使用该目录。遇到同名但不同的文件时保留原件并列出冲突。

## DINOv2 样例怎样讲

这版英文 oral 共 12 页，按约 8 分钟设计。开头问了一个具体问题。认出一只鸟和描出翅膀的边界，能共用同一套冻结特征吗？

- 第 2–3 页用一句图注和两组翅膀引出任务，把每个困难与作者的做法并排展示。
- 第 4–5 页跟着论文图 3 里的一盘菜看去重和检索。相同训练步数下，筛选图片提高了三项分类成绩，ADE20K 的分割分数却略降。模型要怎么学到局部细节？
- 第 6–7 页回到同一张鸟图，演示两种预测目标。DINO 和 iBOT 来自前作，DINOv2 在大规模训练中为它们分设预测头。接着用独立消融检验局部预测的作用。
- 第 8–9 页解释训练成本从何而来、怎样节省显存，以及小模型能保留多少分类能力。
- 第 10–12 页用分类、分割的线性评估和一张房屋分割图回答开场问题。跨模型比较包含多项差异，单项改动的效果要看相应消融。

Agent 写完初稿会隐藏备注，检查观众仅凭画面能否找出问题、思路、创新和证据。每次换页都要能沿着上一页的观察讲下去。

要调整时直接说 “第 5 页突出 ImageNet-A 和 ImageNet-1k 的差异，保留训练条件和分割结果。” 如果已经手动改过 PowerPoint，请在对话里指定那份文件。每次从项目稿件构建都会新建版本。

## 复现样例

在一个新目录里离线构建，不会调用模型。

```bash
python ppt_agent.py demo projects/dinov2
python ppt_agent.py check projects/dinov2/versions/v001/deck.pptx
```

`versions/v001` 下的 deck.pptx 是成品，previews 是逐页预览，screen.md 是隐藏讲稿后的屏幕文稿。check.json 记录结构检查，manifest.json 保存稿件、素材和文件摘要，也会按每分钟 130 个英文词估算讲稿时长。正式时长以排练为准。上面的 PDF 和总览来自 PowerPoint 实际渲染，demo 默认生成 PPTX 和逐页 PNG。

## 用自己的论文

通常在对话中让 Agent 直接制作即可。需要手动管理项目时可用以下命令。

```bash
python ppt_agent.py init projects/my-talk --paper paper.pdf --assets figures --minutes 8 --language en
```

让 Codex 阅读项目内的 brief.json、source 和 figures 并编写 talk.json。命令行负责原件整理和渲染，论文解读与写稿在对话中完成。手动调整后可再次构建。

```bash
python ppt_agent.py outline projects/my-talk
python ppt_agent.py build projects/my-talk
```

原图可使用 PNG、JPEG、自包含 SVG。PDF 中的图需先定位并提取。图像局部通过 PowerPoint 裁切显示，文件可能保留未显示的部分。公开前请核对原件和备注。可用版式、字段与运行时路径见[制作指南](skills/academic-ppt-agent/references/build.md)。

## 样例来源

Maxime Oquab 等，[DINOv2: Learning Robust Visual Features without Supervision](https://arxiv.org/pdf/2304.07193v2)，Transactions on Machine Learning Research，2024 年 1 月。依据 [TMLR 许可说明](https://jmlr.org/tmlr/author-guide.html) 以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 复用。图 1 选用 (a) 和 (c) 的局部，图 3 保留完整图版。这两幅图沿用 [Paper Poster Agent 的公开文件](https://github.com/witspace/paper-poster-agent/tree/921a995dbedea2931c5539d769d170692a5787f1/docs/assets/paper-figures)。第 6 页用图 1a 的照片裁剪和可移除的遮挡块演示训练。第 11 页取自论文第 17 页图 7 左上角的 ADE20K 三联图，另排图签。图表选自图 5b、表 2、3b、4、10、16 和 17，差值根据原值计算。训练方法与效率来自第 4–5 节。英文讲稿为本示例撰写。

## 本地测试

```bash
python -B -m unittest discover -s tests -v
```

结构测试使用标准库。新环境先执行 doctor 和 demo，然后在目标软件中查看图例、字体、表格及讲稿。

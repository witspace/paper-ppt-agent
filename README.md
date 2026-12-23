# Paper PPT Agent

**English** · [简体中文](README.zh-CN.md)

Turn a research paper and its original figures into an editable PowerPoint talk. The Codex agent writes the argument, builds the slides and checks what an audience can follow with the speaker notes hidden. Each slide has a spoken script and sources.

Slides and notes default to **English**. You can request Chinese slides, Chinese notes or a different language for each.

![Twelve slides from the eight-minute DINOv2 talk](examples/dinov2/preview.png)

[PowerPoint](examples/dinov2/DINOv2-Oral.pptx) · [PDF](examples/dinov2/DINOv2-Oral.pdf) · [Speaker notes](examples/dinov2/speaker-notes.md) · [On-screen text](examples/dinov2/screen.md) · [Source plan](examples/dinov2/talk.json)

## Get started

Install the [agent](.codex/agents/paper_ppt.toml) and [skill](skills/academic-ppt-agent/SKILL.md) with Python 3.10 or later. Building slides locally requires the presentation runtime supplied separately with Codex Desktop. The agent reads the paper in the current Codex session, so the scripts need no separate model API key.

```bash
git clone https://github.com/witspace/paper-ppt-agent.git
cd paper-ppt-agent
python install.py
python ppt_agent.py doctor
```

The installer uses `~/.codex` or your configured `CODEX_HOME`. It lists conflicting files and preserves local edits.

Start a new Codex session, attach the paper and figures, and try this request.

> Ask the paper_ppt agent to use $academic-ppt-agent for a five-minute talk on this paper. The audience knows computer vision. Explain why the authors changed the training method, walk through one example, then show the ablation that tests it. Keep the table editable and include speaker notes.

You can also call the skill directly. For a Chinese talk, try this prompt.

> 用 $academic-ppt-agent 做一份 8 分钟中文组会报告。幻灯片和讲稿都用中文。先用一个例子讲清问题，再说明哪些方法来自前作，哪些是本文的贡献。

## Inside the DINOv2 example

Can the same frozen encoder recognize a bird and tell where its wings end? This question connects all 12 slides of the eight-minute talk.

| Slides | What the audience sees |
| --- | --- |
| 2–3 | A caption names the bird. Its outline shows why segmentation needs more detail. Each training decision addresses a specific obstacle. |
| 4–5 | Follow a dish through image retrieval and deduplication. Curation improves three classification results, yet the segmentation score drops slightly. What could help the model learn local detail? |
| 6–7 | Return to the bird. The teacher sees the wing while the student sees a mask. A separate experiment tests whether patch prediction helps segmentation. |
| 8–9 | The training code saves time and memory. A smaller model learns from the frozen teacher. |
| 10–12 | Classification scores, segmentation scores and two predictions for the same house answer the opening question. |

The agent checks the argument with the notes hidden. To revise a slide, name the comparison you want the audience to see. If you edited the PowerPoint by hand, attach that version so the agent can preserve your changes.

## Rebuild the example

Choose a new destination. The included plan and figures are sufficient for an offline build once the runtime is installed.

```bash
python ppt_agent.py demo projects/dinov2
python ppt_agent.py check projects/dinov2/versions/v001/deck.pptx
```

Every build creates a new version containing the PPTX, slide previews, on-screen text, plan, structural checks and file hashes. The timing estimate uses 130 English words per minute, excluding pauses. The PDF and overview above came from PowerPoint. The demo command generates the deck and PNG previews.

## Work on your own paper

The agent can manage these steps for you. To run them individually, start by importing your sources.

```bash
python ppt_agent.py init projects/my-talk --paper paper.pdf --assets figures --minutes 8 --language en
```

Use `--language zh` to request Chinese content. The flag records the writing language in `brief.json`. Ask Codex to read the brief, paper and figures and write `talk.json` in that language. For an existing talk, ask the agent to translate it and recheck the layout.

```bash
python ppt_agent.py outline projects/my-talk
python ppt_agent.py build projects/my-talk
```

Command-line messages default to English independently of the talk language. To use Chinese messages, set `$env:PAPER_PPT_LANG = "zh"` in PowerShell or `export PAPER_PPT_LANG=zh` in a POSIX shell. Set it to `en` to switch back.

Use PNG, JPEG or self-contained SVG artwork. Extract figures from PDFs before building. PowerPoint crops retain the original image, including areas outside the frame. Review the full assets and notes before sharing. See the [build guide](skills/academic-ppt-agent/references/build.md) and [oral presentation guide](skills/academic-ppt-agent/references/oral.md).

## Tests

```bash
python -B -m unittest discover -s tests -v
```

The tests use the Python standard library. Run the demo and open the deck in your presentation software to check fonts, chart labels, tables and notes.

## License and attribution

The original code, agent, skill and documentation use the [MIT License](LICENSE). External software and research materials retain their own licenses. The example uses figures and reported results from Oquab et al., [DINOv2](https://arxiv.org/pdf/2304.07193v2), TMLR 2024, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [source and modification notes](NOTICE.md).

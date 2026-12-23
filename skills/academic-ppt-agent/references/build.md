# Build a local PowerPoint deck

English · [简体中文](build.zh-CN.md)

## Set up the project

Replace `SKILL` with the absolute path to the installed skill and `PROJECT` with the working directory the user chose. Quote paths containing spaces. From the repository root, `python ppt_agent.py` runs the same commands as `python SKILL/scripts/project.py`.

```bash
python SKILL/scripts/project.py doctor
python SKILL/scripts/project.py init PROJECT --paper paper.pdf --assets figures --language en --minutes 5
python SKILL/scripts/project.py outline PROJECT
python SKILL/scripts/project.py build PROJECT
python SKILL/scripts/project.py check PROJECT/versions/v001/deck.pptx
```

Slides and speaker notes default to English. To use Chinese, ask the agent directly or replace `--language en` with `--language zh` at initialization. The flag records the preference in `brief.json`. The agent writes the text, and the renderer displays the wording in `talk.json`.

Run `init` once for a new project. Omit `--paper` or `--assets` if unavailable. The command copies the paper and supported images, PDFs and data files from the top level of the assets directory. It records the files in `brief.json`. Collect any material from subdirectories separately.

**Between `init` and `build`**, read the paper, inspect the figures and write `PROJECT/talk.json`. For an existing project, edit the current plan. Use `outline` to review the visible text, tables and chart values in slide order. Follow the [oral presentation guide](oral.md) to check the argument before building. Inspect labels and visual evidence in the source images separately. The outline reads only the plan.

The builder needs Python 3.10+ and the local Codex presentation runtime. Run `doctor` to locate Node.js, Artifact Tool and the Presentations helpers. If needed, use the client’s workspace dependency tool to find the installed paths and set `RUNTIME_NODE`, `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON` and `PRESENTATIONS_SKILL_DIR` in the current process. The last path points to the Presentations skill directory containing `container_tools`. If the runtime is unavailable, use another native presentation tool. The standalone `check` command uses only the Python standard library.

## Write `talk.json`

Use UTF-8 JSON. Keep the local images you trust and intend to show in the project. This example uses values from DINOv2, Table 3b. For another paper, replace the example with evidence from that paper.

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

### Deck settings

The top-level fields `font`, `accent`, `coverPt` and `numbers` are optional. Start with Cambria for English. For Chinese, try Microsoft YaHei, PingFang SC or Source Han Sans SC. Choose an installed font that covers the characters you need. Use `#RRGGBB` for `accent`. For a long cover title, try `coverPt` between 42 and 52 in whole or half points. Set `numbers` to `false` to hide slide numbers.

### Slide fields

Each slide needs `kind`, `title` and `notes`. Give `notes` a nonempty array of strings, one spoken paragraph per entry. On slides that present evidence, include a `sources` array of strings with figure or table numbers, pages, links or locations in the original data. Omit unused fields. Use `subtitle` and `credit` for an optional single-line subtitle and footer. Drop final periods from titles and subtitles. Check the rendered width and rewrite text that overflows.

| `kind` | Fields and use |
| --- | --- |
| `cover` | Use for the first slide. Add an optional `byline`. Break long titles at natural pauses. Set `image` and `alt` for a subject on the right. Set `dark` to `true` for a black background. |
| `figure` | Set `image` to a path inside the project such as `figures/method.png`. Describe it in `alt`. Use PNG, JPEG or self-contained SVG. Add a short `caption` below if useful. Check how SVGs render in the target application. |
| `detail` | Show one close comparison. Put `image` with `alt` on the left. On the right, use a short title, optional italic `caption` and required `aside`. Omit `subtitle`. |
| `pair` | Give `images` and `labels` two strings each, ordered left to right. Match the crop scale across samples. |
| `contrast` | Use two column names in `headers` and two or three `[obstacle, design choice]` entries in `pairs`. The left column appears in bold. Match each limitation to the authors’ response. Add an optional `caption`. |
| `views` | Use one `image` with `alt`, two column names in `headers` and four `crops` in row order, left to right. Give `pairs` two `[heading, explanation]` entries, one per row. An optional `mask` adds a removable overlay to the bottom-right image using `[left, top, width, height]` as fractions of that image. A `caption` is optional. Label the illustration clearly. Never cover experimental results. |
| `strip` | Use `image`, `alt` and an optional `crop` for a horizontal row of 2–4 equally wide panels from one source figure. List `labels` in order. Use `caption` to direct attention to a detail. |
| `table` | Each entry in `rows` is an equal-length array of strings. The first row holds the headers. Set relative column `widths` and specify `left`, `center` or `right` per column in `align`. Use zero-based `[row, column]` entries in `emphasis`. |
| `chart` | List `categories` and supply 1–3 objects in `series`, each with a `name` and a matching array of nonnegative `values`. Grouped bars start at zero. Set an optional upper limit in `max`. To display 85.8%, use `0.858` with `format` set to `0.0%`. The embedded worksheet includes the first source. To highlight a difference on the left, supply a short `delta` string and explain the units and comparison in `meaning`. Omit `aside` in that layout. |
| `text` | Put a short finding, question or result in `lead` and one or two sentences in `body`. Use this layout to explain a key assumption or close the argument. |
| `close` | Place the source `image` with `alt` on the right. On the left, use `title` to name the measure. Give one result in `lead` or two `[result, measure or condition]` entries in `pairs`. State the conclusion in `body` and omit `subtitle`. Set `dark` to `true` for black. |

### Figures and captions

On `cover`, `figure`, `detail`, `strip` and `close` slides, `crop` specifies the fractions to trim from the left, top, right and bottom of the source image. For example, `[0, 0, 0.5, 0]` keeps the left half. Each entry in `crops` for `views` follows the same convention. Inspect the original and identify the panel boundaries first. The runtime uses `sharp` to read image dimensions. PowerPoint embeds the full image and keeps the crop editable. Confirm that you can share the entire original, including hidden regions, before publishing.

On `figure`, `chart` and `table` slides, use `caption` for an observation or an open question. A short `aside` on the right narrows the evidence area. Check label legibility again. If the figure and reported values suggest different trends, revisit the source. Keep complex charts editable. Use native presentation tools when the talk needs a different composition, editable equations or a custom slide master.

## Check the saved version

Each `build` creates a new `versions/vNNN` with `deck.pptx`, `previews/`, `check.json`, `talk.json`, `screen.md` and `manifest.json`. Read `screen.md` for the audience’s view and consult `talk.json` or PowerPoint speaker notes for the script and detailed sources. The outline may show raw values for custom number formats. Verify the rendered slide.

A complete build has a manifest and completed checks. Each version stores the plan and file hashes. Originals stay in the project. Review added, removed or changed images. Leave `.build/` and local machine paths out of public releases.

Compare the paper, plan, saved PPTX and rendered slides. When possible, run the full slide show in PowerPoint. Check chart labels, equations and font substitutions across platforms. The `check` command counts editable objects and slides with notes, checks broken references and flags possible template text, full-slide bitmaps, decorative effects and objects outside slide bounds. Inspect glyphs, rotated objects and overlaps inside groups visually. Report only the checks you performed.

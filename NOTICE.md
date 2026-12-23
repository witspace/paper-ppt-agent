# Sources and third-party materials

[English guide](README.md) · [中文指南](README.zh-CN.md)

The [MIT License](LICENSE) covers the original software and documentation in this repository. Codex, the presentation runtime, `@oai/artifact-tool`, `sharp` and system fonts are supplied separately and retain their own terms. The example deck contains rendered output.

## DINOv2 example

Maxime Oquab et al., [DINOv2: Learning Robust Visual Features without Supervision](https://arxiv.org/pdf/2304.07193v2), *Transactions on Machine Learning Research*, January 2024. The authors retain copyright under the [TMLR publication policy](https://jmlr.org/tmlr/author-guide.html). We credit the paper's figures and adaptations under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The slide layout, captions and spoken script were prepared for this example.

- **Figures 1 and 3.** The source images come from the [Paper Poster Agent figure files](https://github.com/witspace/paper-poster-agent/tree/921a995dbedea2931c5539d769d170692a5787f1/docs/assets/paper-figures). The slides crop panels 1a and 1c and show the full retrieval pipeline in Figure 3. Slide 6 uses a removable mask over a crop to illustrate training.
- **Figure 7.** Slide 11 shows the first ADE20K comparison with new labels. The original composite image from [page 17](https://arxiv.org/pdf/2304.07193v2#page=17), including the NYUd, SUN RGB-D and KITTI panels, is retained in the figure folder and under the PowerPoint crop. Local file paths were removed from image metadata. The image pixels are unchanged.
- **Results.** The example selects and reformats values from Figure 5b and Tables 2, 3b, 4, 10, 16 and 17. Differences are calculated from reported values. Sections 4 and 5 describe training and efficiency. Each slide's notes and [source plan](examples/dinov2/talk.json) identify the evidence.

Third-party photos, datasets and trademarks remain subject to their respective rights. Check the original terms, including the [ADE20K terms](https://ade20k.csail.mit.edu/terms/), before reusing individual photographs.

## 中文说明

本项目原创软件和文档使用 [MIT 许可证](LICENSE)。Codex、演示文稿运行时、外部依赖与系统字体由使用者的环境提供，各自保留原许可。

DINOv2 样例使用 Oquab 等人发表于 TMLR 的[论文](https://arxiv.org/pdf/2304.07193v2)材料，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名并说明修改。图 1a 和 1c 经过裁切，图 3 保留完整流程。第 6 页的遮挡块用于讲解训练。第 11 页重排了图 7 左上角的 ADE20K 对照图签。图片文件夹与 PPTX 保留完整图版，包括 NYUd、SUN RGB-D 和 KITTI 面板。原图元数据中的本地路径已清除，像素保持不变。

结果选自图 5b 和表 2、3b、4、10、16、17，按原始数值计算差值。各页依据见备注和[制作源稿](examples/dinov2/talk.json)。第三方照片、数据集和商标保留原权利，单独复用前请查阅相关条款。

# Present a paper to a live audience

English · [简体中文](oral.zh-CN.md)

Write slides and speaker notes in English by default. Use Chinese when the user requests it or initializes the project with `--language zh`. See the [build guide](build.md) for commands and layouts.

## Budget the speaking time

Subtract Q&A and any scheduled handoff time. For a first draft in English, allow 110–130 words per minute. Give people time to read dense figures, equations and numbers. Rehearse the most difficult figure aloud before deciding what to cut. Word counts give a rough estimate.

For a five-minute talk, start with a concrete example. Show the audience what happens, explain how it happens, then choose one experiment that distinguishes two plausible explanations. Answer the opening question at the end. With ten minutes, consider an alternative explanation, a key ablation or a failure case. Save detailed Q&A material for backup slides. Count the cover and backup slides toward any overall slide limit.

## Review the slides with the notes hidden

Imagine seeing this paper for the first time. Find the slide and visible evidence that answer each question below. Let the paper and speaking time determine how many slides you need.

| What might the audience ask? | What should they see? |
| --- | --- |
| Why does this matter? | A concrete task, the information it needs, what an earlier approach misses and the consequences. |
| What did the authors propose? | An idea a listener could repeat in one sentence, with each obstacle tied to a design choice. |
| How does the model learn that? | One input followed through the method. Show who sees what, how the model computes its output and what it compares that output with. |
| What did this paper contribute? | Name the prior work and distinguish what the authors kept from what they changed. Identify any new hypothesis, dataset, algorithm or training procedure. |
| Which claim does the experiment test? | What changed, what stayed fixed and which value answers the question. Include findings that weaken the claim. |
| Did we answer the opening question? | Evidence for each task, the conditions under which the answer holds and what remains untested. |

In [DINOv2](https://arxiv.org/pdf/2304.07193v2), a caption can name a bird. Segmentation needs the boundaries of its wings. Ask whether the same frozen features can support both classification and segmentation. Follow the dish in Figure 3 to show how the team removes duplicates and retrieves similar images. In Table 2, all three classification scores rise while segmentation slips slightly. How could the model learn more local detail?

Return to the bird. Show the wing the teacher sees and the region hidden from the student. DINO and iBOT introduced the image and patch objectives. DINOv2 uses separate prediction heads for these objectives at scale. Table 3b tests the effect of adding the patch objective. Whether to separate the heads is a different question. Tables 2 and 3b report independent experiments. Keep their baselines distinct. Use Tables 4 and 10 to answer the opening question and Figure 7 to show where the predictions differ.

When a draft feels thin, restore missing explanations, experimental conditions and examples first. Move secondary details to the notes once the audience can see why each design choice matters. Check that each slide follows from the previous observation. Keep the actual research chronology clear if the talk presents the ideas in a different order.

## Write for the screen and the speaker

Read the slide titles in sequence. Replace generic labels like “Introduction,” “Method” and “Results” with the research subject, a question or a short finding the evidence supports. Preserve the paper’s original title and any necessary technical terms. Avoid promotional language such as “unlock,” “revolutionary,” “seamless” or “powerful framework.” When the paper reports no statistical test, give the size of the change.

For example, DINOv2, Table 3b on page 9, supports the following slide.

- Use “Masked prediction improves segmentation” as the title.
- Label the column “ADE20K mIoU” and show 44.2 and 47.1 in separate rows. Keep the model, dataset and training conditions visible.
- In the notes, write “Look at the last column. Both models trained for the same number of steps. Asking the student to predict hidden patches raised the segmentation score by 2.9 points.”
- Cite the page and table and identify the short ablation runs. Use the appropriate data for each paper.

Keep verifiable claims on screen and connect them in conversational language in the notes. When an acronym first appears, explain what it does. With several images or charts, direct the audience’s gaze before explaining the result. Try “Follow the dish in the bottom row” or “Compare the two bars on the left.” Cut openings like “On this slide,” “As we can see” and “Next, I will introduce.”

## Keep claims within the evidence

- Before comparing models, check training budgets, pretraining data, resolution, frozen versus fine-tuned weights, metric direction, denominators and uncertainty. Distinguish percentages from percentage points. Name other factors that vary when models differ in size.
- Limit qualitative claims to what the image shows. Explain how you chose a failure case. Check whether colors mean the same thing across panels.
- Distinguish the paper’s authors, the presenter and the presenter’s interpretation. Authors may say “we” when presenting their own work. In a paper review, use “the authors” or “the team.” Introduce a hypothetical scenario with “Suppose …”
- Close by matching each question to the evidence. If a concrete question remains open, name it. A brief thank-you can go in the final spoken line.

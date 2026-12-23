## 1. DINOv2

Learning Robust Visual Features  
without Supervision

Maxime Oquab et al.  
Transactions on Machine Learning Research, 2024

## 2. What captions miss

“A bird with open wings”

Where do the wings end? In DINOv2’s feature maps, similar colors trace both sets of wings.  
  
Can one frozen encoder support classification and segmentation?

Oquab et al. (2024), Fig. 1a, detail. CC BY 4.0.

## 3. What DINOv2 changes

The authors scale up image-only training so a single encoder can serve both tasks

| Obstacle | Design choice |
| --- | --- |
| Common subjects dominate the web. | Remove near duplicates, then use a diverse reference set to find visually similar images. |
| Captions omit object boundaries. | Build on DINO and iBOT. Give their image and patch objectives separate prediction heads. |
| Large models are costly to run. | Cut training time and memory use, then distill the large model into smaller ones. |

Oquab et al. (2024), Sections 1 and 3–5.

## 4. How the team selected 142 million images

LVD-142M combines curated datasets with visual matches from a pool of 1.2 billion web images

After removing near duplicates, the team finds images that look like the reference dish.

Oquab et al. (2024), Fig. 3. CC BY 4.0.

## 5. Image selection helps all three classification tasks

Top-1 accuracy for ViT-g/14 after equal training steps on two sets of 142 million images

+14.5

percentage points in  
ImageNet-A accuracy

|  | Random sample | LVD-142M |
| --- | --- | --- |
| ImageNet-A | 59.4% | 73.9% |
| iNaturalist 2018 | 68.0% | 82.3% |
| ImageNet-1k | 83.3% | 85.8% |

ADE20K segmentation fell from 48.5 to 47.7 mIoU. What would help the model learn local detail?

Oquab et al. (2024), Table 2. Bars show top-1 accuracy. Short runs without high-resolution adaptation. CC BY 4.0.

## 6. What does the student have to predict?

The student learns to match a slowly updated copy of itself, called the teacher

Teacher sees / Student sees

**DINO matches whole images**  
From a tighter crop, the student tries to match the teacher’s prediction for the wider view.

**iBOT predicts masked patches**  
The teacher sees the wing. The student predicts the teacher’s output at the masked positions.

DINOv2 trains one backbone with two prediction heads. Earlier iBOT models shared a head.

Oquab et al. (2024), Section 4 and Fig. 1a. Illustrative crops and mask. CC BY 4.0.

## 7. Masked prediction improves segmentation

In a separate ablation, the authors switch the iBOT loss on or off and keep the step count fixed

| Linear evaluation | Loss off | Loss on | Change |
| --- | --- | --- | --- |
| ImageNet-1k top-1 | 85.3% | 85.8% | +0.5 pp |
| ADE20K mIoU | 44.2 | 47.1 | +2.9 points |

With patch prediction, the masks overlap the ground truth more closely on ADE20K.

Oquab et al. (2024), Table 3b. Short pretraining runs. Higher is better on both metrics. CC BY 4.0.

## 8. Training ViT-g/14 with 1.1 billion parameters

The teacher and student process multiple crops per image, which costs time and memory

| Source of cost | Change to the training code |
| --- | --- |
| Crop sizes vary. | Pack several crops into one sequence. An attention mask keeps each crop independent. |
| Unused branches still run. | With stochastic depth, skip the computation for samples that drop a branch. |
| Model copies fill GPU memory. | Split the weights, gradients and optimizer state among GPUs. |

On the same GPUs, the team reports twice the training speed of iBOT and one-third the memory use.

Oquab et al. (2024), Section 5. Comparison against the iBOT implementation on A100 GPUs.

## 9. A smaller model comes close to its teacher

The team freezes the trained ViT-g/14 and teaches ViT-L/14 to match its predictions

| Backbone | Training method | ImageNet-1k top-1 |
| --- | --- | --- |
| ViT-g/14 teacher | Trained from scratch | 86.5% |
| ViT-L/14 | Trained from scratch | 84.5% |
| ViT-L/14 | Distilled from ViT-g/14 | 86.3% |

The smaller model gains 1.8 percentage points and finishes 0.2 points behind its teacher.

Oquab et al. (2024), Fig. 5b and Tables 16–17. The two ViT-L/14 training recipes differ. CC BY 4.0.

## 10. Can one frozen encoder handle both tasks?

OpenCLIP trains on image–text pairs. DINOv2 trains on images alone

| Task | OpenCLIP | DINOv2 | Difference |
| --- | --- | --- | --- |
| ImageNet-1k top-1 | 86.2% | 86.5% | +0.3 pp |
| ADE20K mIoU | 39.3 | 49.0 | +9.7 points |

Each encoder stays frozen. Separate linear heads predict image classes and pixel labels.

Oquab et al. (2024), Tables 4 and 10. OpenCLIP ViT-G/14 and DINOv2 ViT-g/14. Linear evaluation only. CC BY 4.0.

## 11. Segmentation of a house on ADE20K

Both predictions use linear classifiers on frozen patch features

Input photograph  
OpenCLIP ViT-G/14  
DINOv2 ViT-g/14

Below the windows, DINOv2 labels more of the façade as “building.”

Oquab et al. (2024), Fig. 7. ADE20K example, top left. CC BY 4.0.

## 12. One frozen backbone

**86.5%**  
ImageNet-1k top-1 accuracy

**49.0**  
ADE20K segmentation mIoU

Image selection improved recognition.  
Masked prediction helped segmentation.

DINOv2 ViT-g/14. Oquab et al. (2024), Tables 4 and 10, Fig. 1c. CC BY 4.0.

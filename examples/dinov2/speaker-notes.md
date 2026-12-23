# DINOv2

*Eight-minute rehearsal script. Times are approximate slide changes. Pause briefly when a new figure appears.*

## 0:00  ·  1. DINOv2

What would you need to know to recognize this bird? Now suppose you had to trace the outline of each wing. You’d need much more detail. The colors here come from a model that learned from images alone.

DINOv2 asks whether we can train one encoder and reuse it for both jobs. Freezing its weights lets us switch tasks without paying to retrain the whole model.

## 0:30  ·  2. What captions miss

Imagine pairing the top photo with that caption. It describes the subject, but it says very little about which pixels belong to the wings. Training on captions can miss details that segmentation needs.

The colors on the right show the first three principal components of the patch features. The same green bands follow both sets of wings. To test what those features actually encode, we’ll freeze the model and train a different linear head for each task.

## 1:10  ·  3. What DINOv2 changes

Earlier self-supervised methods could learn directly from images, often on carefully selected datasets such as ImageNet. Moving to the web added scale, but a few common subjects could dominate.

Here’s the idea. Control which images the model sees. Ask it to make predictions about whole images and individual patches. Then teach smaller models to match what the large one learned.

DINOv2 builds on two earlier objectives, DINO and iBOT. Its contribution is a way to curate the data and scale that training to a billion parameters. Let’s start with how the team chose the images.

## 1:55  ·  4. How the team selected 142 million images

Follow the dish in the bottom row. It belongs to a curated set. The top row represents the much larger pool of web images. A self-supervised vision transformer embeds both sets, so the team can compare images without reading any captions.

After removing near duplicates, the team retrieves nearby images for large reference sets. For smaller sets it samples from the corresponding visual clusters. Combining those examples with the references yields LVD-142M.

Would a random sample of exactly the same size work just as well?

## 2:40  ·  5. Image selection helps all three classification tasks

These bars show top-one accuracy. Gray is a random sample from the same source. Red is LVD-142M. On ImageNet-A, selection lifts accuracy from 59.4 to 73.9 percent. That’s a gain of 14.5 percentage points. The gain on iNaturalist is almost as large.

Now look at the line below the chart. On ADE20K, segmentation actually drops slightly. Choosing better examples helped with recognition. We still need a reason for the model to pay attention to individual patches.

## 3:15  ·  6. What does the student have to predict?

The teacher is a moving average of the student. In the first row, the student sees a different crop and tries to match the teacher’s whole-image prediction. The model learns to recognize the bird even when the view changes.

In the second row, the student loses part of the wing. Its target is the teacher’s predicted distribution at that exact location. The white square illustrates which patches the student has to infer.

Earlier iBOT experiments favored sharing the prediction head. At larger scale the DINOv2 team found that separate heads worked better. The backbone still learns from both objectives.

## 4:05  ·  7. Masked prediction improves segmentation

This is a separate experiment. Compare across each row here. The authors keep the training schedule fixed and turn the masked prediction loss off or on.

For segmentation, mean intersection over union measures how well predicted regions overlap the annotated regions. The score rises from 44.2 to 47.1. ImageNet accuracy also rises, by half a percentage point.

That’s evidence that a local learning signal helps with a local task. The next challenge is the cost of training both objectives with a very large model.

## 4:45  ·  8. Training ViT-g/14 with 1.1 billion parameters

A large teacher and a large student already take considerable memory. Multiple crops add another cost because they produce sequences of different lengths.

Consider the first row. The team packs several crops together for one pass through the transformer. An attention mask prevents tokens from one crop from seeing another. The result is equivalent to processing each crop separately.

The team also skips work for dropped branches and splits model state across GPUs. Together with other optimizations, their implementation roughly doubles training speed. What about the cost of using this model afterwards?

## 5:30  ·  9. A smaller model comes close to its teacher

Notice the change in the teacher’s role. During the first stage, the teacher followed the student over time. Here the large model has finished training. Its weights stay fixed, and it provides targets for a smaller student.

The distilled model reaches 86.3 percent, only two tenths of a point behind the teacher. The two smaller models also differ in training settings, so this comparison measures the whole recipe.

We’ve seen that the smaller model retains classification accuracy. How well does the original encoder handle both tasks we started with?

## 6:15  ·  10. Can one frozen encoder handle both tasks?

We can now test the central idea against OpenCLIP, which learned from images and text. We freeze both encoders. One supervised linear head predicts an image class. Another predicts a class for each patch, and we upsample those predictions to the image resolution.

OpenCLIP and DINOv2 differ by only 0.3 percentage points on ImageNet. On ADE20K, DINOv2 scores 49 versus 39.3. Their architectures and training data differ, so we can’t assign that entire gap to a single loss. Let’s see what the difference looks like.

## 7:00  ·  11. Segmentation of a house on ADE20K

Look at the front wall. In the middle image, several bright patches interrupt the building. On the right, the region is much more continuous across the wall and roof.

This is a single example and both colored maps are predictions. We use the dataset score to judge accuracy. The example helps us see what better patch features can mean in practice.

## 7:30  ·  12. One frozen backbone

We started with a bird and two jobs. The answer is yes. The same frozen encoder provides features for both recognition and segmentation. The labels enter when we train the task-specific heads.

The two experiments explain why the training choices matter. Selecting images helped recognition. Predicting hidden patches helped segmentation. If you care about boundaries, a classification score alone can miss the difference. Thank you.

*8:00  ·  End of talk*

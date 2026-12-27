# Stage 3 analysis plan

Run `python run.py stage3` on the approved Stage 2 outputs. Every estimate in the results directory is linked to the run manifest, which includes the Stage 2 input hashes, original dataset hashes, package versions, configuration and source commit.

## What counts as evidence

Leave-one-scene-out (LOSO) is primary. Leave-one-image-out (LOIO) allows other acquisitions of that scene. The LEAKY_INVALID control holds out only pixels from the same images and is invalid for generalization. The camera experiments have no bearing on model selection. The raw RF scene control asks whether scene is predictable and has no LOSO score because the target scene is always unknown.

The primary unit is the image. Regression uses the median of back-transformed pixel predictions in hours. Ordered age labels use the lower median. Scene uses the most frequent label. Class ties favor the first label. The geometric and median baselines use one training age per image. The majority baseline uses one vote per training image.

Only predictions whose class exists in training are scored. For each fold, balanced accuracy averages recalls of classes represented in its scored targets. Full confusion matrices retain empty classes and use true rows and predicted columns in the order stored in labels. Across folds, metrics pool out-of-fold predictions. Median fold error is the median of fold MAEs. The gap is LOSO minus LOIO for errors, LOIO minus LOSO for accuracy. Positive means worse performance on unseen scenes. The two protocols can differ for reasons besides scene, including training size and class support.

## Controls and uncertainty

The RBF models use training-only standardization. The forest uses unscaled values. PLS uses internal training-only scaling, one-hot targets for classification, and selects component count on inner image groups by pooled image MAE in hours or balanced accuracy. Inner validation omits images of unavailable classes. The single red-edge input permits only a single component. All PLS ties favor the smaller model.

For each shuffle seed, a permutation of training-image labels is assigned across entire training images. The same seed is used throughout a replicate. Training-image class counts are preserved, and the held-out labels are untouched. The distribution is descriptive, with no claim of a formal permutation test.

The image bootstrap uses held-out predictions without refitting. Classification resamples within each true class. The cluster sensitivity bootstrap resamples entire scenes, retaining every image in each sampled scene, and averages recall over the classes present in that draw. Small samples give wide, unstable intervals. A singleton class cannot vary within the stratified bootstrap. A collapsed interval does not imply certainty. No intervals are inferred from the isolated camera tests.

## Output tables

- per_image.csv and per_fold.csv contain scores and predictions including individual shuffle replicates. The pixel rows of per_fold.csv are secondary.
- metrics.csv contains pooled metrics. The scene-prefixed limits are the cluster sensitivity check. The remaining limits are the image bootstrap.
- coverage.csv and skipped.csv list per-fold counts and reasons for exclusions.
- selected_pixels.csv stores original pixel IDs and within-image offsets in Stage 2 order.
- camera.csv holds the dedicated external predictions. distances.csv compares sampled mean spectra without standardizing wavelengths.
- scene_gaps.csv, shuffle_distribution.csv and sensitivity.csv summarize dependence, label controls and the training-budget comparison.
- pls_components.csv records counts and inner losses. Classification loss is one minus balanced accuracy.

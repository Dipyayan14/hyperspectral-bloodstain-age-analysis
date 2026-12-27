# HSI Bloodstain Age Estimator

## Sampling and uncertainty

The [Stage 2 run](results/stage2/manifest.json) covers 14 images. The effective sample size for image-level analysis is 14 images overall, with 13 SOC710 images in the main analysis and F(2k) reserved for a separate camera test. Repeated acquisitions share scenes and specimens, so even these images cannot be assumed independent. Pixels within an image are subsamples. Any uncertainty estimate must resample whole images or image groups, never individual pixels.

## Exploratory PCA

The [PCA diagnostic](results/stage2/pca.png) uses 20,098 class-1 pixels from the SOC710 images, sampled without replacement at 1,546 pixels per image. PCA used mean-centered, median-normalized spectra without scaling individual bands. The first two components explain 75.42% of sampled spectral variance.

The early-age images span widely separated regions. B(1) and C(1) lie toward positive PC1, while D(1) lies toward negative PC1. The F series shifts with age, but the older images overlap, especially the 7-day and 21-day groups. Scene differences are more apparent than distinct age clusters. Scene and age are confounded, and this plot cannot establish age prediction accuracy.

The diagnostic axes use all main images and are excluded from predictive preprocessing.

## Camera comparison

The maximum absolute difference between the distributed F(2k) wavelengths and SOC710 indices 5–120 was 0 nm. Removing F(2k) indices 43–45 left the same 113 wavelengths as SOC710. Each sampled spectrum was divided by its median after selection. No interpolation was performed in this project.

The [separate projection](results/stage2/projection.png) uses the center and axes fitted on SOC710 alone. In the PC1–PC2 plane, the Euclidean distance between the F(2k) and F(2) image centroids was 0.0511. The median across 18 different-age pairs from the same SOC710 scene was 1.2771. The camera pair distance was 4.00% of that median. This single comparison cannot establish camera interchangeability.

## Spectral features

The default features are the median-normalized bands. The [shape plots](results/stage2/shapes.png) divide the sampled image means by their values at 799.1135 nm for display only.

Depth equals one minus reflectance divided by the straight-line continuum at the target wavelength. The first window contains 8 retained bands from 522.1515 to 557.8901 nm, with a target of 542.5422 nm. The second contains 9 from 557.8901 to 599.0476 nm, with a target of 578.4270 nm. Only the endpoints define each continuum.

Both mean depths decrease with age within F and E. Scene differences remain large. For example, the mean depth near 578 nm for E(1) was 0.1358, below F(21) at 0.1556. As with the raw PCA, these features show within-scene trends without a common age ordering across scenes.

The [per-image diagnostic](results/stage2/image_checks.csv) reports the midpoint of the steepest adjacent pair on the mean spectrum between 580 and 700 nm. Slopes spanning removed bands were excluded. A(1) and F(21) peaked next to the gap, so all their red-edge features were masked. Individual gap-adjacent pixel peaks were also masked in other images. This leaves 4,018 missing red-edge entries in the main table and 8 in the separate table. The reliability flag is for quality control only. B(1) and C(1) peaked at the last evaluated interval, so the upper search boundary merits caution.

## Stage 3 grouped baselines

The [full results](results/stage3/results.md) include all registered tasks and feature sets, fold errors, uncertainty, controls, camera results and a separate training-budget comparison table for each task. See the [analysis plan](STAGE3.md) and [run manifest](results/stage3/manifest.json). The primary analysis holds out whole scenes. Intervals from 13 images or fewer are wide and unstable. Even the scene bootstrap cannot recover variation across independent donors or laboratories.

### Age prediction on unseen scenes

Raw-band RandomForest regression obtained 83.05 hours image MAE, compared with 106.34 for the training median and 109.78 for the geometric mean. Its median fold MAE was 16.29 hours. The folds differ sharply in size and age distribution. The 95% image-bootstrap MAE interval was 15.67–170.27 hours. These errors preclude precise age estimation.

The four-class raw RandomForest scored 50.00% balanced accuracy on 12 images. The 2-day label has no held-out support because F(2) is the only main image of that age. The raw-plus-depth forest scored 66.67% on the same three represented classes. No grouped result validates the full four-class task.

For binary classification, the raw RandomForest reached 93.75% balanced accuracy. The 95% image interval was 81.25–100%, widening to 66.67–100% when resampling entire scenes. The median shuffled-label forest achieved 37.50% across 20 seeds. This is exploratory evidence within the observed fresh and aged ranges. The dataset provides no observations in the intervening age gap.

### Scene dependence

The [full gap table](results/stage3/scene_gaps.csv) shows mixed effects. Holding out scenes increased raw PLS and SVR regression MAE by 65.37 and 24.92 hours respectively, while forest MAE declined by 0.72 hours. Binary SVC dropped from 93.75% to 60.00% balanced accuracy. The forest improved from 87.50% to 93.75%. Four-class results also improved under LOSO for the raw models. The direction depends on model and task.

The separate scene control achieved 83.33% image balanced accuracy on the nine eligible E and F acquisitions in LOIO. The invalid pixel split reached 100% across all scenes. Spectra carry scene information. Differences in training support and fold composition prevent attributing every age-score change to scene alone.

### Training budget and camera sensitivity

The [ranking](results/stage3/sensitivity_selection.csv) used only raw-band LOIO image scores, before the all-pixel fits. All selected repeats finished. Regression conclusions held, with lower LOSO error for the forest than SVR at both budgets. Four-class forest LOSO improved from 50.00% to 66.67%, while LOIO fell to 29.17%, tying PLS-DA. No 2-day validation became possible. Binary forest LOSO fell from 93.75% to 83.75% and SVC fell from 60.00% to 53.75%. The forest retained its LOSO advantage but the size of the apparent benefit is sensitive to sampling.

The full-spectrum F(2k)–F(2) distance was 0.411164, compared with 0.384068 for F(7)–F(21) and 0.413994 for F(2)–F(7). The leading PCA axes conceal much of the difference. With F(2) in training, the raw forest predicted 51.48 hours for F(2k). Excluding F(2) raised this to 98.35 hours, with 146.88 hours predicted for F(2) itself. Both labels are approximately 48 hours. This single camera pair is insufficient to establish instrument transfer.

### Red-edge exclusions

A(1) and F(21) failed the 128-pixel threshold. Removing F(21) makes E(21) the sole remaining 21-day example, so its four-class prediction is also skipped under both grouped protocols. Masking is nonrandom because it removes gap-adjacent slope peaks. Comparisons use the same selected subset for every red-edge model and control. See [masking rates](results/stage3/edge_coverage.csv), [fold coverage](results/stage3/coverage.csv) and [skipped images](results/stage3/skipped.csv).

## Stage 4 closing analyses

The [full closing analysis](results/stage4/results.md) includes per-image fresh-vote fractions, errors by age, camera checks and figures. No model settings changed.

The raw binary forest classified 12 of 13 images correctly under LOSO with the fixed draw and 11 of 13 with all eligible training pixels. Both LOIO runs classified 11 of 13 correctly. D(1) was consistently misclassified. E(7) changed from aged to fresh in the all-pixel LOSO repeat. A–D contained only fresh images, so their 3 of 4 correct decisions measure fresh recall alone. The corresponding LOSO counts in E and F were 9 of 9 and 8 of 9.

The observed LOSO balanced accuracy of 93.75% was matched or exceeded by 7 of 500 training-label permutation replicates. The one-sided Monte Carlo p-value including the plus-one correction was 0.01597. This post hoc check is conditional on the training-label shuffle scheme. Overlapping folds, shared specimens and the small image count limit inference about new donors.

The raw forest's LOSO median multiplicative error was 1.237 times. The 8 early images dominate the median. MAE reached 111.33 hours at 7 days and 407.41 hours at 21 days. A strong binary result cannot establish precise dating.

## Limitations

**Samples and setting.** The dataset comes from 3 blood samples provided by the authors. All images were acquired in one room at about 15 °C. Performance in other environments or on new donors is unknown.

**Approximate ages.** The age labels are approximate. There are no images between the last early observation at about 5.8 h and the next observation at 48 h. The fresh and aged classes leave this interval untested.

**Repeated scenes.** Only scenes E and F have multiple time points. Pixels from the same image share acquisition conditions. The main analysis has 13 images, and its uncertainty intervals are wide.

**A consistent error.** The binary RandomForest classified D(1), a fresh image, as aged in both grouped protocols at both training budgets.

**Thin voting margins.** In the fixed-draw scene holdout, 46.57% of E(7) pixels and 48.19% of E(21) pixels voted fresh. Both are aged. With all training pixels, E(7) crossed the 50% threshold and was misclassified. Vote fractions measure pixel agreement, not confidence.

**Camera coverage.** The camera test contains only aged examples. F(2k) (separate camera) is a single acquisition paired with F(2). No fresh example from the separate camera was tested.

**Forensic use.** This research prototype is not a validated forensic tool. Its predictions must not be used as forensic evidence.

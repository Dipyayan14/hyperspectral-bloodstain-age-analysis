# Hyperspectral Bloodstain Age Analysis: A Leave-Scene-Out Validation Study

**Name** [Dipyayan Sinha]

**Enrolment no.** [042200300004014]

**Supervisor** [Dr. Sourav Dey Roy]

**Department** [C.S.E (Cyber Security)]

**Date** [31/12/26]

## Abstract

**Fresh versus aged.** A RandomForest trained on raw spectra classified **12/13 images correctly** under leave-one-scene-out validation (LOSO) with 256 training pixels per image and prespecified seed 42. Across 10 additional forest seeds, it classified 11–12 of 13 images correctly with the same training draw. With all eligible training pixels it classified **11/13** correctly. The post hoc training-label permutation test gave **p = 0.016** for the fixed draw.

Hour-level regression did not achieve usable age estimation. The forest's mean absolute error was 83.05 hours. Four-class generalization could not be established because the only main-camera image in the 48-hour class had no same-class training example when held out.

The 13 main images came from only 3 blood samples. Scene effects changed decisions. The observed camera shift was concentrated at the spectral ends. Between 450 and 900 nm, the camera pair was closer than either age pair. These observations support further study of broad age groups. They cannot establish a forensic dating method.

<!-- sources -->
Sources — [results/stage4/binary_groups.csv](results/stage4/binary_groups.csv), [results/stage4/manifest.json](results/stage4/manifest.json), [results/stage4/regression.csv](results/stage4/regression.csv), [results/stage3/skipped.csv](results/stage3/skipped.csv), [results/stage6/camera_bands.json](results/stage6/camera_bands.json), [results/stage7/per_seed.csv](results/stage7/per_seed.csv), [results/stage7/manifest.json](results/stage7/manifest.json), [results/stage6/sources.json](results/stage6/sources.json).

## Introduction and aim

How much age information survives a change of scene? HyperBlood was built to study blood detection ([Romaszewski et al.](https://doi.org/10.1016/j.forsciint.2021.110701)). [Książek et al.](https://doi.org/10.3390/s20226666) studied blood stain classification using hyperspectral images and deep neural networks. [Bremmer et al.](https://doi.org/10.1371/journal.pone.0021845) documented biphasic oxy-hemoglobin oxidation in bloodstains, and [Edelman et al.](https://doi.org/10.1016/j.forsciint.2012.08.003) investigated hyperspectral imaging for estimating stain age at crime scenes. We use HyperBlood’s annotated blood pixels to examine a different question. Can a model distinguish fresh from aged stains when every image of the test scene is withheld? We also evaluate continuous age and ordered age groups. The MR.ACKER handbook provided the project brief.

## Data

HyperBlood contains 14 images. The [dataset paper](https://arxiv.org/abs/2008.10254) describes the acquisition and the authors' 3 blood samples. The [Zenodo record](https://zenodo.org/records/3984905) lists the licence as **Creative Commons Attribution 4.0 International**. The table uses approximate blood ages from the final column of Table 1 of the paper. Repeated scenes share specimens.

| Image | Scene | Approximate age (h) | Eligible blood pixels |
| --- | --- | --- | --- |
| F(1) | F | 1.33 | 29598 |
| F(1s) | F | 3.83 | 7241 |
| F(1a) | F | 5.83 | 29392 |
| F(2) | F | 48 | 27305 |
| F(2k) | F | 48 | 26205 |
| F(7) | F | 168 | 30472 |
| F(21) | F | 504 | 28724 |
| D(1) | D | 3.0 | 53487 |
| A(1) | A | 3.5 | 15844 |
| B(1) | B | 4.33 | 29301 |
| C(1) | C | 4.0 | 21217 |
| E(1) | E | 4.67 | 2964 |
| E(7) | E | 168 | 1546 |
| E(21) | E | 504 | 2138 |

For SOC710 we removed zero-based row 445 from data and annotations, excluding 555 blood pixels. From 128 bands we removed indices 0, 1, 2, 3, 4, 48, 49, 50, 121, 122, 123, 124, 125, 126, 127, leaving 113. These exclusions follow the dataset authors' released loader, which yields the 113 bands stated in the dataset paper. The F(2k) separate camera has 116 distributed bands and no row exclusion. Its preview retains the full supplied grid. For feature comparisons, omitting indices 43, 44, 45 aligned its grid before normalization. The maximum matching wavelength difference was 0 nm. The authors had already resampled that acquisition. We added no interpolation.

All 14 source masks matched the corresponding blood counts, covering 305,434 pixels. Reconstructed downsampled masks, RGB previews and overlays matched their saved PNGs pixel for pixel. Thumbnail counts differ from full-resolution counts because of resizing.

<!-- sources -->
Sources — [data/ages.csv](data/ages.csv), [results/stage1/spectra.json](results/stage1/spectra.json), [results/stage2/manifest.json](results/stage2/manifest.json), [results/stage6/mask_check.csv](results/stage6/mask_check.csv), [results/stage6/sources.json](results/stage6/sources.json).

## Methods

### Preprocessing and sampling

We selected class 1 only, excluding uncertain blood (class 8). Each retained spectrum was divided by its own median. The smallest eligible image, E(7), set the sample size of 1,546 pixels per image, drawn without replacement. We preserved original pixel IDs. A fixed draw of 256 per training image was shared across tasks and models. Grouped evaluation used every eligible sampled pixel in the held-out images.

The default inputs were the 113 normalized bands. Alternatives used continuum depths alone or with the bands. Depth is one minus the ratio of reflectance to a straight line between the window endpoints. The actual left, target and right wavelengths in nm were 522.1515 / 542.5422 / 557.8901 and 557.8901 / 578.427 / 599.0476. Exploratory red-edge position used the steepest adjacent slope within 580–700 nm, never crossing the missing bands. We masked gap-adjacent peaks, including entire images when their mean peak touched the gap. We required 128 valid pixels per image in the applicable split. A(1) and F(21) failed this requirement. No replacement, missingness indicators or imputation were used.

<!-- sources -->
Sources — [results/stage1/spectra.json](results/stage1/spectra.json), [results/stage2/manifest.json](results/stage2/manifest.json), [results/stage3/manifest.json](results/stage3/manifest.json), [results/stage3/edge_coverage.csv](results/stage3/edge_coverage.csv), [results/stage3/selected_pixels.csv](results/stage3/selected_pixels.csv).

### Models and validation

The targets were log hours, the ordered classes 1–6 h, 2 d, 7 d, 21 d, and binary fresh (below 6 h) versus aged (at least 48 h). Models were partial least squares (PLS, with one-hot targets for PLS-DA), radial-basis support vector machines (SVR or SVC) and RandomForest (RF). Grouped inner validation by image chose only the PLS component count from 1, 2, 4, 8 where feasible. Scaling was fitted within training folds. The support vector models used C = 1.0 and gamma set to scale. Forests used 32 trees, maximum depth 12, minimum leaf size 5 and square-root feature sampling.

LOSO withheld a whole scene. Leave-one-image-out (LOIO) could retain other acquisitions of its scene. The deliberately leaky pixel split shared images between training and testing. Its scores are invalid for generalization because backgrounds, stains and acquisition conditions carry across the split. When a classification target was absent from training, only affected test images were skipped. The separate camera never entered fitting or selection.

Each image contributed one decision. Regression used the median after converting predictions back to hours. Ordered classifications used the lower median and nominal scene used majority vote. We pooled held-out image results for mean absolute error (MAE), root mean squared error (RMSE) and balanced accuracy, the mean recall over represented classes. Multiplicative error is the exponential of the median absolute log ratio. Pixel scores are secondary. The all-pixel sensitivity check repeated the leading families ranked by raw LOIO, keeping settings and PLS counts fixed.

<!-- sources -->
Sources — [results/stage3/manifest.json](results/stage3/manifest.json), [results/stage3/pls_components.csv](results/stage3/pls_components.csv), [results/stage3/sensitivity_selection.csv](results/stage3/sensitivity_selection.csv), [results/stage3/skipped.csv](results/stage3/skipped.csv), [results/stage4/regression.csv](results/stage4/regression.csv), [results/stage6/sources.json](results/stage6/sources.json).

### Controls and uncertainty

Controls included training geometric mean and median hours, majority class, a scene classifier and RF trained with labels shuffled across training images over 20 seeds. For 95% percentile intervals we resampled held-out images 2,000 times without refitting, stratifying classification by true class. The cluster sensitivity analysis drew whole scenes. Neither procedure resampled individual pixels.

For the post hoc binary RF test, each of 500 replicates independently reassigned whole training-image labels within each LOSO fold. Class counts, held-out targets and forest settings remained fixed. We compared pooled image balanced accuracy against the observed score with a one-sided plus-one correction.

<!-- sources -->
Sources — [results/stage3/manifest.json](results/stage3/manifest.json), [results/stage3/shuffle_distribution.csv](results/stage3/shuffle_distribution.csv), [results/stage4/manifest.json](results/stage4/manifest.json), [results/stage4/null.csv](results/stage4/null.csv).

## Results

### Protocol comparison

The primary result is LOSO. All entries use the fixed draw and raw bands. Regression is MAE in hours. The other columns report image balanced accuracy.

| Task | Family | LEAKY (invalid) | LOIO | LOSO |
| --- | --- | --- | --- | --- |
| Regression | PLS | 80.45 | 95.92 | 161.30 |
| Regression | SVR/SVC (RBF kernel) | 41.34 | 72.73 | 97.65 |
| Regression | RF | 43.54 | 83.77 | 83.05 |
| Four classes | PLS | 25.00% | 29.17% | 41.67% |
| Four classes | SVR/SVC (RBF kernel) | 100.00% | 29.17% | 33.33% |
| Four classes | RF | 87.50% | 33.33% | 50.00% |
| Binary | PLS | 83.75% | 77.50% | 57.50% |
| Binary | SVR/SVC (RBF kernel) | 100.00% | 93.75% | 60.00% |
| Binary | RF | 100.00% | 87.50% | 93.75% |

The linked tables give all feature sets, matched controls, confusion matrices, pixel scores, and changes between grouped protocols.

<!-- sources -->
Sources — [results/stage4/protocol_scores.csv](results/stage4/protocol_scores.csv), [results/stage3/metrics.csv](results/stage3/metrics.csv), [results/stage3/scene_gaps.csv](results/stage3/scene_gaps.csv), [results/stage3/per_fold.csv](results/stage3/per_fold.csv).

### Regression

Hour-level estimation failed. Raw RF had LOSO MAE 83.05 h (image interval 15.67–170.27 h) and RMSE 166.33 h. The geometric mean baseline had MAE 109.78 h. The youngest group dominated the median error. Its median-hours baseline beat every fitted family in that group.

| Model | Median factor | 1–6 h MAE (h) | 2 d MAE (h) | 7 d MAE (h) | 21 d MAE (h) | overall MAE (h) |
| --- | --- | --- | --- | --- | --- | --- |
| RandomForest | 1.237× | 4.69 | 4.70 | 111.33 | 407.41 | 83.05 |
| SVR | 2.299× | 3.56 | 27.12 | 143.59 | 463.30 | 97.65 |
| PLS | 2.423× | 16.37 | 38.33 | 363.09 | 600.71 | 161.30 |
| Median baseline | 1.750× | 1.46 | 43.67 | 163.75 | 499.75 | 106.34 |

The forest underestimated both older groups. Their median error factors were 3.04× and 5.45×. PLS also produced large overestimates. Logarithmic axes compress large absolute errors.

![Held-out scene age errors](results/stage4/age_scatter.png)

<!-- sources -->
Sources — [results/stage4/regression.csv](results/stage4/regression.csv), [results/stage3/metrics.csv](results/stage3/metrics.csv), [results/stage3/per_image.csv](results/stage3/per_image.csv).

### Four age classes

F(2) was the sole SOC710 example at 48 h. Both grouped protocols skipped that target while retaining other eligible images. The raw forest's LOSO balanced accuracy of 50.00% covers 12 images and only three represented classes. The majority baseline scored 33.33%. With 256 training pixels per image, RF scored 66.67% using raw bands plus depths and 33.33% using depths alone. The separate all-pixel run with raw bands also scored 66.67%. Neither run could test the missing class. The red-edge subset additionally lacked a training example for E(21).

<!-- sources -->
Sources — [results/stage3/skipped.csv](results/stage3/skipped.csv), [results/stage3/metrics.csv](results/stage3/metrics.csv), [data/ages.csv](data/ages.csv).

### Fresh versus aged

Raw RF gave 93.75% balanced accuracy under LOSO. The image interval was 81.25%–100.00% and the scene interval was 66.67%–100.00%. The majority baseline scored 50.00%. The shuffled RF median was 37.50%. With depths alone, RF scored 37.50%. Adding them to raw spectra yielded 73.75%.

Each cell shows fresh votes as a percentage of pixels, the final class and correctness. All refers to all eligible sampled training pixels.

| Image | True | LOSO 256 | LOSO all | LOIO 256 | LOIO all |
| --- | --- | --- | --- | --- | --- |
| A(1) | fresh | 96.57% fresh ✓ | 98.64% fresh ✓ | 96.57% fresh ✓ | 98.64% fresh ✓ |
| B(1) | fresh | 99.48% fresh ✓ | 99.68% fresh ✓ | 99.48% fresh ✓ | 99.68% fresh ✓ |
| C(1) | fresh | 94.31% fresh ✓ | 94.95% fresh ✓ | 94.31% fresh ✓ | 94.95% fresh ✓ |
| D(1) | fresh | 33.96% aged ✗ | 35.51% aged ✗ | 33.96% aged ✗ | 35.51% aged ✗ |
| E(1) | fresh | 85.71% fresh ✓ | 88.16% fresh ✓ | 47.80% aged ✗ | 36.80% aged ✗ |
| E(21) | aged | 48.19% aged ✓ | 45.41% aged ✓ | 25.68% aged ✓ | 25.87% aged ✓ |
| E(7) | aged | 46.57% aged ✓ | 51.55% fresh ✗ | 35.25% aged ✓ | 29.88% aged ✓ |
| F(1) | fresh | 100.00% fresh ✓ | 100.00% fresh ✓ | 100.00% fresh ✓ | 100.00% fresh ✓ |
| F(1a) | fresh | 99.74% fresh ✓ | 99.61% fresh ✓ | 98.77% fresh ✓ | 98.84% fresh ✓ |
| F(1s) | fresh | 100.00% fresh ✓ | 100.00% fresh ✓ | 100.00% fresh ✓ | 100.00% fresh ✓ |
| F(2) | aged | 13.71% aged ✓ | 47.99% aged ✓ | 1.75% aged ✓ | 2.33% aged ✓ |
| F(21) | aged | 0.32% aged ✓ | 0.91% aged ✓ | 0.00% aged ✓ | 0.00% aged ✓ |
| F(7) | aged | 4.59% aged ✓ | 16.82% aged ✓ | 4.46% aged ✓ | 4.01% aged ✓ |

Under LOSO the fixed and all-pixel runs got 12/13 and 11/13 correct respectively. Both LOIO runs got 11/13. With all training pixels, LOSO balanced accuracy fell to 83.75%.

The permutation test found 7 of 500 replicates at least as high as the observed balanced accuracy (p = 0.015968). This test was chosen after reviewing the baseline results.

![Training-image shuffle distribution](results/stage4/permutation.png)

<!-- sources -->
Sources — [results/stage4/binary_images.csv](results/stage4/binary_images.csv), [results/stage4/binary_groups.csv](results/stage4/binary_groups.csv), [results/stage3/metrics.csv](results/stage3/metrics.csv), [results/stage3/shuffle_distribution.csv](results/stage3/shuffle_distribution.csv), [results/stage4/manifest.json](results/stage4/manifest.json), [results/stage4/null.csv](results/stage4/null.csv).

#### Seed stability

The forest seed (42) was fixed in advance. Its 12/13 result remains the headline. We kept the LOSO folds, raw bands and original draw of 256 training pixels per image fixed. Changing only the forest seed (200–209) with 32 trees gave 11–12 of 13 images correct across 10 runs. Across these seeds, D(1), E(7) and F(2) changed class.

In the sensitivity check with 200 trees and the same seeds, the forest classified 12–13 of 13 images correctly and only D(1) changed class.

![Fresh pixel votes across forest seeds for each held-out image](results/stage7/seed_stability.png)

<!-- sources -->
Sources — [results/stage7/seed_check.csv](results/stage7/seed_check.csv), [results/stage7/per_seed.csv](results/stage7/per_seed.csv), [results/stage7/per_image.csv](results/stage7/per_image.csv), [results/stage7/manifest.json](results/stage7/manifest.json), [results/stage4/votes.csv](results/stage4/votes.csv).

### Camera tests

Both test images are aged. The binary RF decisions and fresh-vote totals are shown below. No camera test informed selection.

| SOC710 training | Budget | Image | Fresh pixels | Prediction |
| --- | --- | --- | --- | --- |
| All images | 256 | F(2k) | 4/1546 | aged |
| All images | All | F(2k) | 16/1546 | aged |
| Without F(2) | 256 | F(2) | 27/1546 | aged |
| Without F(2) | 256 | F(2k) | 15/1546 | aged |
| Without F(2) | All | F(2) | 36/1546 | aged |
| Without F(2) | All | F(2k) | 198/1546 | aged |

<!-- sources -->
Sources — [results/stage4/camera.csv](results/stage4/camera.csv), [results/stage3/camera.csv](results/stage3/camera.csv).

### Camera shift

| Image pair | Full (113 bands) | 450–900 nm (83 bands) |
| --- | --- | --- |
| F(2k) (separate camera) vs F(2) | 0.411164 | 0.208825 |
| F(7) vs F(21) | 0.384068 | 0.265662 |
| F(2) vs F(7) | 0.413994 | 0.325279 |

Euclidean distances use the same sampled image means. Pixels were median-normalized on all 113 matched bands before restricting the wavelength range. No renormalization was applied.

Across the full grid the camera-pair distance was comparable to both age-pair distances. Within 450–900 nm it was smaller than both. Within that range the camera pair was about 64% of the F(2)-F(7) distance and 79% of the F(7)-F(21) distance, so a camera effect remains. The observed camera shift was concentrated at the spectral ends. The 30 excluded bands contributed 74.20% of the squared camera-pair distance, with 53.74% below 450 nm and 20.47% above 900 nm.

<!-- sources -->
Sources — [results/stage3/distances.csv](results/stage3/distances.csv), [results/stage6/camera_bands.json](results/stage6/camera_bands.json), [results/stage2/features.csv](results/stage2/features.csv), [results/stage2/f2k.csv](results/stage2/f2k.csv).

## Discussion

The strongest signal was broad separation of fresh and aged images. The raw forest's apparent advantage shrank with the larger training budget. Scene information is also detectable. The scene classifier achieved 83.33% balanced accuracy on 9 eligible LOIO images from E and F. Binary SVC fell from 93.75% under LOIO to 60.00% under LOSO, whereas fixed-budget RF improved. Differences in training size and class support also change these scores.

The dataset authors observed the largest spectral changes in the first hours and only minor changes after day 1 ([section 2.5](https://arxiv.org/abs/2008.10254)), consistent with broad fresh/aged separation and the failure to reliably distinguish 7 d from 21 d.

The fixed-budget binary RF result under LOSO depended on the feature set, with balanced accuracy of 93.75% for raw bands, 73.75% for raw plus depths and 37.5% for depths alone. Raw bands were designated the default before fitting (see [STAGE3.md](STAGE3.md) and [config.json](config.json) at commit `478afba`). The main models used a single seed (42) and the forest used 32 trees. Despite their similarly narrow margins at the original seed, E(7) changed class across forest seeds while E(21) stayed correctly classified as aged.

The paired camera images received the same binary label despite a substantial spectral difference. The measured end-band contribution does not identify its physical cause. The red-edge exclusions select pixels according to slope location, so comparisons on that subset remain exploratory. Neither voting margins nor the permutation result justify dating an unknown stain.

<!-- sources -->
Sources — [results/stage3/metrics.csv](results/stage3/metrics.csv), [results/stage3/sensitivity.csv](results/stage3/sensitivity.csv), [results/stage3/edge_coverage.csv](results/stage3/edge_coverage.csv), [results/stage6/camera_bands.json](results/stage6/camera_bands.json), [results/stage3/manifest.json](results/stage3/manifest.json), [results/stage4/binary_images.csv](results/stage4/binary_images.csv), [results/stage4/regression.csv](results/stage4/regression.csv), [results/stage7/per_image.csv](results/stage7/per_image.csv), [results/stage6/sources.json](results/stage6/sources.json).

## Limitations

**Samples and setting.** The authors used 3 blood samples. The main acquisitions took place in one room at about 15 °C. The separate camera acquisition was the exception. New donors and other environments remain untested.

**Acquisition setup.** The camera and lights were adjusted between acquisitions of scenes A–E, so age and acquisition setup are confounded ([dataset paper, section 2.2](https://arxiv.org/abs/2008.10254)). B(1) and C(1) had no in-scene calibration panel. The authors used a separate calibration acquisition and checked the spectra against other images ([section 2.3](https://arxiv.org/abs/2008.10254)). Whether this explains differences in those images is untested.

**Approximate ages.** There are no observations between the last early image at about 5.8 h and the next at 48 h. Hour-level age estimation was not achieved. The binary task leaves the intervening period untested.

**Scene dominance.** Only E and F have multiple time points. E(1) was correctly called fresh under LOSO (85.71% fresh votes) and wrongly called aged under leave-one-image-out validation (47.80%) when its aged siblings were in training. The contrast suggests scene dependence. It cannot isolate the cause.

**A persistent error.** The forest called fresh D(1) aged under both grouped protocols at both training budgets. The [dataset paper](https://arxiv.org/abs/2008.10254) identifies spectral mixing with the underlying surface as a challenge and describes scene D as a splash on white cotton. Whether mixing caused this error remains an untested hypothesis.

**Thin voting margins.** With the fixed draw under LOSO, 46.57% of E(7) pixels and 48.19% of E(21) pixels voted fresh. Both are aged. E(7) crossed the decision threshold with all training pixels (51.55%). Pixel agreement is not a confidence estimate.

**Permutation caveat.** Indicative only: the 13 images come from 3 blood samples, E and F share stains, and the test is post hoc. The image and scene intervals are wide and unstable. Overlapping training sets further limit inference.

**Aged-only camera test.** F(2k) (separate camera) is a single aged acquisition paired with F(2). No fresh image from that instrument was tested. The study cannot separate the effects of camera, lighting and acquisition setting.

**Forensic use.** This research prototype is not a validated forensic tool. Its predictions must not be used as forensic evidence.

<!-- sources -->
Sources — [results/stage6/sources.json](results/stage6/sources.json), [data/ages.csv](data/ages.csv), [results/stage4/binary_images.csv](results/stage4/binary_images.csv), [results/stage4/binary_groups.csv](results/stage4/binary_groups.csv), [results/stage4/manifest.json](results/stage4/manifest.json).

## Ethics and responsible use

This secondary analysis uses published spectra and annotations. No new specimens were collected. The authors retain credit for the data. Changes include masking, band selection, normalization and downsampled previews. The viewer offers no upload or casework function. Do not use these results to infer an incident time, implicate a person or support a legal decision.

## Future work

Collect independent donors across substrates and environments. Acquire intermediate time points between 6 and 48 hours. Use paired multi-camera data at each time point, mixing-aware features and donor-held-out evaluation. Reserve an external cohort before selecting a final analysis.

<!-- sources -->
Sources — [results/stage6/sources.json](results/stage6/sources.json), [data/ages.csv](data/ages.csv).

## Reproducibility

See [Windows setup and runtimes](README.md). Run the commands below in order for a full reproduction. The saved report and viewer can be checked without model fitting. Sampling and model seed 42 was fixed. Shuffle seeds ran from 100 to 119. The permutation generator combines seed 42 with the replicate and scene-fold indices.

```powershell
python run.py setup
python run.py stage1
python run.py stage2
python run.py stage3
python run.py stage4
python run.py seedcheck
python run.py assets
python -m src.audit_assets
python run.py stage6
python tests/check_report.py
python tests/smoke_app.py
```

The HyperBlood.zip dataset archive has MD5 fb0eb022d05c90b0781550d9759a8f49, as listed on its Zenodo record. The checksum of submission.zip is in submission.zip.sha256. The manifests record SHA-256 input hashes and configuration. The table gives the source revisions recorded at execution.

| Manifest | Source commit |
| --- | --- |
| [results/stage1/spectra.json](results/stage1/spectra.json) | 39be44dd86 |
| [results/stage2/manifest.json](results/stage2/manifest.json) | 6e0c370845 |
| [results/stage3/manifest.json](results/stage3/manifest.json) | 478afba3ed |
| [results/stage4/manifest.json](results/stage4/manifest.json) | 6aff7004bc |
| [results/app_assets/manifest.json](results/app_assets/manifest.json) | 80f427545b |
| [results/stage6/mask_manifest.json](results/stage6/mask_manifest.json) | 0c60b26454 |
| [results/stage7/manifest.json](results/stage7/manifest.json) | 9c0c3301ee |

<!-- sources -->
Sources — [results/stage6/sources.json](results/stage6/sources.json), [results/stage3/manifest.json](results/stage3/manifest.json), [results/stage4/manifest.json](results/stage4/manifest.json), [results/stage6/manifest.json](results/stage6/manifest.json).

## References

- Michał Romaszewski, Przemysław Głomb, Arkadiusz Sochan, Michał Cholewa. *A Dataset for Evaluating Blood Detection in Hyperspectral Images*. [arXiv:2008.10254](https://arxiv.org/abs/2008.10254). Acquisition description and Table 1.
- Michał Romaszewski, Przemysław Głomb, Arkadiusz Sochan, Michał Cholewa. *A Dataset for Evaluating Blood Detection in Hyperspectral Images*. HyperBlood dataset. [Zenodo DOI 10.5281/zenodo.3984905](https://doi.org/10.5281/zenodo.3984905). [Licence as recorded on Zenodo](https://zenodo.org/records/3984905).
- Michał Romaszewski, Przemysław Głomb, Arkadiusz Sochan, Michał Cholewa. *A Dataset for Evaluating Blood Detection in Hyperspectral Images*. Forensic Science International, 2021. Volume/pages [to be completed from publisher page]. [DOI 10.1016/j.forsciint.2021.110701](https://doi.org/10.1016/j.forsciint.2021.110701).
- Książek K, Romaszewski M, Głomb P, Grabowski B, Cholewa M. Blood stain classification with hyperspectral imaging and deep neural networks. *Sensors* 20(22):6666, 2020. [DOI 10.3390/s20226666](https://doi.org/10.3390/s20226666).
- Bremmer RH, de Bruin DM, de Joode M, Buma WJ, van Leeuwen TG, Aalders MCG. Biphasic oxidation of oxy-hemoglobin in bloodstains. *PLoS ONE* 6(7):e21845, 2011. [DOI 10.1371/journal.pone.0021845](https://doi.org/10.1371/journal.pone.0021845).
- Edelman G, van Leeuwen TG, Aalders MCG. Hyperspectral imaging for the age estimation of blood stains at the crime scene. *Forensic Science International* 223(1–3):72–77, 2012. [DOI 10.1016/j.forsciint.2012.08.003](https://doi.org/10.1016/j.forsciint.2012.08.003).

Project brief: MR.ACKER, Forensic Machine Learning Research Handbook, Premium Edition (Project 2). An educational publication whose projects are described as prototypes, not certified forensic products.

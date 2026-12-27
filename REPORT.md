# HSI Bloodstain Age Estimator

## Sampling and uncertainty

The [Stage 2 run](results/stage2/manifest.json) covers 14 images. The effective sample size for image-level analysis is 14 images overall, with 13 SOC710 images in the main analysis and F(2k) reserved for a separate camera test. Repeated acquisitions share scenes and specimens, so even these images cannot be assumed independent. Pixels within an image are subsamples. Any uncertainty estimate must resample whole images or image groups, never individual pixels.

## Exploratory PCA

The [PCA diagnostic](results/stage2/pca.png) uses 20,098 class-1 pixels from the SOC710 images, sampled without replacement at 1,546 pixels per image. PCA used mean-centered, median-normalized spectra without scaling individual bands. The first two components explain 75.42% of sampled spectral variance.

The early-age images span widely separated regions. B(1) and C(1) lie toward positive PC1, while D(1) lies toward negative PC1. The F series shifts with age, but the older images overlap, especially the 7-day and 21-day groups. Scene differences are more apparent than distinct age clusters. Scene and age are confounded, and this plot cannot establish age prediction accuracy.

The diagnostic axes use all main images and are excluded from predictive preprocessing. No model or uncertainty interval has been fitted.

## Camera comparison

The maximum absolute difference between the distributed F(2k) wavelengths and SOC710 indices 5–120 was 0 nm. Removing F(2k) indices 43–45 left the same 113 wavelengths as SOC710. Each sampled spectrum was divided by its median after selection. No interpolation was performed in this project.

The [separate projection](results/stage2/projection.png) uses the center and axes fitted on SOC710 alone. In the PC1–PC2 plane, the Euclidean distance between the F(2k) and F(2) image centroids was 0.0511. The median across 18 different-age pairs from the same SOC710 scene was 1.2771. The camera pair distance was 4.00% of that median. This single comparison cannot establish camera interchangeability.

## Spectral features

The default features are the median-normalized bands. The [shape plots](results/stage2/shapes.png) divide the sampled image means by their values at 799.1135 nm for display only.

Depth equals one minus reflectance divided by the straight-line continuum at the target wavelength. The first window contains 8 retained bands from 522.1515 to 557.8901 nm, with a target of 542.5422 nm. The second contains 9 from 557.8901 to 599.0476 nm, with a target of 578.4270 nm. Only the endpoints define each continuum.

Both mean depths decrease with age within F and E. Scene differences remain large. For example, the mean depth near 578 nm for E(1) was 0.1358, below F(21) at 0.1556. As with the raw PCA, these features show within-scene trends without a common age ordering across scenes. Predictive comparison awaits grouped validation.

The [per-image diagnostic](results/stage2/image_checks.csv) reports the midpoint of the steepest adjacent pair on the mean spectrum between 580 and 700 nm. Slopes spanning removed bands were excluded. A(1) and F(21) peaked next to the gap, so all their red-edge features were masked. Individual gap-adjacent pixel peaks were also masked in other images. This leaves 4,018 missing red-edge entries in the main table and 8 in the separate table. The reliability flag is for quality control only. B(1) and C(1) peaked at the last evaluated interval, so the upper search boundary merits caution.

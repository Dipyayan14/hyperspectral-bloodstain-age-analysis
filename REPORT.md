# HSI Bloodstain Age Estimator

## Sampling and uncertainty

The [Stage 2 run](results/stage2/manifest.json) covers 14 images. The effective sample size for image-level analysis is 14 images overall, with 13 SOC710 images in the main analysis and F(2k) reserved for a separate camera test. Repeated acquisitions share scenes and specimens, so even these images cannot be assumed independent. Pixels within an image are subsamples. Any uncertainty estimate must resample whole images or image groups, never individual pixels.

## Exploratory PCA

The [PCA diagnostic](results/stage2/pca.png) uses 20,098 class-1 pixels from the SOC710 images, sampled without replacement at 1,546 pixels per image. PCA used mean-centered, median-normalized spectra without scaling individual bands. The first two components explain 75.42% of sampled spectral variance.

The early-age images span widely separated regions. B(1) and C(1) lie toward positive PC1, while D(1) lies toward negative PC1. The F series shifts with age, but the older images overlap, especially the 7-day and 21-day groups. Scene differences are more apparent than distinct age clusters. Scene and age are confounded, and this plot cannot establish age prediction accuracy.

The diagnostic axes use all main images and are excluded from predictive preprocessing. No model or uncertainty interval has been fitted.

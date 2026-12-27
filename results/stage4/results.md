# Stage 4 closing analyses

All models and folds use the frozen Stage 3 design. The primary run uses 256 training pixels per image. All-pixel results are a sensitivity check. See the [run manifest](manifest.json).

## Binary RandomForest on raw bands

Each cell gives the percentage of pixels classified fresh, the image prediction and whether it was correct. Each evaluated image contributes one decision. Pixel fractions are not confidence estimates.

| Image | True | LOSO 256 | LOSO all | LOIO 256 | LOIO all |
|---|---|---|---|---|---|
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

| Split | Budget | Scenes | Correct | Accuracy | Balanced accuracy | Misclassified |
|---|---|---|---|---|---|---|
| LOSO | 256 | overall | 12/13 | 92.31% | 93.75% | D(1) |
| LOSO | 256 | A–D | 3/4 | 75.00% | Fresh only | D(1) |
| LOSO | 256 | E+F | 9/9 | 100.00% | 100.00% | None |
| LOSO | all | overall | 11/13 | 84.62% | 83.75% | D(1), E(7) |
| LOSO | all | A–D | 3/4 | 75.00% | Fresh only | D(1) |
| LOSO | all | E+F | 8/9 | 88.89% | 90.00% | E(7) |
| LOIO | 256 | overall | 11/13 | 84.62% | 87.50% | D(1), E(1) |
| LOIO | all | overall | 11/13 | 84.62% | 87.50% | D(1), E(1) |

A–D contain only fresh examples. Their accuracy measures fresh recall alone. Scene E and F acquisitions share samples, so image counts overstate independent evidence.

## LOSO training-label permutation test

Observed image balanced accuracy was **93.75%**. In 500 replicates, 7 reached or exceeded the observed score. The one-sided Monte Carlo p-value was **0.015968**, using (exceedances + 1) / (replicates + 1). The null median was 43.75%.

Each replicate independently permuted whole training-image labels within each held-out scene fold. Class counts, pixel IDs, forest settings, tree seed and true test labels stayed fixed. Identical assignments within a fold reused deterministic predictions. The score pools image predictions across folds. This conditional test describes the training-label shuffle scheme. Shared samples, overlapping training sets and selection of this analysis after Stage 3 limit interpretation. It cannot establish performance on new donors.

![Permutation scores](permutation.png)

## Binary camera tests

Both images are aged. Test i trains on all SOC710 images. Test ii removes F(2). F(2k) never enters training.

| Test | Budget | Image | Fresh votes | Fresh fraction | Prediction |
|---|---|---|---|---|---|
| camera_i | 256 | F(2k) | 4/1546 | 0.26% | aged |
| camera_i | all | F(2k) | 16/1546 | 1.03% | aged |
| camera_ii | 256 | F(2) | 27/1546 | 1.75% | aged |
| camera_ii | 256 | F(2k) | 15/1546 | 0.97% | aged |
| camera_ii | all | F(2) | 36/1546 | 2.33% | aged |
| camera_ii | all | F(2k) | 198/1546 | 12.81% | aged |

## Regression on raw spectra

Multiplicative fold-error is exp(median(abs(log(predicted / true)))) over image predictions. A value of 1 means exact agreement. MAEs are hours. Group sizes are shown in parentheses. See [regression.csv](regression.csv) for all protocols and age-specific fold-errors.

### LOSO

| Model | Fold-error | 1–6 h (8) | 2 d (1) | 7 d (2) | 21 d (2) | overall (13) |
|---|---|---|---|---|---|---|
| RandomForest | 1.237× | 4.69 | 4.70 | 111.33 | 407.41 | 83.05 |
| SVR | 2.299× | 3.56 | 27.12 | 143.59 | 463.30 | 97.65 |
| PLS | 2.423× | 16.37 | 38.33 | 363.09 | 600.71 | 161.30 |
| Median baseline | 1.750× | 1.46 | 43.67 | 163.75 | 499.75 | 106.34 |

### LOIO

| Model | Fold-error | 1–6 h (8) | 2 d (1) | 7 d (2) | 21 d (2) | overall (13) |
|---|---|---|---|---|---|---|
| RandomForest | 1.877× | 10.82 | 98.88 | 58.95 | 392.83 | 83.77 |
| SVR | 1.957× | 6.76 | 45.96 | 63.56 | 359.15 | 72.73 |
| PLS | 3.174× | 14.48 | 19.12 | 115.01 | 441.02 | 95.92 |
| Median baseline | 1.750× | 1.66 | 43.50 | 163.50 | 499.50 | 106.37 |

### LEAKY_INVALID

| Model | Fold-error | 1–6 h (8) | 2 d (1) | 7 d (2) | 21 d (2) | overall (13) |
|---|---|---|---|---|---|---|
| RandomForest | 1.085× | 0.98 | 14.90 | 29.89 | 241.70 | 43.54 |
| SVR | 1.086× | 0.91 | 22.20 | 24.24 | 229.74 | 41.34 |
| PLS | 2.008× | 5.46 | 16.11 | 98.26 | 394.77 | 80.45 |
| Median baseline | 1.557× | 1.15 | 43.33 | 163.33 | 499.33 | 105.99 |

![Age prediction scatter](age_scatter.png)

## Protocol comparison

LEAKY shares images across training and testing. Its scores are invalid for generalization. The grouped four-class results omit F(2) because the 2-day class is absent from its training folds.

![Protocol comparison](protocols.png)

# Stage 3 baseline results

Generated from [run metadata](manifest.json) at source revision `478afba3ed34a8b19a90926896abe9e698833568`. See the [analysis plan](../../STAGE3.md) for model and scoring definitions.

**LOSO is primary. Intervals from 13 images or fewer are wide and unstable.** The image intervals resample held-out image predictions, stratified by true class for classification. The cluster intervals resample complete scenes. Neither refits models. Singleton classes and constant predictions can produce collapsed intervals. LEAKY results are invalid for generalization.

Each table reports pooled image scores. Positive deterioration means worse performance under LOSO. For regression this is LOSO minus LOIO in hours. For classification it is LOIO minus LOSO in balanced accuracy units. The shuffled RF control shows its median and empirical 5th–95th percentiles across image-label permutations.

## A · Log-age regression

Lower MAE in hours is better.

| Inputs | Model | Images | LOSO | 95% image | 95% scene | LOIO | Deterioration | LEAKY invalid | Median fold MAE |
|---|---|---|---|---|---|---|---|---|---|
| raw | geometric_mean | 13 | 109.7780 | 26.0555 to 209.1504 | 15.1791 to 167.9540 | 111.2547 | -1.4767 | 108.6150 | 16.0549 |
| raw | median_hours | 13 | 106.3350 | 20.4022 to 211.1195 | 1.3900 to 166.4121 | 106.3654 | -0.0304 | 105.9877 | 2.0000 |
| raw | PLS | 13 | 161.2956 | 49.1840 to 309.7415 | 6.7514 to 346.3465 | 95.9245 | 65.3711 | 80.4530 | 15.8976 |
| raw | RBF | 13 | 97.6467 | 17.8452 to 194.7107 | 3.7084 to 158.4342 | 72.7271 | 24.9196 | 41.3393 | 10.3120 |
| raw | RF | 13 | 83.0503 | 15.6744 to 170.2656 | 5.7275 to 142.6962 | 83.7660 | -0.7157 | 43.5356 | 16.2872 |
| depths | geometric_mean | 13 | 109.7780 | 26.0555 to 209.1504 | 15.1791 to 167.9540 | 111.2547 | -1.4767 | 108.6150 | 16.0549 |
| depths | median_hours | 13 | 106.3350 | 20.4022 to 211.1195 | 1.3900 to 166.4121 | 106.3654 | -0.0304 | 105.9877 | 2.0000 |
| depths | PLS | 13 | 111.7439 | 31.0820 to 211.8065 | 24.9644 to 168.9816 | 112.1402 | -0.3963 | 107.0637 | 35.9015 |
| depths | RBF | 13 | 115.3359 | 34.0134 to 219.2050 | 24.1441 to 174.5975 | 115.2921 | 0.0438 | 103.0193 | 48.8761 |
| depths | RF | 13 | 114.6746 | 32.7894 to 216.4435 | 25.6982 to 172.8124 | 111.5744 | 3.1002 | 103.6940 | 32.1017 |
| raw_depths | geometric_mean | 13 | 109.7780 | 26.0555 to 209.1504 | 15.1791 to 167.9540 | 111.2547 | -1.4767 | 108.6150 | 16.0549 |
| raw_depths | median_hours | 13 | 106.3350 | 20.4022 to 211.1195 | 1.3900 to 166.4121 | 106.3654 | -0.0304 | 105.9877 | 2.0000 |
| raw_depths | PLS | 13 | 136.8970 | 45.1653 to 251.2549 | 6.5140 to 265.9836 | 96.1464 | 40.7505 | 81.4710 | 14.8102 |
| raw_depths | RBF | 13 | 98.5467 | 18.6167 to 195.6277 | 3.7417 to 158.2023 | 72.8162 | 25.7304 | 41.0623 | 10.4029 |
| raw_depths | RF | 13 | 88.2981 | 20.7125 to 174.5299 | 10.9091 to 142.9874 | 87.1554 | 1.1427 | 45.3449 | 31.9938 |
| edge_exploratory | geometric_mean | 11 | 83.5217 | 14.6241 to 183.0985 | 12.2919 to 182.0703 | 84.6236 | -1.1019 | 82.1600 | 13.6528 |
| edge_exploratory | median_hours | 11 | 80.0695 | 9.0090 to 181.6013 | 1.3180 to 181.3359 | 80.1364 | -0.0668 | 79.7582 | 2.2500 |
| edge_exploratory | PLS | 11 | 87.7458 | 20.8437 to 185.0634 | 25.9114 to 184.3179 | 89.4664 | -1.7206 | 83.1365 | 41.7794 |
| edge_exploratory | RBF | 11 | 80.3533 | 11.4607 to 180.2526 | 2.8032 to 179.0419 | 85.6960 | -5.3427 | 69.3768 | 12.2609 |
| edge_exploratory | RF | 11 | 81.3993 | 13.4315 to 179.8145 | 9.3999 to 178.8690 | 87.1632 | -5.7639 | 73.9018 | 18.8097 |

### Shuffled training labels

| Inputs | Protocol | Seeds | Median | 5th–95th |
|---|---|---|---|---|
| raw | LOSO | 20 | 120.7008 | 107.6419 to 134.5124 |
| raw | LOIO | 20 | 118.4425 | 102.0713 to 143.1646 |
| raw | LEAKY_INVALID | 20 | 139.8673 | 107.5098 to 158.3155 |
| depths | LOSO | 20 | 109.8343 | 106.4182 to 112.6825 |
| depths | LOIO | 20 | 112.0466 | 107.6672 to 121.8013 |
| depths | LEAKY_INVALID | 20 | 111.5468 | 105.5480 to 122.6984 |
| raw_depths | LOSO | 20 | 120.1676 | 107.6096 to 134.4981 |
| raw_depths | LOIO | 20 | 117.0188 | 100.7711 to 141.7671 |
| raw_depths | LEAKY_INVALID | 20 | 140.1421 | 107.1519 to 158.9815 |
| edge_exploratory | LOSO | 20 | 81.7311 | 79.7737 to 94.6903 |
| edge_exploratory | LOIO | 20 | 84.4617 | 82.4994 to 89.2725 |
| edge_exploratory | LEAKY_INVALID | 20 | 83.4597 | 76.7921 to 94.0724 |

### Raw-band training budget sensitivity

| Family | LOIO fixed | LOIO all | LOSO fixed | LOSO all |
|---|---|---|---|---|
| RBF | 72.7271 | 72.3038 | 97.6467 | 97.6891 |
| RF | 83.7660 | 85.2621 | 83.0503 | 85.9933 |

### Camera check on raw spectra

| Budget | Test | Model | Image | Observed | Predicted |
|---|---|---|---|---|---|
| fixed | camera_i | geometric_mean | F(2k) | 48.0 | 16.8282 |
| fixed | camera_i | median_hours | F(2k) | 48.0 | 4.6700 |
| fixed | camera_i | PLS | F(2k) | 48.0 | 20.3137 |
| fixed | camera_i | RBF | F(2k) | 48.0 | 69.7188 |
| fixed | camera_i | RF | F(2k) | 48.0 | 51.4827 |
| fixed | camera_ii | geometric_mean | F(2) | 48.0 | 15.4207 |
| fixed | camera_ii | geometric_mean | F(2k) | 48.0 | 15.4207 |
| fixed | camera_ii | median_hours | F(2) | 48.0 | 4.5000 |
| fixed | camera_ii | median_hours | F(2k) | 48.0 | 4.5000 |
| fixed | camera_ii | PLS | F(2) | 48.0 | 28.8850 |
| fixed | camera_ii | PLS | F(2k) | 48.0 | 18.0112 |
| fixed | camera_ii | RBF | F(2) | 48.0 | 93.9551 |
| fixed | camera_ii | RBF | F(2k) | 48.0 | 103.3838 |
| fixed | camera_ii | RF | F(2) | 48.0 | 146.8825 |
| fixed | camera_ii | RF | F(2k) | 48.0 | 98.3491 |
| all | camera_i | RBF | F(2k) | 48.0 | 52.7790 |
| all | camera_ii | RBF | F(2) | 48.0 | 91.6928 |
| all | camera_ii | RBF | F(2k) | 48.0 | 91.1800 |
| all | camera_i | RF | F(2k) | 48.0 | 52.3997 |
| all | camera_ii | RF | F(2) | 48.0 | 152.6053 |
| all | camera_ii | RF | F(2k) | 48.0 | 63.6341 |

## B · Four age classes

Higher balanced accuracy is better.

No held-out 2-day image can be scored in honest validation. The primary feature sets therefore measure recall across three observed classes. The red-edge subset also loses the 21-day class from scoring. These scores do not establish four-class generalization.

| Inputs | Model | Images | LOSO | 95% image | 95% scene | LOIO | Deterioration | LEAKY invalid |
|---|---|---|---|---|---|---|---|---|
| raw | majority | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.3333 | -0.0000 | 0.2500 |
| raw | PLS | 12 | 0.4167 | 0.1667 to 0.6667 | 0.2500 to 0.8333 | 0.2917 | -0.1250 | 0.2500 |
| raw | RBF | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.2917 | -0.0417 | 1.0000 |
| raw | RF | 12 | 0.5000 | 0.3333 to 0.6667 | 0.3333 to 1.0000 | 0.3333 | -0.1667 | 0.8750 |
| depths | majority | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.3333 | -0.0000 | 0.2500 |
| depths | PLS | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.3333 | -0.0000 | 0.2500 |
| depths | RBF | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.3333 | -0.0000 | 0.2500 |
| depths | RF | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.3333 | -0.0000 | 0.2500 |
| raw_depths | majority | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.3333 | -0.0000 | 0.2500 |
| raw_depths | PLS | 12 | 0.4167 | 0.1667 to 0.6667 | 0.2500 to 0.8333 | 0.2917 | -0.1250 | 0.2500 |
| raw_depths | RBF | 12 | 0.3333 | 0.3333 to 0.3333 | 0.3333 to 1.0000 | 0.2917 | -0.0417 | 1.0000 |
| raw_depths | RF | 12 | 0.6667 | 0.3333 to 1.0000 | 0.6667 to 1.0000 | 0.3333 | -0.3333 | 1.0000 |
| edge_exploratory | majority | 9 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.5000 | -0.0000 | 0.2500 |
| edge_exploratory | PLS | 9 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.5000 | -0.0000 | 0.2500 |
| edge_exploratory | RBF | 9 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.4286 | -0.0714 | 0.3393 |
| edge_exploratory | RF | 9 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.4286 | -0.0714 | 0.3750 |

### Shuffled training labels

| Inputs | Protocol | Seeds | Median | 5th–95th |
|---|---|---|---|---|
| raw | LOSO | 20 | 0.2500 | 0.1667 to 0.3354 |
| raw | LOIO | 20 | 0.3333 | 0.1667 to 0.4646 |
| raw | LEAKY_INVALID | 20 | 0.1562 | 0.1250 to 0.5938 |
| depths | LOSO | 20 | 0.3333 | 0.3333 to 0.3333 |
| depths | LOIO | 20 | 0.3333 | 0.2479 to 0.3333 |
| depths | LEAKY_INVALID | 20 | 0.2188 | 0.1859 to 0.2500 |
| raw_depths | LOSO | 20 | 0.2500 | 0.1667 to 0.3333 |
| raw_depths | LOIO | 20 | 0.3333 | 0.1667 to 0.5042 |
| raw_depths | LEAKY_INVALID | 20 | 0.1562 | 0.1250 to 0.5641 |
| edge_exploratory | LOSO | 20 | 0.5000 | 0.2821 to 0.6071 |
| edge_exploratory | LOIO | 20 | 0.5000 | 0.3536 to 0.5000 |
| edge_exploratory | LEAKY_INVALID | 20 | 0.2143 | 0.1786 to 0.2545 |

### Raw-band training budget sensitivity

| Family | LOIO fixed | LOIO all | LOSO fixed | LOSO all |
|---|---|---|---|---|
| RF | 0.3333 | 0.2917 | 0.5000 | 0.6667 |
| PLS | 0.2917 | 0.2917 | 0.4167 | 0.4167 |

### Camera check on raw spectra

Test ii has no 2-day class in training. Both images are skipped.

| Budget | Test | Model | Image | Observed | Predicted |
|---|---|---|---|---|---|
| fixed | camera_i | majority | F(2k) | 2d | 1-6h |
| fixed | camera_i | PLS | F(2k) | 2d | 1-6h |
| fixed | camera_i | RBF | F(2k) | 2d | 2d |
| fixed | camera_i | RF | F(2k) | 2d | 2d |
| all | camera_i | RF | F(2k) | 2d | 2d |
| all | camera_i | PLS | F(2k) | 2d | 1-6h |

## C · Fresh versus aged

Higher balanced accuracy is better.

| Inputs | Model | Images | LOSO | 95% image | 95% scene | LOIO | Deterioration | LEAKY invalid |
|---|---|---|---|---|---|---|---|---|
| raw | majority | 13 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.5000 | -0.0000 | 0.5000 |
| raw | PLS | 13 | 0.5750 | 0.3125 to 0.8375 | 0.3750 to 0.9167 | 0.7750 | 0.2000 | 0.8375 |
| raw | RBF | 13 | 0.6000 | 0.5000 to 0.8000 | 0.5000 to 1.0000 | 0.9375 | 0.3375 | 1.0000 |
| raw | RF | 13 | 0.9375 | 0.8125 to 1.0000 | 0.6667 to 1.0000 | 0.8750 | -0.0625 | 1.0000 |
| depths | majority | 13 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.5000 | -0.0000 | 0.5000 |
| depths | PLS | 13 | 0.4375 | 0.3125 to 0.5000 | 0.2500 to 0.8333 | 0.3750 | -0.0625 | 0.5375 |
| depths | RBF | 13 | 0.3125 | 0.1250 to 0.4375 | 0.0833 to 0.5000 | 0.3125 | -0.0000 | 0.7000 |
| depths | RF | 13 | 0.3750 | 0.1875 to 0.5000 | 0.1667 to 0.6667 | 0.3750 | -0.0000 | 0.7000 |
| raw_depths | majority | 13 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.5000 | -0.0000 | 0.5000 |
| raw_depths | PLS | 13 | 0.5750 | 0.3125 to 0.8375 | 0.3750 to 0.9167 | 0.7750 | 0.2000 | 0.7375 |
| raw_depths | RBF | 13 | 0.6000 | 0.5000 to 0.8000 | 0.5000 to 1.0000 | 0.9375 | 0.3375 | 1.0000 |
| raw_depths | RF | 13 | 0.7375 | 0.4750 to 0.9375 | 0.5000 to 0.8333 | 0.8750 | 0.1375 | 1.0000 |
| edge_exploratory | majority | 11 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.5000 | -0.0000 | 0.5000 |
| edge_exploratory | PLS | 11 | 0.3571 | 0.2143 to 0.5000 | 0.1000 to 0.5000 | 0.3571 | -0.0000 | 0.5000 |
| edge_exploratory | RBF | 11 | 0.5000 | 0.5000 to 0.5000 | 0.5000 to 1.0000 | 0.6786 | 0.1786 | 0.6786 |
| edge_exploratory | RF | 11 | 0.4286 | 0.2857 to 0.5000 | 0.2839 to 0.8000 | 0.4821 | 0.0536 | 0.6786 |

### Shuffled training labels

| Inputs | Protocol | Seeds | Median | 5th–95th |
|---|---|---|---|---|
| raw | LOSO | 20 | 0.3750 | 0.2500 to 0.6394 |
| raw | LOIO | 20 | 0.4437 | 0.1844 to 0.6881 |
| raw | LEAKY_INVALID | 20 | 0.4125 | 0.3094 to 0.7425 |
| depths | LOSO | 20 | 0.5000 | 0.3750 to 0.5137 |
| depths | LOIO | 20 | 0.4375 | 0.3125 to 0.5000 |
| depths | LEAKY_INVALID | 20 | 0.4375 | 0.3125 to 0.7019 |
| raw_depths | LOSO | 20 | 0.3438 | 0.2500 to 0.5781 |
| raw_depths | LOIO | 20 | 0.4437 | 0.1875 to 0.6881 |
| raw_depths | LEAKY_INVALID | 20 | 0.4125 | 0.3094 to 0.7425 |
| edge_exploratory | LOSO | 20 | 0.5000 | 0.3536 to 0.6071 |
| edge_exploratory | LOIO | 20 | 0.4286 | 0.3536 to 0.6107 |
| edge_exploratory | LEAKY_INVALID | 20 | 0.4286 | 0.2616 to 0.6821 |

### Raw-band training budget sensitivity

| Family | LOIO fixed | LOIO all | LOSO fixed | LOSO all |
|---|---|---|---|---|
| RBF | 0.9375 | 0.8750 | 0.6000 | 0.5375 |
| RF | 0.8750 | 0.8750 | 0.9375 | 0.8375 |

### Camera check on raw spectra

| Budget | Test | Model | Image | Observed | Predicted |
|---|---|---|---|---|---|
| fixed | camera_i | majority | F(2k) | aged | fresh |
| fixed | camera_i | PLS | F(2k) | aged | aged |
| fixed | camera_i | RBF | F(2k) | aged | aged |
| fixed | camera_i | RF | F(2k) | aged | aged |
| fixed | camera_ii | majority | F(2) | aged | fresh |
| fixed | camera_ii | majority | F(2k) | aged | fresh |
| fixed | camera_ii | PLS | F(2) | aged | fresh |
| fixed | camera_ii | PLS | F(2k) | aged | fresh |
| fixed | camera_ii | RBF | F(2) | aged | aged |
| fixed | camera_ii | RBF | F(2k) | aged | aged |
| fixed | camera_ii | RF | F(2) | aged | aged |
| fixed | camera_ii | RF | F(2k) | aged | aged |
| all | camera_i | RBF | F(2k) | aged | aged |
| all | camera_ii | RBF | F(2) | aged | aged |
| all | camera_ii | RBF | F(2k) | aged | aged |
| all | camera_i | RF | F(2k) | aged | aged |
| all | camera_ii | RF | F(2) | aged | aged |
| all | camera_ii | RF | F(2k) | aged | aged |

## Scene dominance check

This predicts scene, not age. LOIO is restricted to held-out images from E and F. LOSO cannot predict an unseen scene label.

| Protocol | Model | Level | Images | Balanced accuracy |
|---|---|---|---|---|
| LOIO | majority | image | 9 | 0.5000 |
| LOIO | majority | pixel | 9 | 0.5000 |
| LOIO | RF | image | 9 | 0.8333 |
| LOIO | RF | pixel | 9 | 0.7343 |
| LEAKY_INVALID | majority | image | 13 | 0.1667 |
| LEAKY_INVALID | majority | pixel | 13 | 0.1667 |
| LEAKY_INVALID | RF | image | 13 | 1.0000 |
| LEAKY_INVALID | RF | pixel | 13 | 0.7786 |

## Exploratory red-edge coverage

Masking is nonrandom. It removes slopes touching the excluded wavelength gap and masks whole images when their mean slope peaks there. The surviving pixels are a selected subset. No replacement, imputation or missingness indicator is used. Each eligible image requires at least 128 valid pixels in its training draw or held-out sample as applicable. See [fold counts](coverage.csv) and [all exclusions](skipped.csv).

| Image | Valid draw | Valid held-out | Masked | Dropped |
|---|---|---|---|---|
| A(1) | 0 | 0 | 100.00% | True |
| B(1) | 237 | 1433 | 7.31% | False |
| C(1) | 249 | 1488 | 3.75% | False |
| D(1) | 247 | 1506 | 2.59% | False |
| E(1) | 228 | 1384 | 10.48% | False |
| E(21) | 251 | 1504 | 2.72% | False |
| E(7) | 252 | 1501 | 2.91% | False |
| F(1) | 224 | 1374 | 11.13% | False |
| F(1a) | 250 | 1507 | 2.52% | False |
| F(1s) | 255 | 1542 | 0.26% | False |
| F(2) | 243 | 1454 | 5.95% | False |
| F(21) | 0 | 0 | 100.00% | True |
| F(2k) | external | 1538 | 0.52% | False |
| F(7) | 230 | 1387 | 10.28% | False |

## Full-spectrum distances

| First | Second | Euclidean distance |
|---|---|---|
| F(2k) | F(2) | 0.4112 |
| F(7) | F(21) | 0.3841 |
| F(2) | F(7) | 0.4140 |

The [metrics table](metrics.csv) contains secondary pixel scores, confusion matrices and per-seed results. See [per-image predictions](per_image.csv), [fold scores](per_fold.csv), [all camera predictions](camera.csv), [pre-repeat ranking](sensitivity_selection.csv) and [PLS component choices](pls_components.csv).

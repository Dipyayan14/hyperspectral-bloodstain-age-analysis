"""Read distributed HyperBlood ENVI pairs in original row/column coordinates."""
from pathlib import Path

import numpy as np
from spectral.io import envi

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/extracted/HyperBlood"


class Cube:
    def __init__(self, row, config):
        self.code = row["code"]
        self.external = self.code == config["cross_instrument"]["code"]
        rule = config["cross_instrument" if self.external else "soc710"]
        header = DATA / "data" / row["filename"]
        image = envi.open(str(header), str(header.with_suffix(".float")))
        self.raw = image.open_memmap(interleave="bip", writable=False)
        self.nm = np.asarray(image.bands.centers, dtype=float)
        if (self.raw.shape[2] != rule["bands"] or self.nm.size != rule["bands"]
                or not np.all(np.diff(self.nm) > 0)):
            raise ValueError(f"Unexpected bands or wavelength order for {self.code}")
        self.drop = np.asarray(rule["drop_indices"], dtype=int)
        if self.external and self.drop.size:
            raise ValueError("F(2k) must retain its distributed bands")
        self.keep = np.delete(np.arange(self.nm.size), self.drop)
        self.waves = self.nm[self.keep]
        with np.load(DATA / "anno" / (header.stem + ".npz"), allow_pickle=False) as z:
            gt = z["gt"]
        if gt.shape != self.raw.shape[:2]:
            raise ValueError(f"Annotation shape mismatch for {self.code}")
        self.exclude = rule.get("exclude_row")
        self.rows = np.arange(len(gt))
        if self.exclude is not None:
            self.rows = np.delete(self.rows, self.exclude)
        self.labels = gt[self.rows]
        blood = config["blood_class"]
        self.before = int(np.count_nonzero(gt == blood))
        y, x = np.nonzero(self.labels == blood)
        self.coords = (self.rows[y], x)
        self.removed = self.before - len(y)
        self.pixel_ids = self.coords[0] * gt.shape[1] + x

    def normalized(self, y, x, *, indices=None):
        """Read original coordinates, rejecting excluded rows before indexing."""
        if not np.isin(y, self.rows).all():
            raise ValueError("Excluded or invalid sensor row")
        spectra = self.raw[y, x][:, self.keep if indices is None else indices].astype(np.float64)
        median = np.median(spectra, axis=1, keepdims=True)
        if not np.isfinite(spectra).all() or (median == 0).any():
            raise ValueError(f"Cannot normalize {self.code}: nonfinite data or zero median")
        return spectra / median

    def mean_blood(self, batch=2048):
        y, x = self.coords
        if not len(y):
            raise ValueError(f"No blood in {self.code}")
        total = np.zeros(len(self.keep))
        for start in range(0, len(y), batch):
            sl = slice(start, start + batch)
            values = self.normalized(y[sl], x[sl])
            if not np.allclose(np.median(values, axis=1), 1):
                raise ValueError(f"Median check failed for {self.code}")
            total += values.sum(axis=0)
        return total / len(y)

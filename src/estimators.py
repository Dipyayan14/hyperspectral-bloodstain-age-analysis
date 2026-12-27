"""Train-only transformations and fixed Stage 3 estimators."""
import numpy as np
from sklearn.cross_decomposition import PLSRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR


def fit_predict(name, x, y, test, task, cfg, components=None):
    regression = task == "A"
    target = np.log(y) if regression else y
    if name == "PLS":
        labels = np.unique(y)
        if not regression:
            target = (y[:,None] == labels).astype(float)
        estimator = PLSRegression(n_components=components, scale=True)
    elif name == "RBF":
        scaler = StandardScaler().fit(x)
        x, test = scaler.transform(x), scaler.transform(test)
        estimator = (SVR if regression else SVC)(**cfg["rbf"])
    elif name == "RF":
        estimator = (RandomForestRegressor if regression else RandomForestClassifier)(
            **cfg["forest"], random_state=cfg["seed"], n_jobs=1)
    else:
        raise ValueError(name)
    pred = estimator.fit(x, target).predict(test)
    if regression:
        result = np.exp(pred.ravel())
        if not np.isfinite(result).all():
            raise ValueError("Non-finite age prediction")
        return result
    if name == "PLS":
        return labels[pred.argmax(axis=1)]
    return pred

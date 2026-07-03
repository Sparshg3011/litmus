import json

import numpy as np
import pandas as pd
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

df = pd.read_csv("winequality-red.csv", sep=";")
X = df.drop(columns="quality").values
y = df["quality"].values.astype(float)

RUNS, FOLDS = 20, 5
accs, mads = [], []

for run in range(RUNS):
    kf = KFold(n_splits=FOLDS, shuffle=True, random_state=run)
    for train, test in kf.split(X):
        xs, ys = StandardScaler(), StandardScaler()
        X_tr = xs.fit_transform(X[train])
        y_tr = ys.fit_transform(y[train].reshape(-1, 1)).ravel()
        model = SVR(kernel="rbf", C=3, gamma=2**0.19)
        model.fit(X_tr, y_tr)
        pred = ys.inverse_transform(model.predict(xs.transform(X[test])).reshape(-1, 1)).ravel()
        err = np.abs(pred - y[test])
        accs.append(np.mean(err <= 0.5) * 100)
        mads.append(np.mean(err))
    print(f"run {run + 1}/{RUNS}: acc@0.5 so far {np.mean(accs):.1f}%")

print(f"accuracy T=0.5: {np.mean(accs):.1f}%  MAD: {np.mean(mads):.3f}")
json.dump(
    {"metric": "accuracy within tolerance T=0.5 (%)", "value": round(float(np.mean(accs)), 1)},
    open("result.json", "w"),
)

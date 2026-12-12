import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, confusion_matrix

VW, VH = 1366, 768
VP_AREA = VW * VH
HALF_DIAG = np.hypot(VW / 2, VH / 2)
EPS = 0.01

feat = pd.read_csv('features.csv', dtype={'id': str})
lab = pd.read_csv('labels.csv', dtype={'id': str})[['id', 'label']]
df = feat.merge(lab, on='id'); df = df[df['alt_type'] != 'none'].reset_index(drop=True)
y = df['label'].values

def feats(p):
    return pd.DataFrame({
        'A': np.log(df[p + '_area'] / VP_AREA),
        'CR': df[p + '_cr'].clip(upper=21),
        'F': df[p + '_font'] / df['page_font'],
        'S': df[p + '_sat'] - df['page_sat'],
        'Pos': 1 - np.hypot(df[p + '_cx'] - VW / 2, df[p + '_cy'] - VH / 2) / HALF_DIAG,
    })

acc, rej = feats('acc'), feats('rej')
both = pd.concat([acc, rej])
lo, hi = both.min(), both.max()
span = (hi - lo).replace(0, 1)
acc, rej = (acc - lo) / span, (rej - lo) / span

def metrics(y, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return dict(precision=p, recall=r, f1=f, fpr=fp / (fp + tn) if fp + tn else 0.0, tp=tp, fp=fp, fn=fn, tn=tn)

def best_threshold(s, y):
    best, thr = -1, s.min()
    for t in np.unique(s):
        f = f1_score(y, (s >= t).astype(int), zero_division=0)
        if f > best:
            best, thr = f, t
    return thr

def loo_fixed(score):
    pred = np.zeros(len(y), dtype=int)
    for i in range(len(y)):
        tr = np.arange(len(y)) != i
        pred[i] = int(score[i] >= best_threshold(score[tr], y[tr]))
    return pred

def loo_logistic(X):
    pred = np.zeros(len(y), dtype=int)
    for i in range(len(y)):
        tr = np.arange(len(y)) != i
        m = LogisticRegression(C=1.0, max_iter=1000).fit(X[tr], y[tr])
        pred[i] = int(m.predict(X[[i]])[0])
    return pred

P_acc, P_rej = acc.mean(axis=1).values, rej.mean(axis=1).values
results = {'Equal-weight D (ratio)': loo_fixed((P_acc + EPS) / (P_rej + EPS))}
for k in ['A', 'CR', 'F']:
    results[k + ' only (difference)'] = loo_fixed((acc[k] - rej[k]).values)
results['Learned weights (difference)'] = loo_logistic((acc - rej).values)

table = pd.DataFrame({name: metrics(y, p) for name, p in results.items()}).T
print(table.round(2))

m = LogisticRegression(C=1.0, max_iter=1000).fit((acc - rej).values, y)
print('learned weights:', dict(zip(acc.columns, m.coef_[0].round(2))))
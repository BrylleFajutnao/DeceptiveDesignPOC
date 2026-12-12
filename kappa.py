import pandas as pd
from sklearn.metrics import cohen_kappa_score

a = pd.read_csv('labels_a.csv', dtype={'id': str}).set_index('id')['label']
b = pd.read_csv('labels_b.csv', dtype={'id': str}).set_index('id')['label']
b = b.loc[a.index]
print('kappa', round(cohen_kappa_score(a, b), 2), 'raw agreement', round((a == b).mean(), 2))
"""特征标准化：Z-score 与 Min-Max，fit/transform 分离避免数据泄漏。"""

import numpy as np


class Biaozhunhua:
    """基类：保存训练集上拟合出的参数，只对验证集做 transform。"""

    mingcheng = 'jichu'

    def __init__(self):
        self.canshu = None

    def fit(self, X):
        raise NotImplementedError

    def transform(self, X):
        raise NotImplementedError

    def fit_transform(self, X):
        self.fit(X)
        return self.transform(X)

    def baocun(self) -> dict:
        return {'fangfa': self.mingcheng, 'canshu': self.canshu}

    @classmethod
    def zairu(cls, xiang: dict):
        lei = {'zscore': ZScoreBiaozhunhua,
               'minmax': MinMaxBiaozhunhua}.get(xiang.get('fangfa'))
        if lei is None:
            raise ValueError(f'未知的标准化方法：{xiang.get("fangfa")}')
        dui = lei()
        dui.canshu = xiang['canshu']
        return dui


class ZScoreBiaozhunhua(Biaozhunhua):
    mingcheng = 'zscore'

    def fit(self, X):
        X = np.asarray(X, dtype=float)
        self.canshu = {
            'junzhi': np.nanmean(X, axis=0).tolist(),
            'biaozhuncha': np.nanstd(X, axis=0).tolist(),
        }
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=float)
        mu = np.asarray(self.canshu['junzhi'])
        sd = np.asarray(self.canshu['biaozhuncha'])
        sd = np.where(sd < 1e-12, 1.0, sd)
        return (X - mu) / sd


class MinMaxBiaozhunhua(Biaozhunhua):
    mingcheng = 'minmax'

    def fit(self, X):
        X = np.asarray(X, dtype=float)
        self.canshu = {
            'zuixiao': np.nanmin(X, axis=0).tolist(),
            'zuida': np.nanmax(X, axis=0).tolist(),
        }
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=float)
        di = np.asarray(self.canshu['zuixiao'])
        gao = np.asarray(self.canshu['zuida'])
        fanwei = np.where(gao - di < 1e-12, 1.0, gao - di)
        return (X - di) / fanwei

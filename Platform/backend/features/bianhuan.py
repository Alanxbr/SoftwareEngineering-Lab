"""特征变换与选择：多项式、分箱、独热、对数、方差与相关性筛选。

所有函数只依赖 NumPy，输入 (n, d) 矩阵，输出新矩阵与新的字段名，
不修改原始数据，便于记录血缘。
"""

import itertools

import numpy as np


def duo_xiangshi(X, ziduan: list[str], jiaocha: bool = True):
    """二阶多项式特征：平方项与两两交叉项。"""
    X = np.asarray(X, dtype=float)
    n, d = X.shape
    lie = [X]
    ming = list(ziduan)
    for i in range(d):
        lie.append((X[:, i] ** 2).reshape(n, 1))
        ming.append(f'{ziduan[i]}^2')
    if jiaocha:
        for i, j in itertools.combinations(range(d), 2):
            lie.append((X[:, i] * X[:, j]).reshape(n, 1))
            ming.append(f'{ziduan[i]}*{ziduan[j]}')
    return np.hstack(lie), ming


def fanxiang(X, lie: int, bin_shu: int = 5) -> np.ndarray:
    """等宽分箱，返回箱编号（0 到 bin_shu-1）。"""
    if bin_shu < 2:
        raise ValueError('分箱数必须大于等于 2')
    X = np.asarray(X, dtype=float)
    zhi = X[:, lie]
    di, gao = float(np.nanmin(zhi)), float(np.nanmax(zhi))
    if gao - di < 1e-12:
        return np.zeros(len(zhi), dtype=float)
    bian = np.floor((zhi - di) / (gao - di) * bin_shu)
    return np.clip(bian, 0, bin_shu - 1)


def du_re(X, lie: list[int], ziduan: list[str]):
    """独热编码：按唯一取值生成 0/1 列，返回新矩阵与字段名。"""
    X = np.asarray(X, dtype=float)
    lie = [i for i in lie if 0 <= i < X.shape[1]]
    if not lie:
        return X.copy(), list(ziduan)
    jieguo = [X[:, [i for i in range(X.shape[1]) if i not in lie]]]
    ming = [z for i, z in enumerate(ziduan) if i not in lie]
    for i in lie:
        zhi = np.unique(X[:, i])
        for v in zhi:
            jieguo.append((X[:, i] == v).astype(float).reshape(-1, 1))
            ming.append(f'{ziduan[i]}={v:g}')
    return np.hstack(jieguo), ming


def duishu(X, lie: list[int]) -> np.ndarray:
    """log1p 变换；负值先截断到 0。"""
    X = np.array(X, dtype=float, copy=True)
    for i in lie:
        if 0 <= i < X.shape[1]:
            X[:, i] = np.log1p(np.maximum(X[:, i], 0.0))
    return X


def fangcha_xuanze(X, ziduan: list[str], yuzhi: float = 1e-8):
    """删除方差过小的特征（近似常量）。"""
    X = np.asarray(X, dtype=float)
    fangcha = np.nanvar(X, axis=0)
    baoliu = fangcha > yuzhi
    return X[:, baoliu], [z for z, k in zip(ziduan, baoliu) if k], \
        [z for z, k in zip(ziduan, baoliu) if not k]


def xiangguan_xuanze(X, y, ziduan: list[str], top_k: int = 5):
    """按与标签的绝对相关系数保留前 top_k 个特征。"""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if top_k < 1:
        raise ValueError('top_k 必须大于 0')
    zhong = X - np.nanmean(X, axis=0)
    biao = y - np.nanmean(y, axis=0)
    biao_sd = float(np.nanstd(biao)) or 1.0
    xiang = np.abs(np.nanmean(zhong * biao.reshape(-1, 1), axis=0)
                   / ((np.nanstd(X, axis=0) + 1e-12) * biao_sd))
    xiang = np.nan_to_num(xiang)
    shunxu = np.argsort(-xiang)
    baoliu = np.zeros(X.shape[1], dtype=bool)
    baoliu[shunxu[:min(top_k, X.shape[1])]] = True
    return X[:, baoliu], [z for z, k in zip(ziduan, baoliu) if k], \
        [{'ziduan': ziduan[int(i)], 'xiangguan': round(float(xiang[int(i)]), 6)}
         for i in shunxu if not baoliu[int(i)]]


def tezheng_ming(ziduan: list[str], fangfa: str) -> list[str]:
    """按变换方法生成新字段名，便于血缘展示。"""
    return [f'{z}_{fangfa}' for z in ziduan]

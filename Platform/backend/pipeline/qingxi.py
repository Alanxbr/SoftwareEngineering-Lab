"""数据清洗：缺失值、异常值与重复行。"""

import numpy as np


def _tianchong_zhi(lie: np.ndarray, fangshi: str, changliang: float):
    youxiao = lie[~np.isnan(lie)]
    if fangshi == 'changliang':
        return float(changliang)
    if len(youxiao) == 0:
        return 0.0
    if fangshi == 'junzhi':
        return float(np.mean(youxiao))
    if fangshi == 'zhongweishu':
        return float(np.median(youxiao))
    if fangshi == 'zhongshu':
        zhi, pin = np.unique(youxiao, return_counts=True)
        return float(zhi[np.argmax(pin)])
    raise ValueError(f'未知的填充方式：{fangshi}')


def tianchong_queshi(X, fangshi: str = 'junzhi',
                     changliang: float = 0.0) -> tuple[np.ndarray, dict]:
    """按列填充缺失值，返回新矩阵与每列使用的填充值。"""
    X = np.array(X, dtype=float, copy=True)
    tian = {}
    for i in range(X.shape[1]):
        zhi = _tianchong_zhi(X[:, i], fangshi, changliang)
        tian[i] = zhi
        X[np.isnan(X[:, i]), i] = zhi
    return X, tian


def _yi_chang_yuzhi(lie: np.ndarray, fangfa: str):
    youxiao = lie[~np.isnan(lie)]
    if len(youxiao) == 0:
        return None
    if fangfa == 'iqr':
        q1, q3 = np.percentile(youxiao, [25, 75])
        iqr = q3 - q1
        return float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)
    if fangfa == '3sigma':
        mu, sd = np.mean(youxiao), np.std(youxiao)
        return float(mu - 3 * sd), float(mu + 3 * sd)
    raise ValueError(f'未知的异常值方法：{fangfa}')


def jiancha_yichang(X, fangfa: str = 'iqr') -> dict:
    """返回每列的异常值数量与阈值。"""
    X = np.asarray(X, dtype=float)
    jieguo = {}
    for i in range(X.shape[1]):
        yuzhi = _yi_chang_yuzhi(X[:, i], fangfa)
        if yuzhi is None:
            jieguo[i] = {'shu': 0, 'yuzhi': None}
            continue
        di, gao = yuzhi
        lie = X[:, i]
        shu = int(np.sum((lie < di) | (lie > gao)))
        jieguo[i] = {'shu': shu, 'yuzhi': [di, gao]}
    return jieguo


def chuli_yichang(X, fangfa: str = 'iqr', celve: str = 'jieduan') -> np.ndarray:
    """异常值处理：jieduan 截断到阈值，shanchuu 删除所在行。"""
    X = np.array(X, dtype=float, copy=True)
    yuzhi = jiancha_yichang(X, fangfa)
    if celve == 'jieduan':
        for i, xiang in yuzhi.items():
            if xiang['yuzhi'] is None:
                continue
            di, gao = xiang['yuzhi']
            X[:, i] = np.clip(X[:, i], di, gao)
        return X
    if celve == 'shanchu':
        baoliu = np.ones(len(X), dtype=bool)
        for i, xiang in yuzhi.items():
            if xiang['yuzhi'] is None:
                continue
            di, gao = xiang['yuzhi']
            baoliu &= ~((X[:, i] < di) | (X[:, i] > gao))
        return X[baoliu]
    raise ValueError(f'未知的异常值处理策略：{celve}')


def quchong(X, y=None) -> tuple:
    """按特征行去重，保留首次出现。"""
    X = np.asarray(X, dtype=float)
    _, suoyin = np.unique(X, axis=0, return_index=True)
    suoyin = np.sort(suoyin)
    if y is None:
        return X[suoyin]
    return X[suoyin], np.asarray(y)[suoyin]


def baogao_qingxi(X_yuan, X_ru) -> dict:
    """对比清洗前后，给出仍然缺失的数量。"""
    X_yuan = np.asarray(X_yuan, dtype=float)
    X_ru = np.asarray(X_ru, dtype=float)
    return {
        'yangben_qian': int(len(X_yuan)),
        'yangben_hou': int(len(X_ru)),
        'queshi_qian': int(np.isnan(X_yuan).sum()),
        'queshi_hou': int(np.isnan(X_ru).sum()),
    }

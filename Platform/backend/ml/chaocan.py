"""超参数搜索、K 折交叉验证与早停。"""

import copy

import numpy as np


def k_zhe_qiefen(n: int, k: int, zhongzi: int = 0) -> list[tuple[np.ndarray, np.ndarray]]:
    """把索引切成 k 折，返回 (训练索引, 验证索引) 列表。"""
    if k < 2 or k > n:
        raise ValueError('折数必须满足 2 <= k <= 样本数')
    suijishu = np.random.default_rng(zhongzi)
    suoyin = suijishu.permutation(n)
    fen = np.array_split(suoyin, k)
    jieguo = []
    for i in range(k):
        yan = fen[i]
        xun = np.concatenate([fen[j] for j in range(k) if j != i])
        jieguo.append((xun, yan))
    return jieguo


def k_zhe_yunlian(goujian, X, y, k: int = 5, xuexilv: float = 0.05,
                  lunshu: int = 10, piliang: int = 16, zhongzi: int = 0) -> dict:
    """在 k 折上训练同一结构，返回每折准确率和均值。"""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    zhe = []
    for i, (xun, yan) in enumerate(k_zhe_qiefen(len(X), k, zhongzi)):
        moxing = goujian()
        rng = np.random.default_rng(zhongzi + i)
        for _ in range(lunshu):
            moxing.xunlian_yilun(X[xun], y[xun], xuexilv, piliang, rng)
        zhe.append(round(float(moxing.zhunquelv(X[yan], y[yan])), 6))
    return {'zhe': zhe, 'pingjun': round(float(np.mean(zhe)), 6)}


def wangge_sousuo(goujian_fu, wangge: dict, X, y, k: int = 3,
                  xuexilv: float = 0.05, lunshu: int = 10,
                  piliang: int = 16, zhongzi: int = 0) -> dict:
    """穷举参数组合，按交叉验证平均准确率选最优。"""
    from itertools import product
    jian = list(wangge)
    zuiyou = None
    jilu = []
    for zhi in product(*(wangge[j] for j in jian)):
        canshu = dict(zip(jian, zhi))
        jieguo = k_zhe_yunlian(
            lambda: goujian_fu(**canshu), X, y, k, xuexilv, lunshu,
            piliang, zhongzi)
        xiang = {'canshu': canshu, 'pingjun': jieguo['pingjun']}
        jilu.append(xiang)
        if zuiyou is None or jieguo['pingjun'] > zuiyou['pingjun']:
            zuiyou = xiang
    return {'zuiyou': zuiyou, 'jilu': jilu}


def xunlian_zaoting(moxing, Xxun, yxun, Xyan, yyan, xuexilv: float = 0.05,
                    piliang: int = 16, zuida_lun: int = 50,
                    naili: int = 5, zhongzi: int = 0) -> dict:
    """验证损失连续 naili 轮不下降就回滚到最好参数。"""
    rng = np.random.default_rng(zhongzi)
    zuiyou_sunshi = float('inf')
    zuiyou_canshu = moxing.qu_canshu().copy()
    zuiyou_lun = 0
    dengdai = 0
    lishi = []
    for lun in range(1, zuida_lun + 1):
        xun_sunshi = moxing.xunlian_yilun(Xxun, yxun, xuexilv, piliang, rng)
        yan_sunshi = moxing.sunshi(Xyan, yyan)
        lishi.append({'lun': lun, 'xun_sunshi': round(xun_sunshi, 6),
                      'yan_sunshi': round(yan_sunshi, 6)})
        if yan_sunshi < zuiyou_sunshi - 1e-9:
            zuiyou_sunshi = yan_sunshi
            zuiyou_canshu = moxing.qu_canshu().copy()
            zuiyou_lun = lun
            dengdai = 0
        else:
            dengdai += 1
            if dengdai >= naili:
                break
    moxing.she_canshu(zuiyou_canshu)
    return {'zuiyou_lun': zuiyou_lun, 'zuiyou_yan_sunshi': round(zuiyou_sunshi, 6),
            'lishi': lishi, 'tigian_tingzhi': zuida_lun - len(lishi) > 0}

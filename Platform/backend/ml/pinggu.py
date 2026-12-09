"""分类模型评估：混淆矩阵、精确率/召回率/F1 与 ROC-AUC。

课件《软件测试基础》强调结果要可量化；这里提供报告需要的指标，
不依赖 scikit-learn。
"""

import numpy as np


def hunxiao_juzhen(y_true, y_pred, leibie_shu: int = 2) -> list[list[int]]:
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    juzhen = np.zeros((leibie_shu, leibie_shu), dtype=int)
    for zhen, yu in zip(y_true, y_pred):
        if 0 <= zhen < leibie_shu and 0 <= yu < leibie_shu:
            juzhen[zhen, yu] += 1
    return juzhen.tolist()


def jingque_lv(y_true, y_pred, zheng: int = 1) -> float:
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    yuce_zheng = y_pred == zheng
    if yuce_zheng.sum() == 0:
        return 0.0
    return float(np.mean(y_true[yuce_zheng] == zheng))


def zhaohui_lv(y_true, y_pred, zheng: int = 1) -> float:
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    zhen_zheng = y_true == zheng
    if zhen_zheng.sum() == 0:
        return 0.0
    return float(np.mean(y_pred[zhen_zheng] == zheng))


def f1_zhi(y_true, y_pred, zheng: int = 1) -> float:
    j = jingque_lv(y_true, y_pred, zheng)
    z = zhaohui_lv(y_true, y_pred, zheng)
    return 0.0 if j + z == 0 else 2 * j * z / (j + z)


def roc_auc(y_true, gailv_zheng) -> float:
    """用排序法计算二分类 AUC，等价于正负样本对中正样本得分更高的比例。"""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(gailv_zheng, dtype=float)
    zheng = p[y == 1]
    fu = p[y == 0]
    if len(zheng) == 0 or len(fu) == 0:
        return 0.0
    # 成对比较，规模较小时直接广播
    if len(zheng) * len(fu) <= 4_000_000:
        duibi = (zheng[:, None] > fu[None, :]).astype(float)
        pingju = (zheng[:, None] == fu[None, :]).astype(float) * 0.5
        return float((duibi + pingju).mean())
    # 大规模时用排序秩
    hebing = np.concatenate([zheng, fu])
    paixu = np.argsort(hebing, kind='mergesort')
    zhi = hebing[paixu]
    zhi_lei = np.empty_like(zhi, dtype=int)
    zhi_lei[paixu] = np.concatenate([np.ones(len(zheng), int),
                                     np.zeros(len(fu), int)])
    # 并列值取平均秩
    zhi_paixu = np.argsort(zhi, kind='mergesort')
    zhi_sorted = zhi[zhi_paixu]
    ranks = np.empty(len(zhi), dtype=float)
    i = 0
    while i < len(zhi_sorted):
        j = i
        while j + 1 < len(zhi_sorted) and zhi_sorted[j + 1] == zhi_sorted[i]:
            j += 1
        ranks[zhi_paixu[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    zheng_rank = ranks[zhi_lei == 1].sum()
    n1, n0 = len(zheng), len(fu)
    return float((zheng_rank - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def fenlei_baogao(y_true, y_pred, gailv=None) -> dict:
    """汇总常用指标，供前端和实验报告直接使用。"""
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    jieguo = {
        'yangben_shu': int(len(y_true)),
        'zhunquelv': float(np.mean(y_true == y_pred)) if len(y_true) else 0.0,
        'jingque_lv': jingque_lv(y_true, y_pred),
        'zhaohui_lv': zhaohui_lv(y_true, y_pred),
        'f1': f1_zhi(y_true, y_pred),
        'hunxiao_juzhen': hunxiao_juzhen(y_true, y_pred),
    }
    if gailv is not None:
        jieguo['auc'] = roc_auc(y_true, gailv)
    return jieguo

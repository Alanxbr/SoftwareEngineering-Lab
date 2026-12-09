"""数据质量报告：缺失、重复、异常与分布概况。"""

import numpy as np

from backend.pipeline.qingxi import jiancha_yichang


def shuzhi_tongji(X, ziduan: list[str] | None = None) -> list[dict]:
    """逐列统计数值概况。"""
    X = np.asarray(X, dtype=float)
    ziduan = ziduan or [f'f{i}' for i in range(X.shape[1])]
    jieguo = []
    for i, ming in enumerate(ziduan):
        lie = X[:, i]
        youxiao = lie[~np.isnan(lie)]
        jieguo.append({
            'ziduan': ming,
            'queshi_shu': int(np.isnan(lie).sum()),
            'queshi_lv': round(float(np.isnan(lie).mean()), 6) if len(lie) else 0.0,
            'junzhi': round(float(np.mean(youxiao)), 6) if len(youxiao) else None,
            'biaozhuncha': round(float(np.std(youxiao)), 6) if len(youxiao) else None,
            'zuixiao': round(float(np.min(youxiao)), 6) if len(youxiao) else None,
            'zuida': round(float(np.max(youxiao)), 6) if len(youxiao) else None,
        })
    return jieguo


def chongfu_lv(X) -> float:
    X = np.asarray(X, dtype=float)
    if len(X) == 0:
        return 0.0
    _, suoyin = np.unique(X, axis=0, return_index=True)
    return round(1.0 - len(suoyin) / len(X), 6)


def biaoqian_fenbu(y) -> dict:
    y = np.asarray(y, dtype=int)
    if len(y) == 0:
        return {'0': 0, '1': 0, 'zheng_bili': 0.0}
    return {
        '0': int(np.sum(y == 0)),
        '1': int(np.sum(y == 1)),
        'zheng_bili': round(float(np.mean(y == 1)), 6),
    }


def zhiliang_baogao(X, y=None, ziduan: list[str] | None = None) -> dict:
    """汇总一份可直接入库或展示的质量报告。"""
    X = np.asarray(X, dtype=float)
    yichang = jiancha_yichang(X, 'iqr')
    yichang_shu = sum(x['shu'] for x in yichang.values())
    baogao = {
        'yangben_shu': int(len(X)),
        'ziduan_shu': int(X.shape[1]) if X.ndim == 2 else 0,
        'queshi_zong': int(np.isnan(X).sum()),
        'queshi_lv': round(float(np.isnan(X).mean()), 6) if X.size else 0.0,
        'chongfu_lv': chongfu_lv(X),
        'yichang_shu': int(yichang_shu),
        'ziduan': shuzhi_tongji(X, ziduan),
    }
    if y is not None:
        baogao['biaoqian'] = biaoqian_fenbu(y)
    return baogao


def pingfen(baogao: dict) -> dict:
    """按缺失率、重复率、异常率给出简单的 0-100 分。"""
    queshi = float(baogao.get('queshi_lv', 0.0))
    chongfu = float(baogao.get('chongfu_lv', 0.0))
    yichang = float(baogao.get('yichang_shu', 0))
    yangben = max(1, int(baogao.get('yangben_shu', 1)))
    yichang_lv = yichang / yangben
    fenshu = 100.0
    fenshu -= min(40.0, queshi * 100.0)
    fenshu -= min(20.0, chongfu * 100.0)
    fenshu -= min(20.0, yichang_lv * 50.0)
    fenshu = max(0.0, round(fenshu, 2))
    if fenshu >= 90:
        dengji = 'you'
    elif fenshu >= 70:
        dengji = 'liang'
    elif fenshu >= 50:
        dengji = 'zhong'
    else:
        dengji = 'cha'
    return {'fenshu': fenshu, 'dengji': dengji}

"""特征工程编排：按配置串联变换与选择，并记录血缘。"""

import numpy as np

from backend.features.bianhuan import (du_re, duo_xiangshi, duishu, fanxiang,
                                       fangcha_xuanze, xiangguan_xuanze)
from backend.pipeline.liucheng import du_wenjian


def yunxing_tezheng(X, y, ziduan: list[str], peizhi: dict | None = None):
    """按配置做特征工程。

    支持的配置：
      duo_xiangshi: True/False
      fanxiang: {lie, bin_shu} 或 None
      du_re: [列下标]
      duishu: [列下标]
      fangcha_yuzhi: float（>0 时启用）
      xiangguan_top: int（>0 时启用）
    """
    peizhi = peizhi or {}
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    ming = list(ziduan)
    buzhou = []
    xueyuan = {z: [z] for z in ziduan}

    if peizhi.get('duo_xiangshi'):
        X, ming = duo_xiangshi(X, ming, peizhi.get('jiaocha', True))
        buzhou.append({'buzhou': 'duo_xiangshi',
                       'ziduan_shu': X.shape[1]})

    fan = peizhi.get('fanxiang')
    if fan:
        lie = int(fan.get('lie', 0))
        if 0 <= lie < X.shape[1]:
            bian = fanxiang(X, lie, int(fan.get('bin_shu', 5)))
            X = np.hstack([X, bian.reshape(-1, 1)])
            ming = ming + [f'{ming[lie]}_bin']
            buzhou.append({'buzhou': 'fanxiang', 'lie': lie,
                           'bin_shu': int(fan.get('bin_shu', 5))})

    du_re_lie = peizhi.get('du_re') or []
    if du_re_lie:
        X, ming = du_re(X, [int(x) for x in du_re_lie], ming)
        buzhou.append({'buzhou': 'du_re', 'lie': du_re_lie})

    duishu_lie = peizhi.get('duishu') or []
    if duishu_lie:
        X = duishu(X, [int(x) for x in duishu_lie])
        buzhou.append({'buzhou': 'duishu', 'lie': duishu_lie})

    fangcha = float(peizhi.get('fangcha_yuzhi') or 0)
    if fangcha > 0:
        X, ming, shan = fangcha_xuanze(X, ming, fangcha)
        buzhou.append({'buzhou': 'fangcha_xuanze', 'yuzhi': fangcha,
                       'shanchu': shan})

    top = int(peizhi.get('xiangguan_top') or 0)
    if top > 0:
        X, ming, shan = xiangguan_xuanze(X, y, ming, top)
        buzhou.append({'buzhou': 'xiangguan_xuanze', 'top_k': top,
                       'shanchu': shan})

    for z in ming:
        xueyuan.setdefault(z, [z])
    return {
        'X': X,
        'y': y,
        'ziduan': ming,
        'buzhou': buzhou,
        'xueyuan': xueyuan,
        'ziduan_shu': int(X.shape[1]),
        'yangben_shu': int(X.shape[0]),
        'yangben_li': [[round(float(v), 6) for v in hang]
                       for hang in X[:3]],
    }


def chuli_tezheng(lujing, geshi: str = 'csv', biaoqian_lie: str = '',
                  peizhi: dict | None = None) -> dict:
    X, y, ziduan, hang = du_wenjian(lujing, geshi, biaoqian_lie)
    jieguo = yunxing_tezheng(X, y, ziduan, peizhi)
    jieguo['yuan_ziduan'] = ziduan
    jieguo['hang_shu'] = len(hang)
    return jieguo

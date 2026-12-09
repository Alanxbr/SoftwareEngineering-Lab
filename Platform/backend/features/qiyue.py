"""数据契约：字段类型、范围、非空、唯一与枚举校验。"""

import math

import numpy as np


def qiyue_moban(ziduan: list[str], X, y=None) -> dict:
    """从现有数据推断一份默认契约。"""
    X = np.asarray(X, dtype=float)
    jieguo = {}
    for i, ming in enumerate(ziduan):
        lie = X[:, i]
        youxiao = lie[~np.isnan(lie)]
        jieguo[ming] = {
            'leixing': 'number',
            'zuixiao': round(float(np.min(youxiao)), 6) if len(youxiao) else None,
            'zuida': round(float(np.max(youxiao)), 6) if len(youxiao) else None,
            'feikong': True,
            'weiyi': False,
            'meiju': [],
        }
    if y is not None:
        jieguo['label'] = {
            'leixing': 'number', 'zuixiao': 0, 'zuida': 1,
            'feikong': True, 'weiyi': False, 'meiju': [0, 1],
        }
    return jieguo


def _jiancha_zhi(zhi, guize: dict) -> list[str]:
    wenti = []
    if zhi is None or (isinstance(zhi, float) and math.isnan(zhi)):
        if guize.get('feikong'):
            wenti.append('不能为空')
        return wenti
    if guize.get('leixing') == 'number':
        try:
            shuzhi = float(zhi)
        except (TypeError, ValueError):
            return ['不是数值']
        if guize.get('zuixiao') is not None and shuzhi < guize['zuixiao']:
            wenti.append(f'小于最小值 {guize["zuixiao"]}')
        if guize.get('zuida') is not None and shuzhi > guize['zuida']:
            wenti.append(f'大于最大值 {guize["zuida"]}')
        if guize.get('meiju') and shuzhi not in guize['meiju']:
            wenti.append('不在枚举范围内')
    elif guize.get('meiju') and zhi not in guize['meiju']:
        wenti.append('不在枚举范围内')
    return wenti


def jiancha_qiyue(hang: list[dict], qiyue: dict) -> dict:
    """逐行校验契约，返回违规明细与通过率。"""
    if not qiyue:
        raise ValueError('契约不能为空')
    weigui = []
    for xu, xiang in enumerate(hang, 1):
        for ziduan, guize in qiyue.items():
            wenti = _jiancha_zhi(xiang.get(ziduan), guize)
            if wenti:
                weigui.append({'hang': xu, 'ziduan': ziduan,
                               'zhi': xiang.get(ziduan),
                               'wenti': '；'.join(wenti)})
    zong = len(hang) * len(qiyue)
    tongguo = zong - len(weigui)
    jieguo = {
        'hang_shu': len(hang),
        'ziduan_shu': len(qiyue),
        'jiancha_shu': zong,
        'weigui_shu': len(weigui),
        'tongguo_lv': round(tongguo / zong, 6) if zong else 1.0,
        'weigui': weigui[:100],
    }
    # 唯一性单独统计
    for ziduan, guize in qiyue.items():
        if not guize.get('weiyi'):
            continue
        zhi = [str(x.get(ziduan)) for x in hang]
        chongfu = len(zhi) - len(set(zhi))
        if chongfu:
            jieguo.setdefault('weiyi_chongfu', []).append(
                {'ziduan': ziduan, 'chongfu_shu': chongfu})
    return jieguo

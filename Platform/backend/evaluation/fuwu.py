"""模型评估服务：参数回读、预测与指标汇总。"""

import numpy as np

from backend import dao
from backend.db import YewuCuowu
from backend.federated import shuju as f_shuju
from backend.federated import xietiao
from backend.federated.moxing import MlpMoxing
from backend.ml.pinggu import fenlei_baogao
from backend.services import xunlian_fuwu

CUOWU_CANSHU = 4005
CUOWU_BU_CUNZAI = 4040
PINGGU_YANGBEN = 1000
PINGGU_ZHONGZI = 2024103365


def _qu_lunci(renwu_id: int, lunci: int | None) -> dict:
    jilu = dao.lunci_liechu(renwu_id)
    if not jilu:
        raise YewuCuowu(CUOWU_BU_CUNZAI, '任务还没有完成的轮次', 404)
    if lunci is None:
        return jilu[-1]
    for x in jilu:
        if int(x['lunci_hao']) == int(lunci):
            return x
    raise YewuCuowu(CUOWU_BU_CUNZAI, f'第 {lunci} 轮不存在', 404)


def _jiazai_canshu(lunci_hang: dict) -> list[float]:
    lujing = lunci_hang.get('canshu_wenjian') or ''
    canshu = xietiao.duqu_canshu(lujing)
    if not canshu:
        raise YewuCuowu(CUOWU_CANSHU,
                        '参数文件不存在或已损坏，无法离线评估', 400)
    return canshu


def pinggu_lunci(yonghu: dict, renwu_id: int, lunci: int | None = None) -> dict:
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    hang = _qu_lunci(renwu_id, lunci)
    canshu = _jiazai_canshu(hang)
    moxing = MlpMoxing()
    moxing.she_canshu(canshu)
    X, y = f_shuju.shengcheng(PINGGU_YANGBEN, PINGGU_ZHONGZI)
    gailv = moxing.yuce(X)[:, 1]
    yuce = (gailv >= 0.5).astype(int)
    baogao = fenlei_baogao(y, yuce, gailv)
    baogao.update({
        'renwu_id': renwu_id,
        'mingcheng': renwu['mingcheng'],
        'lunci': int(hang['lunci_hao']),
        'xunlian_sunshi': float(hang['sunshi']),
        'xunlian_zhunquelv': float(hang['zhunquelv']),
        'pinggu_yangben': PINGGU_YANGBEN,
    })
    return baogao


def pinggu_zonglan(yonghu: dict, renwu_id: int) -> dict:
    """对每一轮做离线评估，给出指标随轮次的变化。"""
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    jilu = dao.lunci_liechu(renwu_id)
    if not jilu:
        raise YewuCuowu(CUOWU_BU_CUNZAI, '任务还没有完成的轮次', 404)
    X, y = f_shuju.shengcheng(PINGGU_YANGBEN, PINGGU_ZHONGZI)
    moxing = MlpMoxing()
    lunci_list = []
    for hang in jilu:
        canshu = xietiao.duqu_canshu(hang.get('canshu_wenjian') or '')
        if not canshu:
            lunci_list.append({'lunci': int(hang['lunci_hao']),
                               'kexuan': False})
            continue
        moxing.she_canshu(canshu)
        gailv = moxing.yuce(X)[:, 1]
        yuce = (gailv >= 0.5).astype(int)
        zhibiao = fenlei_baogao(y, yuce, gailv)
        lunci_list.append({
            'lunci': int(hang['lunci_hao']),
            'kexuan': True,
            'zhunquelv': zhibiao['zhunquelv'],
            'jingque_lv': zhibiao['jingque_lv'],
            'zhaohui_lv': zhibiao['zhaohui_lv'],
            'f1': zhibiao['f1'],
            'auc': zhibiao['auc'],
        })
    kexuan = [x for x in lunci_list if x['kexuan']]
    zuiyou = max(kexuan, key=lambda x: x['f1']) if kexuan else None
    return {
        'renwu_id': renwu_id,
        'mingcheng': renwu['mingcheng'],
        'pinggu_yangben': PINGGU_YANGBEN,
        'lunci': lunci_list,
        'zuiyou': zuiyou,
    }

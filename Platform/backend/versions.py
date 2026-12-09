"""模型版本：把某一轮的全局参数登记成可复用的版本。"""

from pathlib import Path

from backend import dao
from backend.db import YewuCuowu
from backend.federated import xietiao
from backend.schemas import BanbenRuku
from backend.services import xunlian_fuwu


def _kejian(yonghu: dict, renwu: dict) -> None:
    if yonghu['jiaose'] == 'guanliyuan':
        return
    if int(renwu['chuangjianzhe_id']) == int(yonghu['id']):
        return
    if dao.canjiafang_panduan(int(renwu['id']), int(yonghu['id'])):
        return
    raise YewuCuowu(4030, '无权查看该任务', 403)


def zhuce(yonghu: dict, shuru: BanbenRuku) -> dict:
    renwu = xunlian_fuwu._qu_renwu(shuru.renwu_id)
    _kejian(yonghu, renwu)
    hang = None
    for x in dao.lunci_liechu(shuru.renwu_id):
        if int(x['lunci_hao']) == int(shuru.lunci_hao):
            hang = x
            break
    if not hang:
        raise YewuCuowu(4040, '该轮次不存在', 404)
    lujing = hang.get('canshu_wenjian') or ''
    if not lujing or not Path(lujing).exists():
        raise YewuCuowu(4005, '该轮次的参数文件不存在，无法登记版本')
    banben_id = dao.banben_chuangjian(
        shuru.renwu_id, shuru.lunci_hao, shuru.mingcheng, lujing,
        float(hang['zhunquelv']), float(hang['sunshi']), shuru.biaoqian)
    dao.xie_rizhi(yonghu['id'], '登记模型版本', 'xunlian_renwu',
                  shuru.renwu_id, 'chenggong',
                  f'{shuru.mingcheng}（第 {shuru.lunci_hao} 轮）')
    return dao.banben_an_id(banben_id)


def liechu(yonghu: dict, renwu_id: int | None = None) -> list[dict]:
    hang = dao.banben_liechu(renwu_id)
    if yonghu['jiaose'] == 'guanliyuan':
        return hang
    jieguo = []
    for x in hang:
        renwu = dao.renwu_an_id(x['renwu_id'])
        if not renwu:
            continue
        try:
            _kejian(yonghu, renwu)
        except YewuCuowu:
            continue
        jieguo.append(x)
    return jieguo


def shanchu(yonghu: dict, banben_id: int) -> dict:
    hang = dao.banben_an_id(banben_id)
    if not hang:
        raise YewuCuowu(4040, '模型版本不存在', 404)
    renwu = dao.renwu_an_id(hang['renwu_id'])
    if yonghu['jiaose'] != 'guanliyuan' and int(renwu['chuangjianzhe_id']) != int(yonghu['id']):
        raise YewuCuowu(4030, '只有任务创建者可以删除版本', 403)
    dao.banben_shanchu(banben_id)
    return {'shanchu': True}


def duibi(yonghu: dict, ids: list[int]) -> dict:
    if not ids:
        raise YewuCuowu(4005, '至少选择两个版本')
    hang = []
    for i in ids:
        x = dao.banben_an_id(int(i))
        if not x:
            raise YewuCuowu(4040, f'版本 {i} 不存在', 404)
        renwu = dao.renwu_an_id(x['renwu_id'])
        _kejian(yonghu, renwu)
        hang.append({
            'id': int(x['id']), 'mingcheng': x['mingcheng'],
            'renwu': x['renwu_ming'], 'lunci': int(x['lunci_hao']),
            'zhunquelv': float(x['zhunquelv']), 'sunshi': float(x['sunshi']),
            'biaoqian': x['biaoqian'],
        })
    zuiyou = max(hang, key=lambda x: x['zhunquelv'])
    return {'banben': hang, 'zuiyou': zuiyou}

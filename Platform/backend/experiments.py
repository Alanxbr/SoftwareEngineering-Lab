"""实验跟踪：记录参数、指标与标签，支持横向对比。"""

import json

from backend import dao
from backend.db import YewuCuowu
from backend.schemas import ShiyanRuku


def chuangjian(yonghu: dict, shuru: ShiyanRuku) -> dict:
    sid = dao.shiyan_chuangjian(
        int(yonghu['id']), shuru.mingcheng,
        json.dumps(shuru.canshu, ensure_ascii=False),
        json.dumps(shuru.zhibiao, ensure_ascii=False), shuru.biaoqian)
    return _jiedu(dao.shiyan_an_id(sid))


def _jiedu(hang: dict) -> dict:
    if not hang:
        return {}
    for jian in ('canshu', 'zhibiao'):
        try:
            hang[jian] = json.loads(hang.get(jian) or '{}')
        except (json.JSONDecodeError, TypeError):
            hang[jian] = {}
    return hang


def liechu(yonghu: dict) -> list[dict]:
    if yonghu['jiaose'] == 'guanliyuan':
        hang = dao.shiyan_liechu()
    else:
        hang = dao.shiyan_liechu(int(yonghu['id']))
    return [_jiedu(x) for x in hang]


def shanchu(yonghu: dict, shiyan_id: int) -> dict:
    hang = dao.shiyan_an_id(shiyan_id)
    if not hang:
        raise YewuCuowu(4040, '实验不存在', 404)
    if (yonghu['jiaose'] != 'guanliyuan'
            and int(hang['yonghu_id']) != int(yonghu['id'])):
        raise YewuCuowu(4030, '只能删除自己的实验', 403)
    dao.shiyan_shanchu(shiyan_id, int(hang['yonghu_id']))
    return {'shanchu': True}


def duibi(yonghu: dict, ids: list[int]) -> dict:
    if not ids:
        raise YewuCuowu(4005, '至少选择一个实验')
    hang = []
    for i in ids:
        x = _jiedu(dao.shiyan_an_id(int(i)))
        if not x:
            raise YewuCuowu(4040, f'实验 {i} 不存在', 404)
        if (yonghu['jiaose'] != 'guanliyuan'
                and int(x['yonghu_id']) != int(yonghu['id'])):
            raise YewuCuowu(4030, '无权查看该实验', 403)
        hang.append(x)
    canshu_jian = sorted({k for x in hang for k in x['canshu']})
    zhibiao_jian = sorted({k for x in hang for k in x['zhibiao']})
    canshu = [{k: x['canshu'].get(k) for k in canshu_jian} for x in hang]
    zhibiao = [{k: x['zhibiao'].get(k) for k in zhibiao_jian} for x in hang]
    return {
        'shiyan': [{'id': x['id'], 'mingcheng': x['mingcheng']} for x in hang],
        'canshu_jian': canshu_jian,
        'canshu': canshu,
        'zhibiao_jian': zhibiao_jian,
        'zhibiao': zhibiao,
    }

"""任务模板：把一次任务的配置保存下来，下次一键复用。"""

import json

from backend import dao
from backend.db import YewuCuowu
from backend.schemas import CanjiafangRuku, MobanYingyongRuku, RenwuRuku
from backend.services import xunlian_fuwu

CUOWU_QUANXIAN = 4030
CUOWU_BU_CUNZAI = 4040


def _peizhi(renwu: dict, canjia: list[dict]) -> dict:
    return {
        'moxing_leixing': renwu['moxing_leixing'],
        'lunshu': int(renwu['lunshu']),
        'piliang_daxiao': int(renwu['piliang_daxiao']),
        'xuexilv': float(renwu['xuexilv']),
        'yinsipi': float(renwu['yinsipi']),
        'jiancai_yuzhi': float(renwu['jiancai_yuzhi']),
        'yusuan_shangxian': float(renwu['yusuan_shangxian']),
        'yunxing_moshi': renwu['yunxing_moshi'],
        'canjia': [{'shujuji_id': int(x['shujuji_id']),
                    'yangben_shu': int(x['yangben_shu'])} for x in canjia],
    }


def cong_renwu(yonghu: dict, renwu_id: int, mingcheng: str) -> dict:
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    if (yonghu['jiaose'] != 'guanliyuan'
            and int(renwu['chuangjianzhe_id']) != int(yonghu['id'])):
        raise YewuCuowu(CUOWU_QUANXIAN, '只有任务创建者可以保存模板', 403)
    canjia = dao.canjiafang_an_renwu(renwu_id)
    moban_id = dao.moban_chuangjian(
        int(yonghu['id']), mingcheng,
        json.dumps(_peizhi(renwu, canjia), ensure_ascii=False))
    dao.xie_rizhi(yonghu['id'], '保存任务模板', 'xunlian_renwu', renwu_id,
                  'chenggong', mingcheng)
    return dao.moban_an_id(moban_id)


def liechu(yonghu: dict) -> list[dict]:
    if yonghu['jiaose'] == 'guanliyuan':
        hang = dao.moban_liechu()
    else:
        hang = dao.moban_liechu(int(yonghu['id']))
    for x in hang:
        try:
            x['peizhi'] = json.loads(x['peizhi'])
        except (json.JSONDecodeError, TypeError):
            x['peizhi'] = {}
    return hang


def shanchu(yonghu: dict, moban_id: int) -> dict:
    hang = dao.moban_an_id(moban_id)
    if not hang:
        raise YewuCuowu(CUOWU_BU_CUNZAI, '模板不存在', 404)
    if (yonghu['jiaose'] != 'guanliyuan'
            and int(hang['yonghu_id']) != int(yonghu['id'])):
        raise YewuCuowu(CUOWU_QUANXIAN, '只能删除自己的模板', 403)
    dao.moban_shanchu(moban_id, int(hang['yonghu_id']))
    return {'shanchu': True}


def yingyong(yonghu: dict, moban_id: int, shuru: MobanYingyongRuku,
             ip: str = '') -> dict:
    """用模板创建任务；数据集停用或提供方状态异常时明确报错。"""
    hang = dao.moban_an_id(moban_id)
    if not hang:
        raise YewuCuowu(CUOWU_BU_CUNZAI, '模板不存在', 404)
    if yonghu['jiaose'] not in ('shiyongfang', 'guanliyuan'):
        raise YewuCuowu(CUOWU_QUANXIAN, '只有数据使用方可以应用模板', 403)
    try:
        peizhi = json.loads(hang['peizhi'])
    except (json.JSONDecodeError, TypeError):
        raise YewuCuowu(4005, '模板配置已损坏')
    canjia = []
    for x in peizhi.get('canjia', []):
        shuju = dao.shujuji_an_id(int(x['shujuji_id']))
        if not shuju or shuju['zhuangtai'] != 'yijiaoyan':
            raise YewuCuowu(4003,
                            f'模板中的数据集 {x["shujuji_id"]} 不可用，请先恢复')
        canjia.append(CanjiafangRuku(shujuji_id=int(x['shujuji_id']),
                                     yangben_shu=int(x['yangben_shu'])))
    if not canjia:
        raise YewuCuowu(4003, '模板没有参与方')
    mingcheng = shuru.mingcheng or f'{hang["mingcheng"]}（{yonghu["yonghuming"]}）'
    renwu = RenwuRuku(
        mingcheng=mingcheng,
        moxing_leixing=peizhi.get('moxing_leixing', 'mlp_8_16_2'),
        lunshu=int(peizhi.get('lunshu', 3)),
        piliang_daxiao=int(peizhi.get('piliang_daxiao', 16)),
        xuexilv=float(peizhi.get('xuexilv', 0.05)),
        yinsipi=float(peizhi.get('yinsipi', 0.5)),
        jiancai_yuzhi=float(peizhi.get('jiancai_yuzhi', 1.0)),
        yusuan_shangxian=float(peizhi.get('yusuan_shangxian', 5.0)),
        yunxing_moshi=peizhi.get('yunxing_moshi', 'moni'),
        canjia=canjia)
    jieguo = xunlian_fuwu.chuangjian(yonghu, renwu, ip)
    dao.xie_rizhi(yonghu['id'], '应用任务模板', 'xunlian_renwu',
                  int(jieguo['id']), 'chenggong', hang['mingcheng'])
    return jieguo

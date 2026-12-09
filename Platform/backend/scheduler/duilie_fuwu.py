"""排队服务：校验任务是否可排队，维护队列记录。"""

from backend import dao
from backend.db import YewuCuowu
from backend.deps import CUOWU_QUANXIAN
from backend.schemas import PaiduiRuku
from backend.services import xunlian_fuwu, yinsi_fuwu

CUOWU_CANJIAFANG = 4003
CUOWU_ZHUANGTAI = 4004


def _jiancha_keyunxing(renwu: dict) -> None:
    """复用启动训练前的校验：参与方、账号、数据集、预算。"""
    canjia = dao.canjiafang_an_renwu(int(renwu['id']))
    if not canjia:
        raise YewuCuowu(CUOWU_CANJIAFANG, '任务没有参与方')
    for xiang in canjia:
        if xiang['yonghu_zhuangtai'] != 'zhengchang':
            raise YewuCuowu(CUOWU_CANJIAFANG,
                            f'参与方「{xiang["yonghuming"]}」账号已停用')
        if xiang['shujuji_zhuangtai'] != 'yijiaoyan':
            raise YewuCuowu(CUOWU_CANJIAFANG,
                            f'数据集「{xiang["shujuji_ming"]}」已停用或未通过校验')
    leiji = dao.yusuan_leiji(int(renwu['id']))
    yinsi_fuwu.jiancha_yusuan(leiji, float(renwu['yinsipi']),
                              float(renwu['yusuan_shangxian']))


def paidui(yonghu: dict, renwu_id: int, shuru: PaiduiRuku,
           ip: str = '') -> dict:
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    if (yonghu['jiaose'] != 'guanliyuan'
            and int(renwu['chuangjianzhe_id']) != int(yonghu['id'])):
        raise YewuCuowu(CUOWU_QUANXIAN, '只有任务创建者可以排队', 403)
    if renwu['zhuangtai'] not in ('daichufa', 'yichang'):
        raise YewuCuowu(CUOWU_ZHUANGTAI,
                        '只有待启动或异常中断的任务可以排队', 409)
    _jiancha_keyunxing(renwu)
    qishi = shuru.qishi_lunci
    if not qishi:
        zuixin = dao.lunci_zuixin(renwu_id)
        if renwu['zhuangtai'] == 'yichang' and zuixin:
            qishi = int(zuixin['lunci_hao']) + 1
        else:
            qishi = 1
    qishi = max(1, min(qishi, int(renwu['lunshu'])))
    dao.duilie_ru(renwu_id, shuru.youxian, qishi,
                  shuru.zuida_changshi, shuru.chaoshi_miao)
    dao.xie_rizhi(yonghu['id'], '任务排队', 'xunlian_renwu', renwu_id,
                  'chenggong',
                  f'优先级 {shuru.youxian}，起始轮次 {qishi}', ip)
    return dao.duilie_an_renwu(renwu_id)


def duilie_liechu(yonghu: dict, zhuangtai: str = '') -> list[dict]:
    quanbu = dao.duilie_liechu(zhuangtai)
    if yonghu['jiaose'] == 'guanliyuan':
        return quanbu
    jieguo = []
    for x in quanbu:
        renwu = dao.renwu_an_id(x['renwu_id'])
        if renwu and int(renwu['chuangjianzhe_id']) == int(yonghu['id']):
            jieguo.append(x)
    return jieguo


def quxiao_paidui(yonghu: dict, renwu_id: int, ip: str = '') -> dict:
    hang = dao.duilie_an_renwu(renwu_id)
    if not hang:
        raise YewuCuowu(4040, '任务不在队列中', 404)
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    if (yonghu['jiaose'] != 'guanliyuan'
            and int(renwu['chuangjianzhe_id']) != int(yonghu['id'])):
        raise YewuCuowu(CUOWU_QUANXIAN, '只有任务创建者可以取消排队', 403)
    if hang['zhuangtai'] != 'dengdai':
        raise YewuCuowu(CUOWU_ZHUANGTAI, '任务已开始运行，不能取消排队', 409)
    dao.duilie_biaoji(renwu_id, 'quxiao', '用户取消排队')
    dao.xie_rizhi(yonghu['id'], '取消排队', 'xunlian_renwu', renwu_id,
                  'chenggong', '任务已移出队列', ip)
    return dao.duilie_an_renwu(renwu_id)


def duilie_xiangqing(renwu_id: int) -> dict:
    hang = dao.duilie_an_renwu(renwu_id)
    if not hang:
        raise YewuCuowu(4040, '任务不在队列中', 404)
    return hang

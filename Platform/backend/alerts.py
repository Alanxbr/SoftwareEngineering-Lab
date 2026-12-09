"""告警规则：对运行指标设置阈值，手动或定时评估并记录触发。"""

from backend import dao, jiankong
from backend.db import YewuCuowu
from backend.federated import xietiao
from backend.notice import fabu
from backend.schemas import GaojingRuku

ZHIBIAO_MING = {
    'yichang_renwu': '异常任务数',
    'bingfa': '并发训练数',
    'cuowu_5xx': '5xx 响应数',
    'dengdai_duilie': '排队任务数',
}


def _yaoqiu_guanli(yonghu: dict) -> None:
    if yonghu['jiaose'] != 'guanliyuan':
        raise YewuCuowu(4030, '仅管理员可管理告警规则', 403)


def zhibiao_zhi(ming: str) -> float:
    if ming == 'yichang_renwu':
        hang = dao.chaxun_yi(
            "SELECT COUNT(*) AS n FROM xunlian_renwu WHERE zhuangtai = 'yichang'")
        return float(hang['n']) if hang else 0.0
    if ming == 'bingfa':
        return float(xietiao.bingfa_shu())
    if ming == 'cuowu_5xx':
        return float(jiankong.jiankong.cuowu_zongshu)
    if ming == 'dengdai_duilie':
        tongji = dao.duilie_tongji()
        return float(tongji.get('dengdai') or 0)
    raise YewuCuowu(4005, f'未知指标：{ming}')


def _manzu(zhi: float, bijiao: str, yuzhi: float) -> bool:
    if bijiao == '>':
        return zhi > yuzhi
    if bijiao == '>=':
        return zhi >= yuzhi
    if bijiao == '<':
        return zhi < yuzhi
    if bijiao == '<=':
        return zhi <= yuzhi
    raise YewuCuowu(4005, f'未知比较符：{bijiao}')


def liechu(yonghu: dict) -> list[dict]:
    _yaoqiu_guanli(yonghu)
    return dao.gaojing_guize_liechu()


def chuangjian(yonghu: dict, shuru: GaojingRuku) -> dict:
    _yaoqiu_guanli(yonghu)
    gid = dao.gaojing_guize_chuangjian(
        shuru.mingcheng, shuru.zhibiao, shuru.bijiao, shuru.yuzhi,
        shuru.jibie, shuru.qiyong)
    dao.xie_rizhi(yonghu['id'], '创建告警规则', 'xitong', gid,
                  'chenggong', f'{shuru.mingcheng}：{shuru.zhibiao} {shuru.bijiao} {shuru.yuzhi}')
    return dao.gaojing_guize_an_id(gid)


def gengxin(yonghu: dict, guize_id: int, shuru: GaojingRuku) -> dict:
    _yaoqiu_guanli(yonghu)
    if not dao.gaojing_guize_an_id(guize_id):
        raise YewuCuowu(4040, '告警规则不存在', 404)
    dao.gaojing_guize_gengxin(guize_id, shuru.mingcheng, shuru.zhibiao,
                              shuru.bijiao, shuru.yuzhi, shuru.jibie,
                              shuru.qiyong)
    return dao.gaojing_guize_an_id(guize_id)


def shanchu(yonghu: dict, guize_id: int) -> dict:
    _yaoqiu_guanli(yonghu)
    hang = dao.gaojing_guize_an_id(guize_id)
    if not hang:
        raise YewuCuowu(4040, '告警规则不存在', 404)
    dao.gaojing_guize_shanchu(guize_id)
    return {'shanchu': True}


def pinggu(yonghu: dict) -> dict:
    """评估所有启用的规则；触发时写记录并通知管理员。"""
    _yaoqiu_guanli(yonghu)
    chufa = []
    for guize in dao.gaojing_guize_liechu(qiyong=True):
        zhi = zhibiao_zhi(guize['zhibiao'])
        if not _manzu(zhi, guize['bijiao'], float(guize['yuzhi'])):
            continue
        xiaoxi = (f'{guize["mingcheng"]}：{ZHIBIAO_MING.get(guize["zhibiao"], guize["zhibiao"])} '
                  f'{zhi:g} {guize["bijiao"]} {guize["yuzhi"]:g}')
        dao.gaojing_jilu_charu(int(guize['id']), zhi, xiaoxi)
        for guanli in dao.chaxun_duo(
                "SELECT id FROM yonghu WHERE jiaose = 'guanliyuan'"):
            fabu(int(guanli['id']), '告警触发', xiaoxi, guize['jibie'])
        chufa.append({'guize_id': int(guize['id']), 'mingcheng': guize['mingcheng'],
                      'zhibiao_zhi': zhi, 'xiaoxi': xiaoxi})
    dao.xie_rizhi(yonghu['id'], '评估告警规则', 'xitong', None, 'chenggong',
                  f'触发 {len(chufa)} 条')
    return {'chufa': chufa, 'shu': len(chufa)}


def jilu(yonghu: dict, guize_id: int | None = None,
         shuliang: int = 50) -> list[dict]:
    _yaoqiu_guanli(yonghu)
    return dao.gaojing_jilu_liechu(guize_id, shuliang)

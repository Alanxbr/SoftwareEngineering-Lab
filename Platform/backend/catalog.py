"""数据目录与字典：按数据集汇总字段、格式与提供方分布。"""

from backend import dao
from backend.db import YewuCuowu


def _kejian(yonghu: dict, shuju: dict) -> None:
    from backend.services import shuju_fuwu
    shuju_fuwu.qu(yonghu, int(shuju['id']))


def zidian(yonghu: dict, shujuji_id: int) -> dict:
    from backend.services import shuju_fuwu
    shuju = shuju_fuwu.qu(yonghu, shujuji_id)
    ziduan = shuju.get('ziduan') or []
    hang = [{'ming': z, 'leixing': '数值或类别',
             'fenlei': 'label' if z == 'label' else 'feature'}
            for z in ziduan]
    return {
        'shujuji_id': int(shuju['id']),
        'mingcheng': shuju['mingcheng'],
        'yangben_shu': int(shuju['yangben_shu']),
        'ziduan_shu': len(ziduan),
        'ziduan': hang,
    }


def quanmu(yonghu: dict) -> dict:
    from backend.services import shuju_fuwu
    lie = shuju_fuwu.liechu(yonghu, 1, 100)['items']
    an_geshi, an_tigong, ziduan_ji = {}, {}, {}
    for x in lie:
        an_geshi[x['geshi']] = an_geshi.get(x['geshi'], 0) + 1
        tg = x.get('tigongfang_ming', '')
        an_tigong[tg] = an_tigong.get(tg, 0) + 1
        for z in (x.get('ziduan') or []):
            ziduan_ji[z] = ziduan_ji.get(z, 0) + 1
    return {
        'shuju_shu': len(lie),
        'yangben_zong': sum(int(x['yangben_shu']) for x in lie),
        'an_geshi': an_geshi,
        'an_tigongfang': an_tigong,
        'changgong_ziduan': sorted(
            ({'ming': z, 'cishu': n} for z, n in ziduan_ji.items()),
            key=lambda x: -x['cishu'])[:20],
    }


def ziduan_shencha(yonghu: dict, ziduan_ming: str) -> dict:
    """某个字段出现在哪些数据集里。"""
    from backend.services import shuju_fuwu
    lie = shuju_fuwu.liechu(yonghu, 1, 100)['items']
    chuxian = []
    for x in lie:
        if ziduan_ming in (x.get('ziduan') or []):
            chuxian.append({'id': x['id'], 'mingcheng': x['mingcheng'],
                            'yangben_shu': x['yangben_shu']})
    if not chuxian:
        raise YewuCuowu(4040, f'字段 {ziduan_ming} 不存在', 404)
    return {'ziduan': ziduan_ming, 'chuxian': chuxian}


def renwu_zhaiyao() -> dict:
    """任务状态与模型类型分布。"""
    zhuangtai = dao.chaxun_duo(
        'SELECT zhuangtai AS ming, COUNT(*) AS shu FROM xunlian_renwu '
        'GROUP BY zhuangtai')
    moxing = dao.chaxun_duo(
        'SELECT moxing_leixing AS ming, COUNT(*) AS shu FROM xunlian_renwu '
        'GROUP BY moxing_leixing')
    return {'zhuangtai': zhuangtai, 'moxing': moxing}

"""数据血缘：数据集 → 任务 → 轮次 / 版本 的追溯关系。"""

from backend import dao
from backend.db import YewuCuowu
from backend.services import xunlian_fuwu


def renwu_lineage(yonghu: dict, renwu_id: int) -> dict:
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    jiedian = [{'id': f'renwu-{renwu_id}', 'leixing': 'renwu',
                'ming': renwu['mingcheng']}]
    bian = []
    for x in dao.canjiafang_an_renwu(renwu_id):
        sid = int(x['shujuji_id'])
        jiedian.append({'id': f'shuju-{sid}', 'leixing': 'shuju',
                        'ming': x['shujuji_ming']})
        bian.append({'cong': f'shuju-{sid}', 'dao': f'renwu-{renwu_id}',
                     'leixing': '参与训练'})
    for x in dao.lunci_liechu(renwu_id):
        lunci = int(x['lunci_hao'])
        jiedian.append({'id': f'lunci-{renwu_id}-{lunci}', 'leixing': 'lunci',
                        'ming': f'第 {lunci} 轮'})
        bian.append({'cong': f'renwu-{renwu_id}',
                     'dao': f'lunci-{renwu_id}-{lunci}', 'leixing': '产生'})
    for x in dao.banben_liechu(renwu_id):
        bid = int(x['id'])
        jiedian.append({'id': f'banben-{bid}', 'leixing': 'banben',
                        'ming': x['mingcheng']})
        bian.append({'cong': f'lunci-{renwu_id}-{int(x["lunci_hao"])}',
                     'dao': f'banben-{bid}', 'leixing': '登记版本'})
    return {'jiedian': jiedian, 'bian': bian}


def shuju_lineage(yonghu: dict, shujuji_id: int) -> dict:
    from backend.services import shuju_fuwu
    shuju = shuju_fuwu.qu(yonghu, shujuji_id)
    jiedian = [{'id': f'shuju-{shujuji_id}', 'leixing': 'shuju',
                'ming': shuju['mingcheng']}]
    bian = []
    hang = dao.chaxun_duo(
        'SELECT c.renwu_id, r.mingcheng FROM renwu_canjiafang c '
        'JOIN xunlian_renwu r ON r.id = c.renwu_id '
        'WHERE c.shujuji_id = ?', (shujuji_id,))
    for x in hang:
        rid = int(x['renwu_id'])
        jiedian.append({'id': f'renwu-{rid}', 'leixing': 'renwu',
                        'ming': x['mingcheng']})
        bian.append({'cong': f'shuju-{shujuji_id}', 'dao': f'renwu-{rid}',
                     'leixing': '参与训练'})
    if not hang:
        raise YewuCuowu(4040, '该数据集还没有参与任何任务', 404)
    return {'jiedian': jiedian, 'bian': bian}


def quanju_lineage(yonghu: dict) -> dict:
    """当前用户可见的数据集与任务组成的总览图。"""
    from backend.services import shuju_fuwu
    lie = shuju_fuwu.liechu(yonghu, 1, 100)['items']
    shuju_ids = {int(x['id']) for x in lie}
    jiedian, bian = [], []
    for x in lie:
        jiedian.append({'id': f'shuju-{x["id"]}', 'leixing': 'shuju',
                        'ming': x['mingcheng']})
    renwu = xunlian_fuwu.liechu(yonghu, '', 1, 100)['items']
    for r in renwu:
        rid = int(r['id'])
        jiedian.append({'id': f'renwu-{rid}', 'leixing': 'renwu',
                        'ming': r['mingcheng']})
        for c in dao.canjiafang_an_renwu(rid):
            sid = int(c['shujuji_id'])
            if sid in shuju_ids:
                bian.append({'cong': f'shuju-{sid}', 'dao': f'renwu-{rid}',
                             'leixing': '参与训练'})
    return {'jiedian': jiedian, 'bian': bian}

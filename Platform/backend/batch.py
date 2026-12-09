"""批量操作：批量登记数据集、批量评估与批量登记版本。"""

from backend import dao
from backend.db import YewuCuowu
from backend.schemas import ShujujiRuku
from backend.services import shuju_fuwu, xunlian_fuwu
from backend import evaluation


def dengji_shuju(yonghu: dict, xiang_list: list[dict]) -> dict:
    if not xiang_list:
        raise YewuCuowu(4005, '批量列表不能为空')
    if len(xiang_list) > 50:
        raise YewuCuowu(4005, '单次最多登记 50 个数据集')
    chenggong, shibai = 0, []
    for i, xiang in enumerate(xiang_list, 1):
        try:
            shuru = ShujujiRuku(**xiang)
            shuju_fuwu.dengji(yonghu, shuru)
            chenggong += 1
        except YewuCuowu as e:
            shibai.append({'xuhao': i, 'yuanyin': e.xiaoxi})
        except Exception as e:
            shibai.append({'xuhao': i, 'yuanyin': str(e)[:80]})
    return {'zongshu': len(xiang_list), 'chenggong': chenggong,
            'shibai': shibai}


def pinggu_renwu(yonghu: dict, renwu_ids: list[int]) -> dict:
    if not renwu_ids:
        raise YewuCuowu(4005, '任务列表不能为空')
    if len(renwu_ids) > 50:
        raise YewuCuowu(4005, '单次最多评估 50 个任务')
    jieguo, shibai = [], []
    for rid in renwu_ids:
        try:
            b = evaluation.pinggu_lunci(yonghu, int(rid))
            jieguo.append({'renwu_id': int(rid), 'lunci': b['lunci'],
                           'zhunquelv': b['zhunquelv'],
                           'f1': b['f1'], 'auc': b['auc']})
        except YewuCuowu as e:
            shibai.append({'renwu_id': int(rid), 'yuanyin': e.xiaoxi})
    return {'zongshu': len(renwu_ids), 'chenggong': len(jieguo),
            'jieguo': jieguo, 'shibai': shibai}


def zhuce_banben(yonghu: dict, xiang_list: list[dict]) -> dict:
    from backend import versions
    from backend.schemas import BanbenRuku
    if not xiang_list:
        raise YewuCuowu(4005, '批量列表不能为空')
    if len(xiang_list) > 50:
        raise YewuCuowu(4005, '单次最多登记 50 个版本')
    chenggong, shibai = 0, []
    for i, xiang in enumerate(xiang_list, 1):
        try:
            versions.zhuce(yonghu, BanbenRuku(**xiang))
            chenggong += 1
        except YewuCuowu as e:
            shibai.append({'xuhao': i, 'yuanyin': e.xiaoxi})
    return {'zongshu': len(xiang_list), 'chenggong': chenggong,
            'shibai': shibai}

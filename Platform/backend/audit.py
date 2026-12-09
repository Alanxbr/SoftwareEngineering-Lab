"""审计：日志导出与统计。"""

import csv
import io

from backend import dao
from backend.db import YewuCuowu


def _yaoqiu_guanli(yonghu: dict) -> None:
    if yonghu['jiaose'] != 'guanliyuan':
        raise YewuCuowu(4030, '仅管理员可访问审计功能', 403)


def daochu(yonghu: dict, leixing: str = '', jieguo: str = '',
           yonghuming: str = '', kaishi: str = '', jieshu: str = '',
           shuliang: int = 5000) -> dict:
    _yaoqiu_guanli(yonghu)
    fanhui = dao.rizhi_liechu(leixing, jieguo, yonghuming, kaishi, jieshu,
                              1, min(5000, shuliang))
    huan = io.StringIO()
    xie = csv.writer(huan)
    xie.writerow(['时间', '操作者', '类型', '对象', '结果', '详情', 'IP'])
    for x in fanhui['items']:
        xie.writerow([x['rizhi_shijian'], x.get('caozuozhe_ming') or '—',
                      x['caozuo_leixing'], x['duixiang_leixing'],
                      x['jieguo'], x['xiangqing'], x['kehu_ip']])
    return {'wenjian': 'audit.csv', 'neirong': huan.getvalue(),
            'shu': len(fanhui['items'])}


def tongji(yonghu: dict) -> dict:
    _yaoqiu_guanli(yonghu)
    leixing = dao.chaxun_duo(
        'SELECT caozuo_leixing AS ming, COUNT(*) AS shu FROM xitong_rizhi '
        'GROUP BY caozuo_leixing ORDER BY shu DESC')
    jieguo = dao.chaxun_duo(
        'SELECT jieguo AS ming, COUNT(*) AS shu FROM xitong_rizhi '
        'GROUP BY jieguo ORDER BY shu DESC')
    meiri = dao.chaxun_duo(
        "SELECT date(rizhi_shijian) AS riqi, COUNT(*) AS shu FROM xitong_rizhi "
        "WHERE rizhi_shijian >= date('now', 'localtime', '-6 days') "
        'GROUP BY date(rizhi_shijian) ORDER BY riqi')
    return {'leixing': leixing, 'jieguo': jieguo, 'meiri': meiri}

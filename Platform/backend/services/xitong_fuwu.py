"""系统健康检查与平台信息。"""

import logging
from datetime import datetime

from backend import dao
from backend.config import CANSHU_MULU, SHUJUKU_LUJING
from backend.db import YewuCuowu
from backend.federated.moxing import MlpMoxing

BANBEN = '1.0.0'

# 配置项：键 → (默认值, 说明)
MOREN_PEIZHI = {
    'xunlian.zuidabingfa': ('3', '同时训练任务上限'),
    'beifen.baoliu': ('7', '备份保留份数'),
    'rizhi.baoliu_tianshu': ('90', '日志保留天数'),
}
rizhi = logging.getLogger('pingtai')


def jiankang() -> dict:
    """数据库与模型自检。"""
    try:
        hang = dao.chaxun_yi('SELECT COUNT(*) AS n FROM yonghu')
        yonghu_shu = int(hang['n']) if hang else 0
        shujuku = 'zhengchang'
    except Exception as cuowu:
        rizhi.exception('健康检查数据库访问失败')
        yonghu_shu = 0
        shujuku = 'yichang'
    moxing = MlpMoxing()
    return {
        'zhuangtai': 'ok' if shujuku == 'zhengchang' else 'error',
        'shijian': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'shujuku': shujuku,
        'yonghu_shu': yonghu_shu,
        'moxing': 'mlp_8_16_2',
        'canshu_weidu': moxing.weidu,
        'banben': BANBEN,
    }


def peizhi_liechu() -> list[dict]:
    """首次访问时写入默认配置，返回全部配置。"""
    xianyou = {x['jian'] for x in dao.peizhi_liechu()}
    for jian, (zhi, shuoming) in MOREN_PEIZHI.items():
        if jian not in xianyou:
            dao.peizhi_baocun(jian, zhi, shuoming)
    return dao.peizhi_liechu()


def peizhi_gengxin(yonghu: dict, jian: str, zhi: str) -> dict:
    from backend.services.guanli_fuwu import _yaoqiu_guanli
    _yaoqiu_guanli(yonghu)
    if jian not in MOREN_PEIZHI:
        raise YewuCuowu(4005, f'未知配置项：{jian}')
    try:
        shuzhi = int(zhi)
    except (TypeError, ValueError):
        raise YewuCuowu(4005, '配置值必须是整数')
    if shuzhi < 0 or shuzhi > 100000:
        raise YewuCuowu(4005, '配置值超出允许范围（0～100000）')
    dao.peizhi_baocun(jian, str(shuzhi), MOREN_PEIZHI[jian][1])
    dao.xie_rizhi(yonghu['id'], '更新系统配置', 'xitong', None, 'chenggong',
                  f'{jian} -> {shuzhi}')
    return dao.peizhi_an_jian(jian)


def xinxi() -> dict:
    return {
        'mingcheng': '隐私计算数据共享平台',
        'banben': BANBEN,
        'mingti': '联邦学习 + 差分隐私',
        'moxing': {
            'mingcheng': 'mlp_8_16_2',
            'shuru_weidu': 8,
            'yincang_weidu': 16,
            'shuchu_weidu': 2,
            'canshu_weidu': MlpMoxing().weidu,
        },
        'yinsi': {
            'jizhi': 'Laplace',
            'meilun_eps_default': 0.5,
            'jiancai_yuzhi_default': 1.0,
        },
        'juese': [
            {'zhi': 'tigongfang', 'mingcheng': '数据提供方'},
            {'zhi': 'shiyongfang', 'mingcheng': '数据使用方'},
            {'zhi': 'guanliyuan', 'mingcheng': '系统管理员'},
        ],
        # 只暴露逻辑名称，不返回绝对路径
        'lujing': {
            'shujuku': SHUJUKU_LUJING.name,
            'canshu': CANSHU_MULU.name,
        },
    }

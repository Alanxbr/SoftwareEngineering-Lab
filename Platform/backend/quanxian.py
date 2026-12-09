"""权限点与角色映射：把“角色”细化成可组合的权限。

路由通过 yaoqiu_quanxian('xxx:yyy') 声明所需权限，管理员默认拥有全部；
新增角色时只改这里的映射，不用动路由代码。
"""

from backend.db import YewuCuowu
from backend.deps import CUOWU_QUANXIAN

# 权限点：模块:操作
QUANXIAN_DINGYI = {
    'yonghu:liechu', 'yonghu:gengxin',
    'shuju:liechu', 'shuju:dengji', 'shuju:gengxin', 'shuju:pipeline',
    'xunlian:liechu', 'xunlian:chuangjian', 'xunlian:qidong',
    'xunlian:quxian', 'xunlian:yinsi', 'xunlian:liushi',
    'kehuduan:chakan', 'kehuduan:tijiao',
    'guanli:renwu', 'guanli:rizhi', 'guanli:beifen',
    'xitong:peizhi',
}

JIAOSE_QUANXIAN = {
    'guanliyuan': set(QUANXIAN_DINGYI),
    'tigongfang': {
        'shuju:liechu', 'shuju:dengji', 'shuju:gengxin', 'shuju:pipeline',
        'xunlian:liechu', 'xunlian:quxian', 'xunlian:yinsi', 'xunlian:liushi',
        'kehuduan:chakan', 'kehuduan:tijiao',
    },
    'shiyongfang': {
        'shuju:liechu', 'xunlian:liechu', 'xunlian:chuangjian',
        'xunlian:qidong', 'xunlian:quxian', 'xunlian:yinsi',
        'xunlian:liushi', 'kehuduan:chakan', 'kehuduan:tijiao',
    },
}


def you_quanxian(jiaose: str, quanxian: str) -> bool:
    return quanxian in JIAOSE_QUANXIAN.get(jiaose, set())


def yaoqiu_quanxian(*quanxian: str):
    """生成 FastAPI 依赖：当前用户缺少任一权限时返回 4030。"""
    from fastapi import Depends
    from backend.deps import dangqian_yonghu

    weizhi = set(quanxian)

    def jiancha(yonghu: dict = Depends(dangqian_yonghu)) -> dict:
        jiaose = yonghu.get('jiaose', '')
        if jiaose == 'guanliyuan':
            return yonghu
        queshi = [q for q in weizhi if not you_quanxian(jiaose, q)]
        if queshi:
            raise YewuCuowu(CUOWU_QUANXIAN,
                            f'当前角色缺少权限：{queshi[0]}', 403)
        return yonghu

    return jiancha

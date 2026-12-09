"""系统自检：数据库、目录、密钥、任务与并发状况。"""

import os

from backend import dao
from backend.config import (BEIFEN_MULU, CANSHU_MULU, MIYAO_LUJING,
                            SHUJU_MULU, SHUJUKU_LUJING)
from backend.federated import xietiao


def _xiang(ming: str, zhuangtai: str, xiangqing: str, jianyi: str = '') -> dict:
    return {'ming': ming, 'zhuangtai': zhuangtai, 'xiangqing': xiangqing,
            'jianyi': jianyi}


def zijian() -> dict:
    xiang = []
    # 数据库
    try:
        dao.chaxun_yi('SELECT 1 AS ok')
        biao = dao.chaxun_yi(
            "SELECT COUNT(*) AS n FROM sqlite_master WHERE type = 'table'")
        xiang.append(_xiang('数据库', 'ok', f'连接正常，{biao["n"]} 张表'))
    except Exception as e:
        xiang.append(_xiang('数据库', 'error', f'访问失败：{str(e)[:80]}',
                            '检查数据目录权限与磁盘空间'))

    # 目录
    for ming, mulu in (('数据目录', SHUJU_MULU), ('备份目录', BEIFEN_MULU),
                       ('参数目录', CANSHU_MULU)):
        if not mulu.exists():
            xiang.append(_xiang(ming, 'warn', f'{mulu} 不存在', '启动服务会自动创建'))
        elif not os.access(mulu, os.W_OK):
            xiang.append(_xiang(ming, 'error', f'{mulu} 不可写', '修正目录权限'))
        else:
            xiang.append(_xiang(ming, 'ok', str(mulu)))

    # 密钥
    if MIYAO_LUJING.exists():
        xiang.append(_xiang('JWT 密钥', 'ok', '已生成并持久化'))
    else:
        xiang.append(_xiang('JWT 密钥', 'warn', '尚未生成',
                            '首次登录会生成，或检查数据目录'))

    # 数据库文件
    if SHUJUKU_LUJING.exists():
        daxiao = SHUJUKU_LUJING.stat().st_size / 1024
        xiang.append(_xiang('数据库文件', 'ok', f'{daxiao:.1f} KB'))
    else:
        xiang.append(_xiang('数据库文件', 'warn', '文件不存在'))

    # 任务
    try:
        yichang = dao.chaxun_yi(
            "SELECT COUNT(*) AS n FROM xunlian_renwu WHERE zhuangtai = 'yichang'")
        shu = int(yichang['n']) if yichang else 0
        if shu:
            xiang.append(_xiang('异常任务', 'warn', f'{shu} 个任务处于异常',
                                '在任务详情中查看错误信息并重新排队'))
        else:
            xiang.append(_xiang('异常任务', 'ok', '无异常任务'))
    except Exception:
        pass

    # 并发
    bingfa = xietiao.bingfa_shu()
    xiang.append(_xiang('训练并发', 'ok' if bingfa < xietiao.ZUIDA_BINGFA
                        else 'warn',
                        f'{bingfa} / {xietiao.ZUIDA_BINGFA}'))

    # 排队
    try:
        duilie = dao.duilie_tongji()
        dengdai = int(duilie.get('dengdai') or 0)
        xiang.append(_xiang('调度队列', 'ok' if not dengdai else 'info',
                            f'{dengdai} 个任务等待调度'))
    except Exception:
        pass

    zhong = 'error' if any(x['zhuangtai'] == 'error' for x in xiang) else (
        'warn' if any(x['zhuangtai'] == 'warn' for x in xiang) else 'ok')
    return {'zhuangtai': zhong, 'xiang': xiang}


def renwu_duibi(yonghu: dict, ids: list[int]) -> dict:
    """多任务曲线对比：校验可见性后返回各自的轮次指标。"""
    from backend.services import xunlian_fuwu
    if not ids:
        raise ValueError('至少选择一个任务')
    jieguo = []
    for rid in ids:
        renwu = xunlian_fuwu._qu_renwu(int(rid))
        xunlian_fuwu._kejian(yonghu, renwu)
        lunci = dao.lunci_liechu(int(rid))
        zuihou = lunci[-1] if lunci else None
        jieguo.append({
            'id': int(rid), 'mingcheng': renwu['mingcheng'],
            'zhuangtai': renwu['zhuangtai'],
            'lunshu': len(lunci),
            'zhunquelv': float(zuihou['zhunquelv']) if zuihou else 0.0,
            'sunshi': float(zuihou['sunshi']) if zuihou else 0.0,
            'quxian': [{'lunci': int(x['lunci_hao']),
                        'sunshi': float(x['sunshi']),
                        'zhunquelv': float(x['zhunquelv'])} for x in lunci],
        })
    zuiyou = max(jieguo, key=lambda x: x['zhunquelv'])
    return {'renwu': jieguo, 'zuiyou': zuiyou}

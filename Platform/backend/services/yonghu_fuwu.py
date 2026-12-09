"""用户注册、登录与账号管理。"""

import sqlite3
from datetime import datetime, timedelta

from backend import dao
from backend.db import YewuCuowu
from backend.deps import CUOWU_QUANXIAN
from backend.limiter import xianliu
from backend.schemas import DengluRuku, ZhuceRuku
from backend.security import (
    JIASHI_HASH,
    chuangjian_token,
    jiayi_mima,
    jiancha_mima_qiangdu,
    shengcheng_shua_xin,
    shua_xin_hash,
    yanzheng_mima,
)

SHUA_XIN_TIANSHU = 7

CUOWU_CHONGMING = 4006
CUOWU_CANSHU = 4005


def zhuce(shuru: ZhuceRuku, ip: str = '') -> dict:
    """注册数据提供方或数据使用方。"""
    wenti = jiancha_mima_qiangdu(shuru.mima)
    if wenti:
        raise YewuCuowu(CUOWU_CANSHU, wenti)
    if dao.yonghu_an_ming(shuru.yonghuming):
        dao.xie_rizhi(None, '用户注册', 'yonghu', None, 'shibai',
                      f'用户名重复：{shuru.yonghuming}', ip)
        raise YewuCuowu(CUOWU_CHONGMING, '用户名已被占用', 409)
    try:
        yonghu_id = dao.chuangjian_yonghu(
            shuru.yonghuming, jiayi_mima(shuru.mima), shuru.youxiang,
            shuru.jiaose,
        )
    except sqlite3.IntegrityError:
        # 并发注册同名账号时，唯一约束兜底，仍然按“用户名被占用”返回
        raise YewuCuowu(CUOWU_CHONGMING, '用户名已被占用', 409)
    dao.xie_rizhi(yonghu_id, '用户注册', 'yonghu', yonghu_id, 'chenggong',
                  f'角色：{shuru.jiaose}', ip)
    return {'id': yonghu_id, 'yonghuming': shuru.yonghuming,
            'youxiang': shuru.youxiang, 'jiaose': shuru.jiaose,
            'zhuangtai': 'zhengchang'}


def _fa_shua_xin(yonghu_id: int) -> tuple[str, str]:
    mingwen, hashzhi = shengcheng_shua_xin()
    guoqi = (datetime.now() + timedelta(days=SHUA_XIN_TIANSHU)).strftime(
        '%Y-%m-%d %H:%M:%S')
    dao.charu_shua_xin(yonghu_id, hashzhi, guoqi)
    return mingwen, guoqi


def denglu(shuru: DengluRuku, ip: str = '') -> dict:
    """校验用户名密码并签发访问令牌与刷新令牌。"""
    jian = f'{ip}|{shuru.yonghuming}'
    try:
        xianliu.jiancha(jian)
    except ValueError as e:
        raise YewuCuowu(4031, str(e), 429)
    yonghu = dao.yonghu_an_ming(shuru.yonghuming)
    if not yonghu:
        # 未知用户也执行一次 bcrypt，避免响应时间暴露用户名是否存在
        yanzheng_mima(shuru.mima, JIASHI_HASH)
        xianliu.shibai(jian)
        dao.xie_rizhi(None, '用户登录', 'yonghu', None, 'shibai',
                      f'登录失败：{shuru.yonghuming}', ip)
        raise YewuCuowu(4010, '用户名或密码错误', 401)
    if not yanzheng_mima(shuru.mima, yonghu['mima_hash']):
        xianliu.shibai(jian)
        dao.xie_rizhi(yonghu['id'], '用户登录', 'yonghu', yonghu['id'], 'shibai',
                      f'登录失败：{shuru.yonghuming}', ip)
        raise YewuCuowu(4010, '用户名或密码错误', 401)
    if yonghu['zhuangtai'] != 'zhengchang':
        dao.xie_rizhi(yonghu['id'], '用户登录', 'yonghu', yonghu['id'],
                      'yuequan', '账号已停用', ip)
        raise YewuCuowu(CUOWU_QUANXIAN, '账号已被停用，请联系管理员', 403)
    xianliu.chenggong(jian)
    token = chuangjian_token(yonghu)
    shua_xin, shua_xin_guoqi = _fa_shua_xin(yonghu['id'])
    dao.xie_rizhi(yonghu['id'], '用户登录', 'yonghu', yonghu['id'],
                  'chenggong', f'角色：{yonghu["jiaose"]}', ip)
    yonghu.pop('mima_hash', None)
    return {'token': token, 'shua_xin': shua_xin,
            'shua_xin_guoqi': shua_xin_guoqi, 'user': yonghu}


def shuaxin(shua_xin: str, ip: str = '') -> dict:
    """用刷新令牌换一对新令牌；旧刷新令牌立即作废（轮换）。"""
    hashzhi = shua_xin_hash(shua_xin)
    hang = dao.shua_xin_youxiao(hashzhi)
    if not hang:
        raise YewuCuowu(4010, '刷新令牌无效或已过期', 401)
    if hang['zhuangtai'] != 'zhengchang':
        raise YewuCuowu(CUOWU_QUANXIAN, '账号已被停用', 403)
    yonghu = dao.yonghu_an_id(hang['yonghu_id'])
    if not yonghu:
        raise YewuCuowu(4010, '用户不存在', 401)
    dao.chexiao_shua_xin(hashzhi)
    token = chuangjian_token(yonghu)
    xin, xin_guoqi = _fa_shua_xin(yonghu['id'])
    yonghu.pop('mima_hash', None)
    dao.xie_rizhi(yonghu['id'], '刷新令牌', 'yonghu', yonghu['id'],
                  'chenggong', '访问令牌已续期', ip)
    return {'token': token, 'shua_xin': xin,
            'shua_xin_guoqi': xin_guoqi, 'user': yonghu}


def tuichu(shua_xin: str, ip: str = '') -> dict:
    """注销刷新令牌。访问令牌有效期短，到期自然失效。"""
    hashzhi = shua_xin_hash(shua_xin)
    hang = dao.shua_xin_youxiao(hashzhi)
    dao.chexiao_shua_xin(hashzhi)
    if hang:
        dao.xie_rizhi(hang['yonghu_id'], '用户退出', 'yonghu',
                      hang['yonghu_id'], 'chenggong', '刷新令牌已注销', ip)
    return {'tuichu': True}


def liechu(yonghu: dict, ye: int, meiye: int) -> dict:
    """管理员分页查看用户。"""
    if yonghu['jiaose'] != 'guanliyuan':
        raise YewuCuowu(CUOWU_QUANXIAN, '仅管理员可查看用户列表', 403)
    return dao.yonghu_liechu(ye, meiye, guanli=True)


def gengxin_zhuangtai(caozuozhe: dict, yonghu_id: int, zhuangtai: str,
                      ip: str = '') -> dict:
    """启用或停用账号，管理员账号保护。"""
    if caozuozhe['jiaose'] != 'guanliyuan':
        raise YewuCuowu(CUOWU_QUANXIAN, '仅管理员可操作账号', 403)
    mubiao = dao.yonghu_an_id(yonghu_id)
    if not mubiao:
        raise YewuCuowu(4040, '用户不存在', 404)
    if mubiao['jiaose'] == 'guanliyuan':
        raise YewuCuowu(CUOWU_QUANXIAN, '不能停用管理员账号', 403)
    if mubiao['id'] == caozuozhe['id']:
        raise YewuCuowu(CUOWU_QUANXIAN, '不能修改自己的账号状态', 403)
    dao.yonghu_gengxin_zhuangtai(yonghu_id, zhuangtai)
    dao.xie_rizhi(caozuozhe['id'], '账号状态变更', 'yonghu', yonghu_id,
                  'chenggong', f'{mubiao["yonghuming"]} -> {zhuangtai}', ip)
    mubiao['zhuangtai'] = zhuangtai
    mubiao.pop('mima_hash', None)
    return mubiao

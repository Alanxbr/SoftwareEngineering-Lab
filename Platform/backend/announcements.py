"""系统公告与用户偏好。"""

from backend import dao
from backend.db import YewuCuowu


def _yaoqiu_guanli(yonghu: dict) -> None:
    if yonghu['jiaose'] != 'guanliyuan':
        raise YewuCuowu(4030, '仅管理员可管理公告', 403)


def gonggao_liechu() -> list[dict]:
    return dao.chaxun_duo('SELECT * FROM gonggao ORDER BY id DESC')


def gonggao_dangqian() -> list[dict]:
    return dao.chaxun_duo(
        'SELECT * FROM gonggao WHERE qiyong = 1 ORDER BY id DESC LIMIT 3')


def gonggao_chuangjian(yonghu: dict, biaoti: str, neirong: str,
                       qiyong: bool = True) -> dict:
    _yaoqiu_guanli(yonghu)
    gid = dao.zhixing(
        'INSERT INTO gonggao (biaoti, neirong, qiyong) VALUES (?, ?, ?)',
        (biaoti, neirong, 1 if qiyong else 0))
    return dao.chaxun_yi('SELECT * FROM gonggao WHERE id = ?', (gid,))


def gonggao_gengxin(yonghu: dict, gid: int, biaoti: str, neirong: str,
                    qiyong: bool) -> dict:
    _yaoqiu_guanli(yonghu)
    if not dao.chaxun_yi('SELECT id FROM gonggao WHERE id = ?', (gid,)):
        raise YewuCuowu(4040, '公告不存在', 404)
    dao.zhixing('UPDATE gonggao SET biaoti = ?, neirong = ?, qiyong = ? '
                'WHERE id = ?', (biaoti, neirong, 1 if qiyong else 0, gid))
    return dao.chaxun_yi('SELECT * FROM gonggao WHERE id = ?', (gid,))


def gonggao_shanchu(yonghu: dict, gid: int) -> dict:
    _yaoqiu_guanli(yonghu)
    if not dao.zhixing_hang('DELETE FROM gonggao WHERE id = ?', (gid,)):
        raise YewuCuowu(4040, '公告不存在', 404)
    return {'shanchu': True}


# ---------------------------------------------------------------- 偏好
MOREN_PIANHAO = {'zhuti': 'light', 'meiye': '20', 'zidong_shuaxin': '1'}


def pianhao_liechu(yonghu: dict) -> dict:
    hang = dao.chaxun_duo(
        'SELECT jian, zhi FROM yonghu_pianhao WHERE yonghu_id = ?',
        (int(yonghu['id']),))
    jieguo = dict(MOREN_PIANHAO)
    jieguo.update({x['jian']: x['zhi'] for x in hang})
    return jieguo


def pianhao_gengxin(yonghu: dict, jian: str, zhi: str) -> dict:
    if jian not in MOREN_PIANHAO:
        raise YewuCuowu(4005, f'未知偏好项：{jian}')
    dao.zhixing(
        'INSERT INTO yonghu_pianhao (yonghu_id, jian, zhi) VALUES (?, ?, ?) '
        'ON CONFLICT(yonghu_id, jian) DO UPDATE SET zhi = excluded.zhi',
        (int(yonghu['id']), jian, str(zhi)[:100]))
    return pianhao_liechu(yonghu)

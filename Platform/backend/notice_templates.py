"""通知模板：管理常用通知文案，支持变量替换。"""

from backend import dao
from backend.db import YewuCuowu

MOREN_MOBAN = [
    ('训练完成', '训练完成：{renwu}', '任务 {renwu} 已完成 {lunshu} 轮，'
     '累计 ε={eps}', 'good'),
    ('训练异常', '训练异常：{renwu}', '任务 {renwu} 异常终止：{yuanyin}',
     'bad'),
    ('预算提醒', '隐私预算提醒', '任务 {renwu} 已使用 {eps}，请关注剩余预算',
     'warn'),
]


def _yaoqiu_guanli(yonghu: dict) -> None:
    if yonghu['jiaose'] != 'guanliyuan':
        raise YewuCuowu(4030, '仅管理员可管理通知模板', 403)


def liechu(yonghu: dict) -> list[dict]:
    _yaoqiu_guanli(yonghu)
    return dao.chaxun_duo('SELECT * FROM tongzhi_moban ORDER BY id')


def chushihua() -> None:
    """首次访问时写入默认模板。"""
    if dao.chaxun_yi('SELECT COUNT(*) AS n FROM tongzhi_moban')['n']:
        return
    for ming, biaoti, neirong, leixing in MOREN_MOBAN:
        dao.zhixing(
            'INSERT INTO tongzhi_moban (mingcheng, biaoti, neirong, leixing) '
            'VALUES (?, ?, ?, ?)', (ming, biaoti, neirong, leixing))


def chuangjian(yonghu: dict, shuru) -> dict:
    _yaoqiu_guanli(yonghu)
    tid = dao.zhixing(
        'INSERT INTO tongzhi_moban (mingcheng, biaoti, neirong, leixing) '
        'VALUES (?, ?, ?, ?)',
        (shuru.mingcheng, shuru.biaoti, shuru.neirong, shuru.leixing))
    return dao.chaxun_yi('SELECT * FROM tongzhi_moban WHERE id = ?', (tid,))


def gengxin(yonghu: dict, tid: int, shuru) -> dict:
    _yaoqiu_guanli(yonghu)
    if not dao.chaxun_yi('SELECT id FROM tongzhi_moban WHERE id = ?', (tid,)):
        raise YewuCuowu(4040, '模板不存在', 404)
    dao.zhixing(
        'UPDATE tongzhi_moban SET mingcheng = ?, biaoti = ?, neirong = ?, '
        'leixing = ? WHERE id = ?',
        (shuru.mingcheng, shuru.biaoti, shuru.neirong, shuru.leixing, tid))
    return dao.chaxun_yi('SELECT * FROM tongzhi_moban WHERE id = ?', (tid,))


def shanchu(yonghu: dict, tid: int) -> dict:
    _yaoqiu_guanli(yonghu)
    hang = dao.zhixing_hang('DELETE FROM tongzhi_moban WHERE id = ?', (tid,))
    if not hang:
        raise YewuCuowu(4040, '模板不存在', 404)
    return {'shanchu': True}


def yulan(tid: int, bianliang: dict) -> dict:
    hang = dao.chaxun_yi('SELECT * FROM tongzhi_moban WHERE id = ?', (tid,))
    if not hang:
        raise YewuCuowu(4040, '模板不存在', 404)
    try:
        biaoti = hang['biaoti'].format(**bianliang)
        neirong = hang['neirong'].format(**bianliang)
    except KeyError as e:
        raise YewuCuowu(4005, f'缺少变量：{e.args[0]}')
    return {'mingcheng': hang['mingcheng'], 'biaoti': biaoti,
            'neirong': neirong, 'leixing': hang['leixing']}

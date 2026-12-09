"""站内通知：训练完成、异常等事件推送给任务创建者。"""

from backend import dao
from backend.db import YewuCuowu


def fabu(yonghu_id: int, biaoti: str, neirong: str = '',
         leixing: str = 'info') -> int:
    if not yonghu_id:
        return 0
    return dao.tongzhi_charu(int(yonghu_id), biaoti[:120], neirong[:500],
                             leixing)


def liechu(yonghu: dict, ye: int = 1, meiye: int = 20,
           zhi_weidu: bool = False) -> dict:
    return dao.tongzhi_liechu(int(yonghu['id']), ye, meiye, zhi_weidu)


def weidu_shu(yonghu: dict) -> dict:
    return {'weidu': dao.tongzhi_weidu_shu(int(yonghu['id']))}


def biaoji_yidu(yonghu: dict, tongzhi_id: int | None = None) -> dict:
    if tongzhi_id is not None:
        hang = dao.chaxun_yi(
            'SELECT id FROM tongzhi WHERE id = ? AND yonghu_id = ?',
            (tongzhi_id, int(yonghu['id'])))
        if not hang:
            raise YewuCuowu(4040, '通知不存在', 404)
    shu = dao.tongzhi_biaoji_yidu(int(yonghu['id']), tongzhi_id)
    return {'gengxin': shu, 'weidu': dao.tongzhi_weidu_shu(int(yonghu['id']))}


def qingli(yonghu: dict) -> dict:
    return {'shanchu': dao.tongzhi_qingli(int(yonghu['id']))}

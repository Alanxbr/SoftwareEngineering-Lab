"""批量操作接口：登记数据集、离线评估、登记版本。"""

from fastapi import APIRouter, Depends

from backend import batch, xiangying
from backend.deps import dangqian_yonghu
from backend.schemas import IdsRuku, PiliangBanbenRuku, PiliangShujuRuku

router = APIRouter(prefix='/piliang', tags=['批量操作'])


@router.post('/shuju')
def piliang_shuju(shuru: PiliangShujuRuku,
                  yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(batch.dengji_shuju(yonghu, shuru.xiang),
                               '批量登记完成')


@router.post('/pinggu')
def piliang_pinggu(shuru: IdsRuku, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(batch.pinggu_renwu(yonghu, shuru.ids),
                               '批量评估完成')


@router.post('/banben')
def piliang_banben(shuru: PiliangBanbenRuku,
                   yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(batch.zhuce_banben(yonghu, shuru.xiang),
                               '批量登记完成')

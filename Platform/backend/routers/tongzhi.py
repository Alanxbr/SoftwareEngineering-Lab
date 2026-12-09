"""站内通知接口。"""

from fastapi import APIRouter, Depends, Query

from backend import notice, notice_templates, xiangying
from backend.deps import dangqian_yonghu
from backend.schemas import TongzhiMobanRuku

router = APIRouter(prefix='/tongzhi', tags=['通知'])


@router.get('/moban')
def moban_liechu(yonghu: dict = Depends(dangqian_yonghu)):
    notice_templates.chushihua()
    return xiangying.chenggong(notice_templates.liechu(yonghu))


@router.post('/moban')
def moban_chuangjian(shuru: TongzhiMobanRuku,
                     yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        notice_templates.chuangjian(yonghu, shuru), '模板已创建')


@router.patch('/moban/{tid}')
def moban_gengxin(tid: int, shuru: TongzhiMobanRuku,
                  yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        notice_templates.gengxin(yonghu, tid, shuru), '模板已更新')


@router.delete('/moban/{tid}')
def moban_shanchu(tid: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        notice_templates.shanchu(yonghu, tid), '模板已删除')


@router.post('/moban/{tid}/yulan')
def moban_yulan(tid: int, bianliang: dict,
                yonghu: dict = Depends(dangqian_yonghu)):
    notice_templates._yaoqiu_guanli(yonghu)
    return xiangying.chenggong(notice_templates.yulan(tid, bianliang))


@router.get('')
def liechu(zhi_weidu: bool = False, ye: int = Query(1, ge=1),
           meiye: int = Query(20, ge=1, le=100),
           yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(notice.liechu(yonghu, ye, meiye, zhi_weidu))


@router.get('/weidu')
def weidu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(notice.weidu_shu(yonghu))


@router.patch('/{tongzhi_id}/du')
def biaoji_yidu(tongzhi_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(notice.biaoji_yidu(yonghu, tongzhi_id),
                               '已标记为已读')


@router.post('/quanbu_du')
def quanbu_yidu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(notice.biaoji_yidu(yonghu), '全部已读')


@router.delete('')
def qingli(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(notice.qingli(yonghu), '通知已清空')

"""运维增强接口：任务模板、告警规则、模型版本与实验跟踪。"""

from fastapi import APIRouter, Depends, Query, Request

from backend import (alerts, experiments, inference, templates, versions,
                     xiangying)
from backend.deps import dangqian_yonghu, kehu_ip
from backend.schemas import (BanbenRuku, GaojingRuku, IdsRuku,
                             MobanCongRenwuRuku, MobanYingyongRuku, ShiyanRuku,
                             YuceRuku)

router = APIRouter(tags=['运维增强'])


# ---------------------------------------------------------------- 任务模板
@router.post('/moban')
def moban_chuangjian(shuru: MobanCongRenwuRuku,
                     yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        templates.cong_renwu(yonghu, shuru.renwu_id, shuru.mingcheng),
        '模板已保存')


@router.get('/moban')
def moban_liechu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(templates.liechu(yonghu))


@router.delete('/moban/{moban_id}')
def moban_shanchu(moban_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(templates.shanchu(yonghu, moban_id), '模板已删除')


@router.post('/moban/{moban_id}/yingyong')
def moban_yingyong(moban_id: int, shuru: MobanYingyongRuku, request: Request,
                   yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        templates.yingyong(yonghu, moban_id, shuru, kehu_ip(request)),
        '已用模板创建任务')


# ---------------------------------------------------------------- 告警
@router.get('/gaojing')
def gaojing_liechu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(alerts.liechu(yonghu))


@router.post('/gaojing')
def gaojing_chuangjian(shuru: GaojingRuku,
                       yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(alerts.chuangjian(yonghu, shuru), '规则已创建')


@router.patch('/gaojing/{guize_id}')
def gaojing_gengxin(guize_id: int, shuru: GaojingRuku,
                    yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(alerts.gengxin(yonghu, guize_id, shuru),
                               '规则已更新')


@router.delete('/gaojing/{guize_id}')
def gaojing_shanchu(guize_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(alerts.shanchu(yonghu, guize_id), '规则已删除')


@router.post('/gaojing/pinggu')
def gaojing_pinggu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(alerts.pinggu(yonghu), '评估完成')


@router.get('/gaojing/jilu')
def gaojing_jilu(guize_id: int | None = None,
                 shuliang: int = Query(50, ge=1, le=500),
                 yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(alerts.jilu(yonghu, guize_id, shuliang))


# ---------------------------------------------------------------- 模型版本
@router.post('/moxing/banben')
def banben_zhuce(shuru: BanbenRuku,
                 yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(versions.zhuce(yonghu, shuru), '版本已登记')


@router.get('/moxing/banben')
def banben_liechu(renwu_id: int | None = None,
                  yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(versions.liechu(yonghu, renwu_id))


@router.delete('/moxing/banben/{banben_id}')
def banben_shanchu(banben_id: int,
                   yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(versions.shanchu(yonghu, banben_id), '版本已删除')


@router.post('/moxing/banben/duibi')
def banben_duibi(shuru: IdsRuku, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(versions.duibi(yonghu, shuru.ids))


@router.post('/moxing/yuce')
def moxing_yuce(shuru: YuceRuku, yonghu: dict = Depends(dangqian_yonghu)):
    """用已登记的模型版本对单个样本做预测。"""
    return xiangying.chenggong(inference.yuce(yonghu, shuru))


# ---------------------------------------------------------------- 实验
@router.post('/shiyan')
def shiyan_chuangjian(shuru: ShiyanRuku,
                      yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(experiments.chuangjian(yonghu, shuru),
                               '实验已记录')


@router.get('/shiyan')
def shiyan_liechu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(experiments.liechu(yonghu))


@router.delete('/shiyan/{shiyan_id}')
def shiyan_shanchu(shiyan_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(experiments.shanchu(yonghu, shiyan_id),
                               '实验已删除')


@router.post('/shiyan/duibi')
def shiyan_duibi(shuru: IdsRuku, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(experiments.duibi(yonghu, shuru.ids))

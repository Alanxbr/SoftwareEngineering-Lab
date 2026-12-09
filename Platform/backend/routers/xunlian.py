"""联邦训练任务接口。"""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse

from backend import diagnose, report, xiangying
from backend.deps import dangqian_yonghu, kehu_ip
from backend.schemas import PaiduiRuku, RenwuRuku
from backend.scheduler import duilie_fuwu
from backend.services import xunlian_fuwu

router = APIRouter(prefix='/xunlian', tags=['联邦训练'])


@router.post('')
def chuangjian(shuru: RenwuRuku, request: Request,
               yonghu: dict = Depends(dangqian_yonghu)):
    """数据使用方创建联邦训练任务。"""
    return xiangying.chenggong(
        xunlian_fuwu.chuangjian(yonghu, shuru, kehu_ip(request)), '任务创建成功')


@router.get('')
def liechu(zhuangtai: str = '', ye: int = Query(1, ge=1),
           meiye: int = Query(20, ge=1, le=100),
           yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(xunlian_fuwu.liechu(yonghu, zhuangtai, ye, meiye))


@router.get('/duibi')
def renwu_duibi(ids: str = '', yonghu: dict = Depends(dangqian_yonghu)):
    """多个任务的曲线与最终指标对比，ids 用逗号分隔。"""
    id_list = [int(x) for x in ids.split(',') if x.strip().isdigit()]
    try:
        return xiangying.chenggong(diagnose.renwu_duibi(yonghu, id_list))
    except ValueError as e:
        from backend.db import YewuCuowu
        raise YewuCuowu(4005, str(e))


@router.get('/duilie')
def duilie_liechu(zhuangtai: str = '',
                  yonghu: dict = Depends(dangqian_yonghu)):
    """调度队列；普通用户只看到自己创建的任务。"""
    return xiangying.chenggong(duilie_fuwu.duilie_liechu(yonghu, zhuangtai))


@router.delete('/duilie/{renwu_id}')
def duilie_quxiao(renwu_id: int, request: Request,
                  yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        duilie_fuwu.quxiao_paidui(yonghu, renwu_id, kehu_ip(request)),
        '已取消排队')


@router.post('/{renwu_id}/paidui')
def paidui(renwu_id: int, shuru: PaiduiRuku, request: Request,
           yonghu: dict = Depends(dangqian_yonghu)):
    """把任务放入调度队列，支持优先级与断点续训。"""
    return xiangying.chenggong(
        duilie_fuwu.paidui(yonghu, renwu_id, shuru, kehu_ip(request)),
        '已加入队列')


@router.get('/{renwu_id}')
def xiangqing(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(xunlian_fuwu.xiangqing(yonghu, renwu_id))


@router.post('/{renwu_id}/qidong')
def qidong(renwu_id: int, request: Request,
           yonghu: dict = Depends(dangqian_yonghu)):
    """启动联邦训练（后台线程）。"""
    return xiangying.chenggong(
        xunlian_fuwu.qidong(yonghu, renwu_id, kehu_ip(request)), '训练已启动')


@router.get('/{renwu_id}/quxian')
def quxian(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    """损失与准确率曲线。"""
    return xiangying.chenggong(xunlian_fuwu.quxian(yonghu, renwu_id))


@router.get('/{renwu_id}/yinsi')
def yinsi(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    """隐私预算使用情况。"""
    return xiangying.chenggong(xunlian_fuwu.yinsi(yonghu, renwu_id))


@router.get('/{renwu_id}/yinsi/kuaiji')
def yinsi_kuaiji(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    """RDP 隐私会计报告。"""
    return xiangying.chenggong(
        xunlian_fuwu.yinsi_kuaiji(yonghu, renwu_id))


@router.get('/{renwu_id}/pinggu')
def pinggu(renwu_id: int, lunci: int | None = None,
           yonghu: dict = Depends(dangqian_yonghu)):
    """离线评估某一轮（默认最新一轮）的全局模型。"""
    from backend.evaluation import pinggu_lunci
    return xiangying.chenggong(pinggu_lunci(yonghu, renwu_id, lunci))


@router.get('/{renwu_id}/pinggu/zonglan')
def pinggu_zonglan(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    """逐轮离线评估，返回指标的轮次变化。"""
    from backend.evaluation import pinggu_zonglan
    return xiangying.chenggong(pinggu_zonglan(yonghu, renwu_id))


@router.get('/{renwu_id}/baogao', response_class=HTMLResponse)
def baogao(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    """生成独立 HTML 训练报告（内嵌 SVG 曲线）。"""
    return HTMLResponse(report.renwu_baogao(yonghu, renwu_id))

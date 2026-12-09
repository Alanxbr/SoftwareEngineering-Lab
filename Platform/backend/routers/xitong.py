"""系统信息、健康检查、监控指标与配置中心。"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from backend import diagnose, jiankong, xiangying
from backend.quanxian import yaoqiu_quanxian
from backend.schemas import PeizhiRuku
from backend.services import xitong_fuwu

router = APIRouter(prefix='/xitong', tags=['系统'])


@router.get('/jiankang')
def jiankang():
    """健康检查；数据库不可用时返回 503，便于监控摘除实例。"""
    jieguo = xitong_fuwu.jiankang()
    if jieguo.get('zhuangtai') != 'ok':
        return JSONResponse(status_code=503,
                            content=xiangying.shibai(5000, '数据库不可用'))
    return xiangying.chenggong(jieguo)


@router.get('/xinxi')
def xinxi():
    """平台与模型信息。"""
    return xiangying.chenggong(xitong_fuwu.xinxi())


@router.get('/metrics')
def metrics():
    """Prometheus 文本格式的运行指标。"""
    return PlainTextResponse(jiankong.jiankong.wenben())


@router.get('/zijian')
def zijian():
    """系统自检：数据库、目录、密钥、任务与并发。"""
    return xiangying.chenggong(diagnose.zijian())


@router.get('/peizhi')
def peizhi_liechu(yonghu: dict = Depends(yaoqiu_quanxian('xitong:peizhi'))):
    return xiangying.chenggong(xitong_fuwu.peizhi_liechu())


@router.patch('/peizhi/{jian}')
def peizhi_gengxin(jian: str, shuru: PeizhiRuku, request: Request,
                   yonghu: dict = Depends(yaoqiu_quanxian('xitong:peizhi'))):
    return xiangying.chenggong(
        xitong_fuwu.peizhi_gengxin(yonghu, jian, shuru.zhi), '配置已更新')

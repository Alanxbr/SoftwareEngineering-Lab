"""数据集接口。"""

from fastapi import APIRouter, Depends, Query, Request

from backend import xiangying
from backend.deps import dangqian_yonghu, kehu_ip
from backend.ml import leixing_liebiao
from backend.schemas import (QiyueRuku, ShujuGuandaoRuku, ShujuJiaoyanRuku,
                             ShujuZhuangtaiRuku, ShujujiRuku, TezhengRuku)
from backend.services import shuju_fuwu

router = APIRouter(prefix='/shuju', tags=['数据集'])


@router.post('/jiaoyan')
def jiaoyan(shuru: ShujuJiaoyanRuku, yonghu: dict = Depends(dangqian_yonghu)):
    """预检数据集格式，不落库。"""
    return xiangying.chenggong(shuju_fuwu.jiaoyan(shuru))


@router.post('')
def dengji(shuru: ShujujiRuku, request: Request,
           yonghu: dict = Depends(dangqian_yonghu)):
    """登记数据集元数据。"""
    return xiangying.chenggong(shuju_fuwu.dengji(yonghu, shuru, kehu_ip(request)),
                               '数据集登记成功')


@router.get('')
def liechu(ye: int = Query(1, ge=1), meiye: int = Query(50, ge=1, le=100),
           yonghu: dict = Depends(dangqian_yonghu)):
    """按当前角色返回可见数据集。"""
    return xiangying.chenggong(shuju_fuwu.liechu(yonghu, ye, meiye))


@router.get('/moxing')
def moxing_liebiao():
    """可选模型清单，供任务创建页使用。"""
    return xiangying.chenggong(leixing_liebiao())


@router.post('/pipeline')
def guandao(shuru: ShujuGuandaoRuku, request: Request,
            yonghu: dict = Depends(dangqian_yonghu)):
    """对提供方本地文件执行清洗与质量检查。"""
    return xiangying.chenggong(
        shuju_fuwu.yunxing_guandao(yonghu, shuru, kehu_ip(request)),
        '数据管道执行完成')


@router.post('/features')
def tezheng(shuru: TezhengRuku, request: Request,
            yonghu: dict = Depends(dangqian_yonghu)):
    """对提供方本地文件做特征工程。"""
    return xiangying.chenggong(
        shuju_fuwu.yunxing_tezheng(yonghu, shuru, kehu_ip(request)),
        '特征工程完成')


@router.post('/qiyue')
def qiyue(shuru: QiyueRuku, request: Request,
          yonghu: dict = Depends(dangqian_yonghu)):
    """用数据契约校验本地文件。"""
    return xiangying.chenggong(
        shuju_fuwu.jiancha_qiyue(yonghu, shuru, kehu_ip(request)),
        '契约校验完成')


@router.get('/{shujuji_id}')
def qu(shujuji_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(shuju_fuwu.qu(yonghu, shujuji_id))


@router.patch('/{shujuji_id}/zhuangtai')
def gengxin_zhuangtai(shujuji_id: int, shuru: ShujuZhuangtaiRuku, request: Request,
                      yonghu: dict = Depends(dangqian_yonghu)):
    """停用或恢复数据集。"""
    jieguo = shuju_fuwu.gengxin_zhuangtai(
        yonghu, shujuji_id, shuru.zhuangtai, kehu_ip(request))
    return xiangying.chenggong(jieguo, '数据集状态已更新')

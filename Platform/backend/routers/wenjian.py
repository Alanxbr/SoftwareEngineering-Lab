"""数据集文件管理接口。"""

from fastapi import APIRouter, Depends, Query, Request

from backend import files, xiangying
from backend.deps import dangqian_yonghu, kehu_ip
from backend.schemas import WenjianRuku

router = APIRouter(prefix='/wenjian', tags=['数据文件'])


@router.post('')
def shangchuan(shuru: WenjianRuku, request: Request,
               yonghu: dict = Depends(dangqian_yonghu)):
    """上传 CSV/JSON 文件（base64），返回文件名与哈希。"""
    return xiangying.chenggong(
        files.shangchuan(yonghu, shuru, kehu_ip(request)), '上传成功')


@router.get('')
def liechu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(files.liechu(yonghu))


@router.delete('/{wenjian}')
def shanchu(wenjian: str, request: Request,
            yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        files.shanchu(yonghu, wenjian, kehu_ip(request)), '已删除')


@router.get('/{wenjian}/yulan')
def yulan(wenjian: str, hang: int = Query(10, ge=1, le=100),
          yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(files.yulan(yonghu, wenjian, hang))

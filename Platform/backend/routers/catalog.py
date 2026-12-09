"""数据目录、血缘、公告与用户偏好接口。"""

from fastapi import APIRouter, Depends

from backend import announcements, catalog, lineage, xiangying
from backend.deps import dangqian_yonghu
from backend.schemas import GonggaoRuku, PianhaoRuku

router = APIRouter(tags=['数据目录'])


# ---------------------------------------------------------------- 目录
@router.get('/catalog/zidian/{shujuji_id}')
def zidian(shujuji_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(catalog.zidian(yonghu, shujuji_id))


@router.get('/catalog/quanmu')
def quanmu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(catalog.quanmu(yonghu))


@router.get('/catalog/ziduan/{ming}')
def ziduan(ming: str, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(catalog.ziduan_shencha(yonghu, ming))


@router.get('/catalog/renwu')
def renwu_zhaiyao(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(catalog.renwu_zhaiyao())


# ---------------------------------------------------------------- 血缘
@router.get('/lineage/renwu/{renwu_id}')
def lineage_renwu(renwu_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(lineage.renwu_lineage(yonghu, renwu_id))


@router.get('/lineage/shuju/{shujuji_id}')
def lineage_shuju(shujuji_id: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(lineage.shuju_lineage(yonghu, shujuji_id))


@router.get('/lineage/quanju')
def lineage_quanju(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(lineage.quanju_lineage(yonghu))


# ---------------------------------------------------------------- 公告
@router.get('/gonggao')
def gonggao_liechu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(announcements.gonggao_liechu())


@router.get('/gonggao/dangqian')
def gonggao_dangqian(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(announcements.gonggao_dangqian())


@router.post('/gonggao')
def gonggao_chuangjian(shuru: GonggaoRuku,
                       yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        announcements.gonggao_chuangjian(
            yonghu, shuru.biaoti, shuru.neirong, shuru.qiyong), '公告已发布')


@router.patch('/gonggao/{gid}')
def gonggao_gengxin(gid: int, shuru: GonggaoRuku,
                    yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        announcements.gonggao_gengxin(
            yonghu, gid, shuru.biaoti, shuru.neirong, shuru.qiyong),
        '公告已更新')


@router.delete('/gonggao/{gid}')
def gonggao_shanchu(gid: int, yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        announcements.gonggao_shanchu(yonghu, gid), '公告已删除')


# ---------------------------------------------------------------- 偏好
@router.get('/pianhao')
def pianhao_liechu(yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(announcements.pianhao_liechu(yonghu))


@router.patch('/pianhao/{jian}')
def pianhao_gengxin(jian: str, shuru: PianhaoRuku,
                    yonghu: dict = Depends(dangqian_yonghu)):
    return xiangying.chenggong(
        announcements.pianhao_gengxin(yonghu, jian, shuru.zhi), '偏好已保存')

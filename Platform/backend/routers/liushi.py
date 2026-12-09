"""实时推送接口：训练进度 SSE。

EventSource 不能自定义请求头，因此 token 通过查询参数传递；
鉴权逻辑与普通接口一致，校验失败会在建立流之前返回 401/403。
"""

import asyncio
import json
import queue

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from backend import dao
from backend.db import YewuCuowu
from backend.deps import CUOWU_QUANXIAN, CUOWU_RENZHENG
from backend.realtime.shijian import zongxian
from backend.security import jiexi_token
from backend.services import xunlian_fuwu

router = APIRouter(tags=['实时推送'])


def _renzheng(token: str) -> dict:
    try:
        zaizhi = jiexi_token(token)
        yonghu_id = int(zaizhi.get('sub', 0))
    except Exception:
        raise YewuCuowu(CUOWU_RENZHENG, '登录凭证无效', 401)
    yonghu = dao.yonghu_an_id(yonghu_id)
    if not yonghu:
        raise YewuCuowu(CUOWU_RENZHENG, '用户不存在', 401)
    if yonghu['zhuangtai'] != 'zhengchang':
        raise YewuCuowu(CUOWU_QUANXIAN, '账号已被停用', 403)
    return yonghu


@router.get('/xunlian/{renwu_id}/liushi')
async def liushi(renwu_id: int, token: str = Query(..., min_length=8)):
    """订阅某个训练任务的进度事件；断线由浏览器自动重连。"""
    yonghu = _renzheng(token)
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)

    dingyue_id, duilie = zongxian.dingyue(renwu_id)

    async def shengcheng():
        # 先发送最近的事件，避免订阅瞬间错过轮次
        for xiaoxi in zongxian.lishi(renwu_id)[-20:]:
            yield f'data: {json.dumps(xiaoxi, ensure_ascii=False)}\n\n'
        xinshu = 0
        try:
            while True:
                try:
                    xiaoxi = duilie.get_nowait()
                    yield f'data: {json.dumps(xiaoxi, ensure_ascii=False)}\n\n'
                    xinshu = 0
                    continue
                except queue.Empty:
                    pass
                await asyncio.sleep(0.5)
                xinshu += 1
                if xinshu >= 30:
                    yield ': ping\n\n'
                    xinshu = 0
        finally:
            zongxian.quxiao(dingyue_id)

    return StreamingResponse(
        shengcheng(), media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache',
                 'X-Accel-Buffering': 'no',
                 'Connection': 'keep-alive'})

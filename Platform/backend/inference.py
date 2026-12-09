"""模型推理：加载已登记版本的参数，对单个样本做预测。"""

import numpy as np

from backend import dao
from backend.db import YewuCuowu
from backend.federated import xietiao
from backend.federated.moxing import MlpMoxing, SHURU_WEIDU
from backend.services import xunlian_fuwu


def yuce(yonghu: dict, shuru) -> dict:
    banben = dao.banben_an_id(shuru.banben_id)
    if not banben:
        raise YewuCuowu(4040, '模型版本不存在', 404)
    renwu = dao.renwu_an_id(banben['renwu_id'])
    if not renwu:
        raise YewuCuowu(4040, '版本关联的任务不存在', 404)
    xunlian_fuwu._kejian(yonghu, renwu)
    if len(shuru.tezheng) != SHURU_WEIDU:
        raise YewuCuowu(4005,
                        f'特征维度应为 {SHURU_WEIDU}，实际 {len(shuru.tezheng)}')
    canshu = xietiao.duqu_canshu(banben['canshu_wenjian'])
    if not canshu:
        raise YewuCuowu(4005, '版本参数文件不存在或已损坏')
    moxing = MlpMoxing()
    moxing.she_canshu(canshu)
    gailv = moxing.yuce(np.asarray([shuru.tezheng], dtype=float))[0]
    return {
        'banben_id': int(banben['id']),
        'mingcheng': banben['mingcheng'],
        'yangben': [float(x) for x in shuru.tezheng],
        'leibie': int(np.argmax(gailv)),
        'gailv': [round(float(x), 6) for x in gailv],
    }

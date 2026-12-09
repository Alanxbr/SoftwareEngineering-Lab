"""模型注册表：按类型名创建模型，协调器和接口层只依赖这里。"""

from backend.federated.moxing import MlpMoxing
from backend.ml.juece_shu import JueceShuMoxing
from backend.ml.juanji import JuanjiMoxing
from backend.ml.kuan_mlp import KuanMlpMoxing
from backend.ml.luoji_huigui import LuojiHuiguiMoxing

# 名称 → (类, 中文说明, 是否支持联邦聚合)
MOXING_ZHUCHE = {
    'mlp_8_16_2': (MlpMoxing, '两层 MLP（8-16-2）', True),
    'mlp_8_32_16_2': (KuanMlpMoxing, '三层 MLP（8-32-16-2）', True),
    'luoji_huigui': (LuojiHuiguiMoxing, '逻辑回归（线性基线）', True),
    'cnn_1d': (JuanjiMoxing, '一维卷积网络', True),
    'juece_shu': (JueceShuMoxing, 'CART 决策树（仅本地）', False),
}


def chuangjian(leixing: str, zhongzi: int = 42):
    """按名称创建模型；未知名称抛 ValueError。"""
    if leixing not in MOXING_ZHUCHE:
        raise ValueError(f'不支持的模型类型：{leixing}')
    lei, _, _ = MOXING_ZHUCHE[leixing]
    return lei(zhongzi=zhongzi)


def leixing_liebiao() -> list[dict]:
    """给前端和接口文档用的模型清单。"""
    return [
        {'zhi': ming, 'mingcheng': shuoming, 'ke_julei': ke}
        for ming, (_, shuoming, ke) in MOXING_ZHUCHE.items()
    ]


def ke_julei(leixing: str) -> bool:
    if leixing not in MOXING_ZHUCHE:
        raise ValueError(f'不支持的模型类型：{leixing}')
    return MOXING_ZHUCHE[leixing][2]

"""模型抽象基类：统一联邦训练所需的参数化接口。

协调器只依赖这里的接口，不关心具体是 MLP、逻辑回归还是卷积网络。
新增模型只需实现 weidu / qu_canshu / she_canshu / yuce / xunlian_yilun，
聚合、评估和隐私加噪的代码都不用改。
"""

import numpy as np


class MoxingJichu:
    """所有可联邦模型的最小接口。"""

    mingcheng = 'jichu'
    # 是否支持按参数加权聚合；树模型不支持，协调器会拒绝
    ke_julei = True

    @property
    def weidu(self) -> int:
        raise NotImplementedError

    def qu_canshu(self) -> np.ndarray:
        raise NotImplementedError

    def she_canshu(self, canshu) -> None:
        raise NotImplementedError

    def yuce(self, X) -> np.ndarray:
        """返回每个样本属于各类的概率，形状 (n, 类别数)。"""
        raise NotImplementedError

    def sunshi(self, X, y) -> float:
        """交叉熵损失。"""
        gailv = np.asarray(self.yuce(X), dtype=float)
        y = np.asarray(y, dtype=int)
        zhengque = gailv[np.arange(len(y)), y]
        return float(-np.mean(np.log(np.clip(zhengque, 1e-12, 1.0))))

    def zhunquelv(self, X, y) -> float:
        yuce = np.argmax(self.yuce(X), axis=1)
        return float(np.mean(yuce == np.asarray(y, dtype=int)))

    def xunlian_yilun(self, X, y, xuexilv: float, piliang: int,
                      suijishu: np.random.Generator) -> float:
        raise NotImplementedError

    def fu_zhi_canshu(self, lingyi: 'MoxingJichu') -> None:
        """把另一个同结构模型的参数复制过来，用于早停回滚。"""
        self.she_canshu(lingyi.qu_canshu())


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    jingyan = np.exp(z)
    return jingyan / jingyan.sum(axis=1, keepdims=True)

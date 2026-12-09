"""逻辑回归（softmax 线性分类器），作为最轻量的可联邦基线模型。"""

import numpy as np

from backend.ml.jichu import MoxingJichu, _softmax

SHURU_WEIDU = 8
SHUCHU_WEIDU = 2


class LuojiHuiguiMoxing(MoxingJichu):
    mingcheng = 'luoji_huigui'

    def __init__(self, zhongzi: int = 42, shuru_weidu: int = SHURU_WEIDU,
                 shuchu_weidu: int = SHUCHU_WEIDU):
        self.shuru_weidu = shuru_weidu
        self.shuchu_weidu = shuchu_weidu
        suijishu = np.random.default_rng(zhongzi)
        self.W = suijishu.normal(0.0, 0.01, (shuru_weidu, shuchu_weidu))
        self.b = np.zeros(shuchu_weidu)

    @property
    def weidu(self) -> int:
        return self.shuru_weidu * self.shuchu_weidu + self.shuchu_weidu

    def qu_canshu(self) -> np.ndarray:
        return np.concatenate([self.W.ravel(), self.b.ravel()])

    def she_canshu(self, canshu) -> None:
        xiangliang = np.asarray(canshu, dtype=float)
        if xiangliang.size != self.weidu:
            raise ValueError(f'参数维度应为 {self.weidu}，实际为 {xiangliang.size}')
        changdu = self.shuru_weidu * self.shuchu_weidu
        self.W = xiangliang[:changdu].reshape(self.shuru_weidu, self.shuchu_weidu)
        self.b = xiangliang[changdu:].copy()

    def yuce(self, X) -> np.ndarray:
        return _softmax(np.asarray(X, dtype=float) @ self.W + self.b)

    def xunlian_yilun(self, X, y, xuexilv: float, piliang: int,
                      suijishu: np.random.Generator) -> float:
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        suoyin = suijishu.permutation(len(X))
        zong = 0.0
        shu = 0
        for qi in range(0, len(X), piliang):
            xuan = suoyin[qi:qi + piliang]
            xb, yb = X[xuan], y[xuan]
            gailv = _softmax(xb @ self.W + self.b)
            zhengque = gailv[np.arange(len(yb)), yb]
            zong += float(-np.sum(np.log(np.clip(zhengque, 1e-12, 1.0))))
            shu += len(yb)
            d = gailv.copy()
            d[np.arange(len(yb)), yb] -= 1.0
            d /= len(yb)
            self.W -= xuexilv * (xb.T @ d)
            self.b -= xuexilv * d.sum(axis=0)
        return zong / max(1, shu)

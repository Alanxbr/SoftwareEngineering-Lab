"""两层隐藏层的 MLP（8-32-16-2），用于对比不同容量模型的效果。"""

import numpy as np

from backend.ml.jichu import MoxingJichu, _softmax


class KuanMlpMoxing(MoxingJichu):
    mingcheng = 'mlp_8_32_16_2'

    def __init__(self, zhongzi: int = 42, shuru_weidu: int = 8,
                 cang1: int = 32, cang2: int = 16, shuchu_weidu: int = 2):
        self.shuru_weidu = shuru_weidu
        self.cang1 = cang1
        self.cang2 = cang2
        self.shuchu_weidu = shuchu_weidu
        rng = np.random.default_rng(zhongzi)
        self.W1 = rng.normal(0.0, np.sqrt(2.0 / shuru_weidu), (shuru_weidu, cang1))
        self.b1 = np.zeros(cang1)
        self.W2 = rng.normal(0.0, np.sqrt(2.0 / cang1), (cang1, cang2))
        self.b2 = np.zeros(cang2)
        self.W3 = rng.normal(0.0, np.sqrt(2.0 / cang2), (cang2, shuchu_weidu))
        self.b3 = np.zeros(shuchu_weidu)

    @property
    def weidu(self) -> int:
        return (self.shuru_weidu * self.cang1 + self.cang1
                + self.cang1 * self.cang2 + self.cang2
                + self.cang2 * self.shuchu_weidu + self.shuchu_weidu)

    def qu_canshu(self) -> np.ndarray:
        return np.concatenate([
            self.W1.ravel(), self.b1, self.W2.ravel(), self.b2,
            self.W3.ravel(), self.b3,
        ])

    def she_canshu(self, canshu) -> None:
        v = np.asarray(canshu, dtype=float)
        if v.size != self.weidu:
            raise ValueError(f'参数维度应为 {self.weidu}，实际为 {v.size}')
        i = 0
        n = self.shuru_weidu * self.cang1
        self.W1 = v[i:i + n].reshape(self.shuru_weidu, self.cang1)
        i += n
        self.b1 = v[i:i + self.cang1].copy()
        i += self.cang1
        n = self.cang1 * self.cang2
        self.W2 = v[i:i + n].reshape(self.cang1, self.cang2)
        i += n
        self.b2 = v[i:i + self.cang2].copy()
        i += self.cang2
        n = self.cang2 * self.shuchu_weidu
        self.W3 = v[i:i + n].reshape(self.cang2, self.shuchu_weidu)
        i += n
        self.b3 = v[i:i + self.shuchu_weidu].copy()

    def _qianxiang(self, X):
        z1 = X @ self.W1 + self.b1
        a1 = np.maximum(z1, 0.0)
        z2 = a1 @ self.W2 + self.b2
        a2 = np.maximum(z2, 0.0)
        gailv = _softmax(a2 @ self.W3 + self.b3)
        return z1, a1, z2, a2, gailv

    def yuce(self, X) -> np.ndarray:
        return self._qianxiang(np.asarray(X, dtype=float))[4]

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
            z1, a1, z2, a2, gailv = self._qianxiang(xb)
            zhengque = gailv[np.arange(len(yb)), yb]
            zong += float(-np.sum(np.log(np.clip(zhengque, 1e-12, 1.0))))
            shu += len(yb)
            d3 = gailv.copy()
            d3[np.arange(len(yb)), yb] -= 1.0
            d3 /= len(yb)
            dW3 = a2.T @ d3
            db3 = d3.sum(axis=0)
            d2 = (d3 @ self.W3.T) * (z2 > 0)
            dW2 = a1.T @ d2
            db2 = d2.sum(axis=0)
            d1 = (d2 @ self.W2.T) * (z1 > 0)
            dW1 = xb.T @ d1
            db1 = d1.sum(axis=0)
            self.W1 -= xuexilv * dW1
            self.b1 -= xuexilv * db1
            self.W2 -= xuexilv * dW2
            self.b2 -= xuexilv * db2
            self.W3 -= xuexilv * dW3
            self.b3 -= xuexilv * db3
        return zong / max(1, shu)

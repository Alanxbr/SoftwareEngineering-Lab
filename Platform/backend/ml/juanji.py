"""一维卷积网络（8 → 卷积×2 → 池化 → 全连接 → 2），可联邦的参数化模型。

输入是 8 维特征向量，按长度 8 的一维序列处理。卷积核分别取 3 和 2，
用 im2col 实现前向与反向，便于在 NumPy 上做小批量 SGD。
"""

import numpy as np

from backend.ml.jichu import MoxingJichu, _softmax


def _im2col(x: np.ndarray, he: int) -> np.ndarray:
    """x: (n, c, L) → (n, c*he, L-he+1)。"""
    n, c, L = x.shape
    chu = L - he + 1
    jieguo = np.empty((n, c * he, chu))
    for i in range(chu):
        jieguo[:, :, i] = x[:, :, i:i + he].reshape(n, c * he)
    return jieguo


class JuanjiMoxing(MoxingJichu):
    mingcheng = 'cnn_1d'

    def __init__(self, zhongzi: int = 42, shuru_changdu: int = 8,
                 he1: int = 3, he2: int = 2, lv1: int = 2, lv2: int = 2,
                 shuchu_weidu: int = 2):
        self.L = shuru_changdu
        self.he1, self.he2 = he1, he2
        self.lv1, self.lv2 = lv1, lv2
        self.shuchu_weidu = shuchu_weidu
        rng = np.random.default_rng(zhongzi)
        self.K1 = rng.normal(0.0, np.sqrt(2.0 / (he1 * lv1)), (lv1, 1, he1))
        self.b1 = np.zeros(lv1)
        L1 = shuru_changdu - he1 + 1          # 6
        self.ping1 = 2
        L1p = L1 // self.ping1                 # 3
        self.K2 = rng.normal(0.0, np.sqrt(2.0 / (he2 * lv1 * lv2)),
                             (lv2, lv1, he2))
        self.b2 = np.zeros(lv2)
        L2 = L1p - he2 + 1                     # 2
        self.L2 = L2
        self.tezheng_shu = lv2 * L2            # 4
        self.Wf = rng.normal(0.0, np.sqrt(2.0 / self.tezheng_shu),
                             (self.tezheng_shu, shuchu_weidu))
        self.bf = np.zeros(shuchu_weidu)

    @property
    def weidu(self) -> int:
        return (self.K1.size + self.b1.size + self.K2.size + self.b2.size
                + self.Wf.size + self.bf.size)

    def qu_canshu(self) -> np.ndarray:
        return np.concatenate([
            self.K1.ravel(), self.b1, self.K2.ravel(), self.b2,
            self.Wf.ravel(), self.bf,
        ])

    def she_canshu(self, canshu) -> None:
        v = np.asarray(canshu, dtype=float)
        if v.size != self.weidu:
            raise ValueError(f'参数维度应为 {self.weidu}，实际为 {v.size}')
        i = 0
        n = self.K1.size
        self.K1 = v[i:i + n].reshape(self.K1.shape)
        i += n
        self.b1 = v[i:i + self.lv1].copy()
        i += self.lv1
        n = self.K2.size
        self.K2 = v[i:i + n].reshape(self.K2.shape)
        i += n
        self.b2 = v[i:i + self.lv2].copy()
        i += self.lv2
        n = self.Wf.size
        self.Wf = v[i:i + n].reshape(self.tezheng_shu, self.shuchu_weidu)
        i += n
        self.bf = v[i:i + self.shuchu_weidu].copy()

    def _qianxiang(self, X):
        n = X.shape[0]
        x = X.reshape(n, 1, self.L)
        # 第一层卷积
        col1 = _im2col(x, self.he1)                     # (n, he1, L1)
        z1 = np.einsum('ncl,oc->nol', col1, self.K1.reshape(self.lv1, self.he1))
        z1 = z1 + self.b1[None, :, None]
        a1 = np.maximum(z1, 0.0)                        # (n, lv1, L1)
        # 最大池化
        n1, c1, L1 = a1.shape
        p = self.ping1
        L1p = L1 // p
        a1r = a1[:, :, :L1p * p].reshape(n1, c1, L1p, p)
        ping_zhi = a1r.max(axis=3)
        ping_yinzi = (a1r == ping_zhi[:, :, :, None]).astype(float)
        # 第二层卷积
        col2 = _im2col(ping_zhi, self.he2)              # (n, lv1*he2, L2)
        z2 = np.einsum('ncl,oc->nol', col2,
                       self.K2.reshape(self.lv2, self.lv1 * self.he2))
        z2 = z2 + self.b2[None, :, None]
        a2 = np.maximum(z2, 0.0)                        # (n, lv2, L2)
        tezheng = a2.reshape(n, self.tezheng_shu)
        gailv = _softmax(tezheng @ self.Wf + self.bf)
        huancun = (x, col1, z1, a1, a1r, ping_zhi, ping_yinzi,
                   col2, z2, a2, tezheng)
        return gailv, huancun

    def yuce(self, X) -> np.ndarray:
        return self._qianxiang(np.asarray(X, dtype=float))[0]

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
            gailv, hc = self._qianxiang(xb)
            (x, col1, z1, a1, a1r, ping_zhi, ping_yinzi,
             col2, z2, a2, tezheng) = hc
            zhengque = gailv[np.arange(len(yb)), yb]
            zong += float(-np.sum(np.log(np.clip(zhengque, 1e-12, 1.0))))
            shu += len(yb)
            n = len(yb)
            dg = gailv.copy()
            dg[np.arange(n), yb] -= 1.0
            dg /= n
            # 全连接
            dWf = tezheng.T @ dg
            dbf = dg.sum(axis=0)
            dte = dg @ self.Wf.T
            da2 = dte.reshape(n, self.lv2, self.L2)
            dz2 = da2 * (z2 > 0)
            dK2 = np.einsum('ncl,nol->oc', col2, dz2)
            db2 = dz2.sum(axis=(0, 2))
            dcol2 = np.einsum('nol,oc->ncl', dz2,
                              self.K2.reshape(self.lv2, self.lv1 * self.he2))
            # 展开第二层卷积的输入梯度
            dping = np.zeros_like(ping_zhi)
            for i in range(self.L2):
                dping[:, :, i] += dcol2[:, :, i].reshape(
                    n, self.lv1, self.he2).sum(axis=2)
            # 池化反向：每个池化位置对应 ping1 个原始位置
            chi_len = a1.shape[2] // self.ping1
            dping4 = dping.reshape(n, self.lv1, chi_len, 1)
            da1 = np.zeros((n, self.lv1, a1.shape[2]))
            da1[:, :, :chi_len * self.ping1] = (
                dping4 * ping_yinzi).reshape(n, self.lv1, chi_len * self.ping1)
            dz1 = da1 * (z1 > 0)
            dK1 = np.einsum('ncl,nol->oc', col1, dz1)
            db1 = dz1.sum(axis=(0, 2))
            self.K1 -= xuexilv * dK1.reshape(self.K1.shape)
            self.b1 -= xuexilv * db1
            self.K2 -= xuexilv * dK2.reshape(self.K2.shape)
            self.b2 -= xuexilv * db2
            self.Wf -= xuexilv * dWf
            self.bf -= xuexilv * dbf
        return zong / max(1, shu)

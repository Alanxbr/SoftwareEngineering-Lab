"""CART 决策树（二分类），用于本地建模与模型对比。

树模型的结构不能像权重那样做加权平均，因此标记 ke_julei=False；
协调器遇到不支持的模型会直接拒绝，而不是悄悄产生错误结果。
"""

import numpy as np

from backend.ml.jichu import MoxingJichu


class _Jiedian:
    __slots__ = ('tezheng', 'yuzhi', 'zuo', 'you', 'gailv')

    def __init__(self):
        self.tezheng = -1
        self.yuzhi = 0.0
        self.zuo = None
        self.you = None
        self.gailv = 0.0


class JueceShuMoxing(MoxingJichu):
    mingcheng = 'juece_shu'
    ke_julei = False

    def __init__(self, zhongzi: int = 42, zuida_shendu: int = 6,
                 zuixiao_yangben: int = 8, tezheng_shu: int = 8):
        self.zhongzi = zhongzi
        self.zuida_shendu = zuida_shendu
        self.zuixiao_yangben = zuixiao_yangben
        self.shuru_weidu = tezheng_shu
        self.gen = _Jiedian()

    @property
    def weidu(self) -> int:
        return 0

    def qu_canshu(self):
        raise ValueError('决策树不支持参数聚合，请使用参数化模型')

    def she_canshu(self, canshu) -> None:
        raise ValueError('决策树不支持参数聚合，请使用参数化模型')

    def _jini(self, y: np.ndarray) -> float:
        if len(y) == 0:
            return 0.0
        p = float(np.mean(y))
        return 2.0 * p * (1.0 - p)

    def _zui_jia_qiefen(self, X: np.ndarray, y: np.ndarray):
        """在候选分位点上找基尼不纯度最小的切分。"""
        zuijia = None
        zuijia_jini = self._jini(y)
        for tezheng in range(X.shape[1]):
            zhi = X[:, tezheng]
            if np.all(zhi == zhi[0]):
                continue
            yuzhi_list = np.unique(np.quantile(zhi, np.linspace(0.1, 0.9, 9)))
            for yuzhi in yuzhi_list:
                zuo = zhi <= yuzhi
                if zuo.sum() == 0 or (~zuo).sum() == 0:
                    continue
                jini = (zuo.sum() * self._jini(y[zuo])
                        + (~zuo).sum() * self._jini(y[~zuo])) / len(y)
                if jini < zuijia_jini - 1e-12:
                    zuijia_jini = jini
                    zuijia = (tezheng, float(yuzhi), zuo)
        return zuijia

    def _goujian(self, X, y, shendu: int) -> _Jiedian:
        jiedian = _Jiedian()
        jiedian.gailv = float(np.mean(y)) if len(y) else 0.0
        if (shendu >= self.zuida_shendu or len(y) < self.zuixiao_yangben
                or jiedian.gailv in (0.0, 1.0)):
            return jiedian
        qiefen = self._zui_jia_qiefen(X, y)
        if qiefen is None:
            return jiedian
        tezheng, yuzhi, zuo = qiefen
        jiedian.tezheng = tezheng
        jiedian.yuzhi = yuzhi
        jiedian.zuo = self._goujian(X[zuo], y[zuo], shendu + 1)
        jiedian.you = self._goujian(X[~zuo], y[~zuo], shendu + 1)
        return jiedian

    def xunlian(self, X, y) -> None:
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        self.gen = self._goujian(X, y, 0)

    def xunlian_yilun(self, X, y, xuexilv: float, piliang: int,
                      suijishu: np.random.Generator) -> float:
        # 树不是迭代模型，一轮即完成构建
        self.xunlian(X, y)
        return self.sunshi(X, y)

    def _yuce_yi(self, x: np.ndarray, jiedian: _Jiedian) -> float:
        if jiedian.tezheng < 0:
            return jiedian.gailv
        if x[jiedian.tezheng] <= jiedian.yuzhi:
            return self._yuce_yi(x, jiedian.zuo)
        return self._yuce_yi(x, jiedian.you)

    def yuce(self, X) -> np.ndarray:
        X = np.asarray(X, dtype=float)
        gailv1 = np.array([self._yuce_yi(x, self.gen) for x in X])
        return np.column_stack([1.0 - gailv1, gailv1])

    def shendu(self) -> int:
        def _shen(j, d):
            if j.tezheng < 0:
                return d
            return max(_shen(j.zuo, d + 1), _shen(j.you, d + 1))
        return _shen(self.gen, 0)

    def jiedian_shu(self) -> int:
        def _shu(j):
            if j.tezheng < 0:
                return 1
            return 1 + _shu(j.zuo) + _shu(j.you)
        return _shu(self.gen)

"""多模型支持：接口一致性、注册表、评估指标与超参数工具。"""

import unittest

import numpy as np

from backend.federated import shuju
from backend.ml import (JueceShuMoxing, JuanjiMoxing, KuanMlpMoxing,
                        LuojiHuiguiMoxing, MoxingJichu, chuangjian, ke_julei,
                        leixing_liebiao, fenlei_baogao)
from backend.ml.chaocan import (k_zhe_qiefen, k_zhe_yunlian, wangge_sousuo,
                                xunlian_zaoting)
from backend.ml.pinggu import (f1_zhi, hunxiao_juzhen, jingque_lv, roc_auc,
                               zhaohui_lv)


def _shuju(n=200, zhongzi=7):
    return shuju.shengcheng(n, zhongzi)


class MoxingJiekouTest(unittest.TestCase):
    """所有参数化模型都必须满足同一组接口约定。"""

    def _moxing_list(self):
        return [LuojiHuiguiMoxing(zhongzi=1), KuanMlpMoxing(zhongzi=1),
                JuanjiMoxing(zhongzi=1)]

    def test_canshu_wangfan(self):
        for moxing in self._moxing_list():
            canshu = moxing.qu_canshu()
            self.assertEqual(len(canshu), moxing.weidu)
            moxing.she_canshu(canshu * 0.5)
            np.testing.assert_allclose(moxing.qu_canshu(), canshu * 0.5)

    def test_weidu_cuowu_pao_cuowu(self):
        for moxing in self._moxing_list():
            with self.assertRaises(ValueError):
                moxing.she_canshu([0.0] * (moxing.weidu + 1))

    def test_yuce_gailv_hewei_yi(self):
        X, _ = _shuju(32)
        for moxing in self._moxing_list():
            gailv = moxing.yuce(X)
            self.assertEqual(gailv.shape, (32, 2))
            np.testing.assert_allclose(gailv.sum(axis=1), np.ones(32), atol=1e-9)

    def test_xunlian_jiejiang_sunshi(self):
        X, y = _shuju(256)
        Xxun, yxun, Xce, yce = shuju.chafen(X, y)
        for moxing in self._moxing_list():
            qian = moxing.sunshi(Xce, yce)
            rng = np.random.default_rng(3)
            for _ in range(8):
                moxing.xunlian_yilun(Xxun, yxun, 0.03, 16, rng)
            hou = moxing.sunshi(Xce, yce)
            self.assertLess(hou, qian, type(moxing).__name__)

    def test_jichu_sunshi_zhunquelv(self):
        X, y = _shuju(64)
        jichu = MoxingJichu()
        with self.assertRaises(NotImplementedError):
            jichu.yuce(X)
        with self.assertRaises(NotImplementedError):
            jichu.qu_canshu()
        with self.assertRaises(NotImplementedError):
            jichu.she_canshu([0.0])
        with self.assertRaises(NotImplementedError):
            jichu.xunlian_yilun(X, y, 0.1, 16, np.random.default_rng(0))


class JueceShuTest(unittest.TestCase):
    def test_xunlian_hou_zhunquelv_jiao_gao(self):
        X, y = _shuju(300, 11)
        shu = JueceShuMoxing(zhongzi=1, zuida_shendu=5)
        shu.xunlian(X, y)
        self.assertGreater(shu.zhunquelv(X, y), 0.7)
        self.assertGreater(shu.jiedian_shu(), 1)
        self.assertGreaterEqual(shu.shendu(), 1)

    def test_bu_zhichi_julei(self):
        shu = JueceShuMoxing()
        with self.assertRaises(ValueError):
            shu.qu_canshu()
        with self.assertRaises(ValueError):
            shu.she_canshu([0.0])

    def test_yuce_gailv_hewei_yi(self):
        X, y = _shuju(50)
        shu = JueceShuMoxing()
        shu.xunlian(X, y)
        gailv = shu.yuce(X)
        np.testing.assert_allclose(gailv.sum(axis=1), np.ones(50), atol=1e-9)


class ZhuceTest(unittest.TestCase):
    def test_jiansuo_yu_chuangjian(self):
        moxing = chuangjian('luoji_huigui', zhongzi=2)
        self.assertIsInstance(moxing, LuojiHuiguiMoxing)
        self.assertTrue(ke_julei('mlp_8_16_2'))
        self.assertFalse(ke_julei('juece_shu'))
        with self.assertRaises(ValueError):
            chuangjian('bucunzai')
        with self.assertRaises(ValueError):
            ke_julei('bucunzai')

    def test_leixing_liebiao(self):
        liebiao = leixing_liebiao()
        zhi = {x['zhi'] for x in liebiao}
        self.assertIn('mlp_8_16_2', zhi)
        self.assertIn('cnn_1d', zhi)
        self.assertTrue(all('mingcheng' in x for x in liebiao))


class PingguTest(unittest.TestCase):
    def test_hunxiao_juzhen(self):
        m = hunxiao_juzhen([0, 1, 1, 0], [0, 1, 0, 0])
        self.assertEqual(m, [[2, 0], [1, 1]])

    def test_jingque_zhaohui_f1(self):
        y = [0, 1, 1, 0]
        p = [0, 1, 0, 0]
        self.assertAlmostEqual(jingque_lv(y, p), 1.0)
        self.assertAlmostEqual(zhaohui_lv(y, p), 0.5)
        self.assertAlmostEqual(f1_zhi(y, p), 2 / 3, places=6)
        self.assertEqual(jingque_lv([0, 0], [0, 0]), 0.0)
        self.assertEqual(zhaohui_lv([0, 0], [0, 0]), 0.0)
        self.assertEqual(f1_zhi([0, 0], [0, 0]), 0.0)

    def test_auc_wanzheng_yu_suiji(self):
        self.assertAlmostEqual(roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]), 1.0)
        self.assertAlmostEqual(roc_auc([0, 0, 1, 1], [0.9, 0.8, 0.2, 0.1]), 0.0)
        self.assertAlmostEqual(roc_auc([0, 1], [0.5, 0.5]), 0.5)

    def test_auc_binglie_yu_tonglei(self):
        self.assertAlmostEqual(roc_auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]), 0.75)
        self.assertEqual(roc_auc([0, 0], [0.1, 0.2]), 0.0)
        self.assertEqual(roc_auc([1, 1], [0.1, 0.2]), 0.0)

    def test_fenlei_baogao(self):
        y = [0, 1, 1, 0]
        p = [0, 1, 0, 0]
        baogao = fenlei_baogao(y, p, [0.2, 0.9, 0.4, 0.1])
        self.assertEqual(baogao['yangben_shu'], 4)
        self.assertIn('auc', baogao)
        self.assertIn('hunxiao_juzhen', baogao)


class ChaocanTest(unittest.TestCase):
    def test_k_zhe_qiefen(self):
        zhe = k_zhe_qiefen(20, 4, zhongzi=1)
        self.assertEqual(len(zhe), 4)
        quan = np.concatenate([yan for _, yan in zhe])
        self.assertEqual(len(np.unique(quan)), 20)
        for xun, yan in zhe:
            self.assertEqual(len(xun) + len(yan), 20)
        with self.assertRaises(ValueError):
            k_zhe_qiefen(5, 1)

    def test_k_zhe_yunlian(self):
        X, y = _shuju(120)
        jieguo = k_zhe_yunlian(lambda: LuojiHuiguiMoxing(zhongzi=1),
                               X, y, k=3, lunshu=5)
        self.assertEqual(len(jieguo['zhe']), 3)
        self.assertGreaterEqual(jieguo['pingjun'], 0.0)

    def test_wangge_sousuo(self):
        X, y = _shuju(100)
        jieguo = wangge_sousuo(
            lambda shuru_weidu=8, shuchu_weidu=2: LuojiHuiguiMoxing(
                zhongzi=1, shuru_weidu=shuru_weidu, shuchu_weidu=shuchu_weidu),
            {'shuru_weidu': [8]}, X, y, k=2, lunshu=3)
        self.assertEqual(jieguo['zuiyou']['canshu']['shuru_weidu'], 8)
        self.assertEqual(len(jieguo['jilu']), 1)

    def test_xunlian_zaoting(self):
        X, y = _shuju(160)
        Xxun, yxun, Xyan, yyan = shuju.chafen(X, y)
        moxing = LuojiHuiguiMoxing(zhongzi=1)
        jieguo = xunlian_zaoting(moxing, Xxun, yxun, Xyan, yyan,
                                 xuexilv=0.03, zuida_lun=20, naili=3)
        self.assertGreaterEqual(jieguo['zuiyou_lun'], 1)
        self.assertEqual(len(jieguo['lishi']),
                         jieguo['lishi'][-1]['lun'])


class PingguDaShuJuTest(unittest.TestCase):
    def test_auc_da_guimo_zou_paixu_fenzhi(self):
        rng = np.random.default_rng(0)
        y = np.r_[np.ones(2100, dtype=int), np.zeros(2100, dtype=int)]
        p = np.r_[rng.normal(1.0, 0.5, 2100), rng.normal(0.0, 0.5, 2100)]
        auc = roc_auc(y, p)
        self.assertGreater(auc, 0.8)
        self.assertLessEqual(auc, 1.0)


class JueceShuChunYeTest(unittest.TestCase):
    def test_chun_ye_jiedian(self):
        X = np.array([[1.0], [2.0], [3.0]])
        y = np.array([0, 0, 0])
        shu = JueceShuMoxing(zhongzi=1)
        shu.xunlian(X, y)
        self.assertEqual(shu.jiedian_shu(), 1)
        self.assertEqual(shu.shendu(), 0)
        self.assertEqual(shu.yuce(X)[:, 1].tolist(), [0.0, 0.0, 0.0])

    def test_suida_zui_xiao_yangben(self):
        X = np.array([[1.0], [2.0]])
        y = np.array([0, 1])
        shu = JueceShuMoxing(zhongzi=1, zuixiao_yangben=10)
        shu.xunlian(X, y)
        self.assertEqual(shu.jiedian_shu(), 1)

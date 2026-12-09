"""数据管道：读取、清洗、标准化、脱敏与质量报告。"""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from backend.pipeline import (MinMaxBiaozhunhua, ShujuGeshiCuowu,
                              ZScoreBiaozhunhua, chuli_wenjian, chuli_yichang,
                              du_csv, du_json, du_wenjian, fanhua_nianling,
                              fanhua_shuzhi, jiancha_yichang, k_anonymity,
                              pingfen, quchong, tianchong_queshi, tuomin_lie,
                              yanma, yanzheng_hash, yunxing_liucheng,
                              zhiliang_baogao)


def _csv(neirong, houzhui='.csv'):
    f = tempfile.NamedTemporaryFile('w', suffix=houzhui, delete=False,
                                    encoding='utf-8', newline='')
    f.write(neirong)
    f.close()
    return Path(f.name)


def _json(neirong):
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False,
                                    encoding='utf-8')
    json.dump(neirong, f, ensure_ascii=False)
    f.close()
    return Path(f.name)


class DuquTest(unittest.TestCase):
    def test_csv_you_biaotou_moren_zui_hou_yi_lie(self):
        p = _csv('a,b,label\n1,2,0\n3,4,1\n')
        try:
            X, y, ziduan, hang = du_csv(p)
        finally:
            p.unlink()
        self.assertEqual(ziduan, ['a', 'b'])
        self.assertEqual(X.shape, (2, 2))
        self.assertEqual(y.tolist(), [0, 1])
        self.assertEqual(len(hang), 2)

    def test_csv_zhi_ding_biaoqian_lie(self):
        p = _csv('label,x\n1,5\n0,6\n')
        try:
            X, y, ziduan, _ = du_csv(p, biaoqian_lie='label')
        finally:
            p.unlink()
        self.assertEqual(ziduan, ['x'])
        self.assertEqual(y.tolist(), [1, 0])
        self.assertEqual(X[:, 0].tolist(), [5.0, 6.0])

    def test_csv_wu_biaotou_yu_huai_hang(self):
        p = _csv('1,2,0\n3,4,1\nbad,row,1\n5,6,0\n')
        try:
            X, y, ziduan, _ = du_csv(p, you_biaotou=False)
        finally:
            p.unlink()
        self.assertEqual(X.shape, (3, 2))
        self.assertEqual(ziduan, ['f0', 'f1'])

    def test_csv_yichang_qingkuang(self):
        with self.assertRaises(FileNotFoundError):
            du_csv('D:/no/such.csv')
        p = _csv('')
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_csv(p)
        finally:
            p.unlink()
        p = _csv('a,b\n')
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_csv(p)
        finally:
            p.unlink()
        p = _csv('a,b,label\nx,y,0\n')
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_csv(p)
        finally:
            p.unlink()

    def test_csv_biaoqian_lie_bucunzai(self):
        p = _csv('a,b,label\n1,2,0\n')
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_csv(p, biaoqian_lie='nope')
        finally:
            p.unlink()

    def test_json_jilu_shuzu(self):
        p = _json([{'a': 1, 'b': 2, 'label': 0},
                   {'a': 3, 'b': 4, 'label': 1}])
        try:
            X, y, ziduan, hang = du_json(p)
        finally:
            p.unlink()
        self.assertEqual(ziduan, ['a', 'b'])
        self.assertEqual(X.shape, (2, 2))
        self.assertEqual(y.tolist(), [0, 1])

    def test_json_ziduan_shuju_jiegou(self):
        p = _json({'ziduan': ['x', 'label'], 'shuju': [
            {'x': 1, 'label': 1}, {'x': 2, 'label': 0}]})
        try:
            X, y, _, _ = du_json(p)
        finally:
            p.unlink()
        self.assertEqual(X[:, 0].tolist(), [1.0, 2.0])

    def test_json_huai_jilu_tiaoguo_yu_geshi_cuowu(self):
        p = _json([{'a': 1, 'label': 0}, {'a': 'x', 'label': 1}])
        try:
            X, _, _, _ = du_json(p)
        finally:
            p.unlink()
        self.assertEqual(len(X), 1)
        p = _json({'no': 'records'})
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_json(p)
        finally:
            p.unlink()

    def test_du_wenjian_ge_geshi(self):
        p = _csv('a,label\n1,0\n')
        try:
            X, y, ziduan, _ = du_wenjian(p, 'csv')
            self.assertEqual(len(X), 1)
        finally:
            p.unlink()
        with self.assertRaises(ValueError):
            du_wenjian('x.parquet', 'parquet')


class QingxiTest(unittest.TestCase):
    def test_tianchong_sizhong_fangshi(self):
        X = np.array([[1.0, np.nan], [3.0, 4.0], [np.nan, 6.0]])
        junzhi, _ = tianchong_queshi(X, 'junzhi')
        self.assertFalse(np.isnan(junzhi).any())
        self.assertAlmostEqual(junzhi[2, 0], 2.0)
        zhongwei, _ = tianchong_queshi(X, 'zhongweishu')
        self.assertAlmostEqual(zhongwei[2, 0], 2.0)
        zhongshu, _ = tianchong_queshi(X, 'zhongshu')
        self.assertFalse(np.isnan(zhongshu).any())
        chang, _ = tianchong_queshi(X, 'changliang', changliang=-1.0)
        self.assertEqual(chang[0, 1], -1.0)

    def test_tianchong_quan_kong_lie(self):
        X = np.array([[np.nan], [np.nan]])
        jieguo, tian = tianchong_queshi(X, 'junzhi')
        self.assertEqual(tian[0], 0.0)
        self.assertEqual(jieguo.tolist(), [[0.0], [0.0]])

    def test_tianchong_weizhi_fangshi(self):
        with self.assertRaises(ValueError):
            tianchong_queshi(np.array([[1.0]]), 'buhefa')

    def test_yichang_jiancha_iqr_yu_3sigma(self):
        X = np.array([[0.0], [1.0], [2.0], [100.0]])
        iqr = jiancha_yichang(X, 'iqr')
        self.assertEqual(iqr[0]['shu'], 1)
        sigma = jiancha_yichang(X, '3sigma')
        self.assertIn('yuzhi', sigma[0])
        with self.assertRaises(ValueError):
            jiancha_yichang(X, 'buhefa')

    def test_yichang_chuli_jieduan_yu_shanchu(self):
        X = np.array([[0.0], [1.0], [2.0], [100.0]])
        jie = chuli_yichang(X, 'iqr', 'jieduan')
        self.assertLess(jie.max(), 100.0)
        shan = chuli_yichang(X, 'iqr', 'shanchu')
        self.assertEqual(len(shan), 3)
        with self.assertRaises(ValueError):
            chuli_yichang(X, 'iqr', 'buhefa')

    def test_quchong(self):
        X = np.array([[1.0, 2.0], [1.0, 2.0], [3.0, 4.0]])
        y = np.array([0, 1, 1])
        X2, y2 = quchong(X, y)
        self.assertEqual(len(X2), 2)
        self.assertEqual(y2.tolist(), [0, 1])


class BiaozhunhuaTest(unittest.TestCase):
    def test_zscore(self):
        X = np.array([[1.0, 10.0], [3.0, 20.0]])
        b = ZScoreBiaozhunhua().fit(X)
        Z = b.transform(X)
        np.testing.assert_allclose(Z.mean(axis=0), [0.0, 0.0], atol=1e-9)
        self.assertAlmostEqual(float(Z[1, 0]), 1.0)

    def test_minmax(self):
        X = np.array([[1.0], [3.0], [5.0]])
        Z = MinMaxBiaozhunhua().fit_transform(X)
        self.assertAlmostEqual(float(Z[0, 0]), 0.0)
        self.assertAlmostEqual(float(Z[2, 0]), 1.0)

    def test_fit_transform_bu_shuliuxie(self):
        Xxun = np.array([[1.0], [3.0]])
        Xce = np.array([[2.0]])
        b = ZScoreBiaozhunhua().fit(Xxun)
        Zce = b.transform(Xce)
        self.assertAlmostEqual(float(Zce[0, 0]), 0.0)

    def test_baocun_zairu(self):
        X = np.array([[1.0, 2.0], [3.0, 4.0]])
        b = MinMaxBiaozhunhua().fit(X)
        xiang = b.baocun()
        b2 = MinMaxBiaozhunhua.zairu(xiang)
        np.testing.assert_allclose(b.transform(X), b2.transform(X))
        with self.assertRaises(ValueError):
            MinMaxBiaozhunhua.zairu({'fangfa': 'buhefa', 'canshu': {}})


class TuominTest(unittest.TestCase):
    def test_yanma(self):
        self.assertEqual(yanma('13812345678', 3, 4), '138****5678')
        self.assertEqual(yanma('123', 3, 4), '***')

    def test_hash_wending_qie_jia_yan(self):
        a = yanzheng_hash('13812345678', 'yan1')
        b = yanzheng_hash('13812345678', 'yan1')
        c = yanzheng_hash('13812345678', 'yan2')
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(len(a), 64)

    def test_fanhua_shuzhi(self):
        self.assertEqual(fanhua_shuzhi(35, 0, 100, 10), '[30,40)')
        self.assertEqual(fanhua_shuzhi(-5, 0, 100, 10), '(-inf,0)')
        self.assertEqual(fanhua_shuzhi(105, 0, 100, 10), '[100,+inf)')
        self.assertEqual(fanhua_shuzhi(5, 0, 0, 10), '[0,0]')
        with self.assertRaises(ValueError):
            fanhua_shuzhi(1, 0, 10, 0)

    def test_fanhua_nianling(self):
        self.assertEqual(fanhua_nianling(15), '<18')
        self.assertEqual(fanhua_nianling(25), '20-29')
        self.assertEqual(fanhua_nianling(65), '60+')

    def test_k_anonymity(self):
        jilu = [{'age': '20-29', 'city': 'A'}, {'age': '20-29', 'city': 'A'},
                {'age': '30-39', 'city': 'B'}]
        jieguo = k_anonymity(jilu, ['age', 'city'], k=2)
        self.assertFalse(jieguo['manzu'])
        self.assertEqual(jieguo['zui_xiao_zu'], 1)
        manzu = k_anonymity(jilu[:2], ['age', 'city'], k=2)
        self.assertTrue(manzu['manzu'])
        with self.assertRaises(ValueError):
            k_anonymity(jilu, [], 2)
        with self.assertRaises(ValueError):
            k_anonymity(jilu, ['age'], 1)

    def test_tuomin_lie_piliang(self):
        jilu = [{'phone': '13812345678', 'age': 25}]
        yanma_jieguo = tuomin_lie(jilu, 'phone', 'yanma')
        self.assertEqual(yanma_jieguo[0]['phone'], '138****5678')
        hash_jieguo = tuomin_lie(jilu, 'phone', 'hash')
        self.assertEqual(len(hash_jieguo[0]['phone']), 64)
        nianling = tuomin_lie(jilu, 'age', 'nianling')
        self.assertEqual(nianling[0]['age'], '20-29')
        fanhua = tuomin_lie(jilu, 'age', 'fanhua',
                            {'zuixiao': 0, 'zuida': 100, 'bin_shu': 10})
        self.assertEqual(fanhua[0]['age'], '[20,30)')
        with self.assertRaises(ValueError):
            tuomin_lie(jilu, 'age', 'buhefa')
        self.assertNotIn('phone', tuomin_lie([{'x': 1}], 'phone', 'yanma')[0])


class ZhiliangTest(unittest.TestCase):
    def test_baogao_ziduan(self):
        X = np.array([[1.0, np.nan], [2.0, 2.0], [2.0, 2.0]])
        y = np.array([0, 1, 0])
        b = zhiliang_baogao(X, y, ['a', 'b'])
        self.assertEqual(b['yangben_shu'], 3)
        self.assertEqual(b['queshi_zong'], 1)
        self.assertGreater(b['chongfu_lv'], 0.0)
        self.assertEqual(b['biaoqian']['1'], 1)
        self.assertEqual(len(b['ziduan']), 2)

    def test_baogao_wu_biaoqian(self):
        b = zhiliang_baogao(np.array([[1.0], [2.0]]))
        self.assertNotIn('biaoqian', b)

    def test_pingfen_dengji(self):
        hao = pingfen({'queshi_lv': 0.0, 'chongfu_lv': 0.0,
                       'yichang_shu': 0, 'yangben_shu': 100})
        self.assertGreaterEqual(hao['fenshu'], 90)
        self.assertEqual(hao['dengji'], 'you')
        cha = pingfen({'queshi_lv': 0.9, 'chongfu_lv': 0.9,
                       'yichang_shu': 100, 'yangben_shu': 100})
        self.assertEqual(cha['dengji'], 'cha')


class LiuchengTest(unittest.TestCase):
    def test_wanzheng_liucheng(self):
        X = np.array([[1.0, np.nan], [3.0, 4.0], [5.0, 6.0], [100.0, 8.0]])
        y = np.array([0, 1, 0, 1])
        jieguo = yunxing_liucheng(X, y, ['a', 'b'], {
            'tianchong': 'junzhi', 'yichang': 'iqr',
            'yichang_celve': 'jieduan', 'quchong': True,
            'biaozhunhua': 'zscore'})
        self.assertFalse(np.isnan(jieguo['X']).any())
        self.assertIn('zhiliang', jieguo)
        self.assertIn('pingfen', jieguo)
        self.assertIsNotNone(jieguo['biaozhunhua'])
        self.assertTrue(any(x['buzhou'] == 'biaozhunhua'
                            for x in jieguo['buzhou']))

    def test_shanchu_yichang_hang_biaoqian_buduiqi(self):
        X = np.array([[0.0], [1.0], [2.0], [100.0]])
        y = np.array([0, 1, 0, 1])
        with self.assertRaises(ValueError):
            yunxing_liucheng(X, y, ['a'], {
                'yichang': 'iqr', 'yichang_celve': 'shanchu'})

    def test_buzhou_ke_guanbi(self):
        X = np.array([[1.0], [2.0]])
        y = np.array([0, 1])
        jieguo = yunxing_liucheng(X, y, ['a'], {
            'tianchong': 'none', 'yichang': 'none', 'biaozhunhua': 'none'})
        self.assertEqual(jieguo['buzhou'], [])
        self.assertIsNone(jieguo['biaozhunhua'])

    def test_chuli_wenjian(self):
        p = _csv('a,b,label\n1,2,0\n3,4,1\n5,6,0\n')
        try:
            jieguo = chuli_wenjian(p, 'csv', peizhi={'biaozhunhua': 'minmax'})
        finally:
            p.unlink()
        self.assertEqual(jieguo['X'].shape, (3, 2))
        self.assertEqual(jieguo['hang_shu'], 3)
        self.assertEqual(jieguo['yuan_gaoshi'], '.csv')


class DuquBianjieTest(unittest.TestCase):
    def test_json_dingceng_leixing_cuowu(self):
        p = _json('string')
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_json(p)
        finally:
            p.unlink()

    def test_json_kong_jilu(self):
        p = _json([])
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_json(p)
        finally:
            p.unlink()

    def test_json_que_biaoqian_lie(self):
        p = _json([{'a': 1}])
        try:
            with self.assertRaises(ShujuGeshiCuowu):
                du_json(p, biaoqian_lie='label')
        finally:
            p.unlink()


class QingxiBianjieTest(unittest.TestCase):
    def test_quan_nan_lie_yichang(self):
        X = np.array([[np.nan], [np.nan]])
        jieguo = jiancha_yichang(X, 'iqr')
        self.assertEqual(jieguo[0]['shu'], 0)
        self.assertIsNone(jieguo[0]['yuzhi'])

    def test_jieduan_quan_nan_lie(self):
        X = np.array([[np.nan], [1.0]])
        jie = chuli_yichang(X, 'iqr', 'jieduan')
        self.assertEqual(len(jie), 2)

    def test_zhongshu_chongfu_qu(self):
        X = np.array([[1.0], [1.0], [np.nan]])
        jieguo, tian = tianchong_queshi(X, 'zhongshu')
        self.assertEqual(tian[0], 1.0)


class ZhiliangBianjieTest(unittest.TestCase):
    def test_kong_shuju(self):
        b = zhiliang_baogao(np.zeros((0, 2)), np.zeros(0, dtype=int))
        self.assertEqual(b['yangben_shu'], 0)
        self.assertEqual(b['chongfu_lv'], 0.0)
        self.assertEqual(b['biaoqian']['zheng_bili'], 0.0)

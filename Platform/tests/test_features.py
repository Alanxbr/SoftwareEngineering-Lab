"""特征工程与数据契约：变换、选择、契约校验与接口。"""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from fastapi.testclient import TestClient

from main import app
from backend.features import (du_re, duo_xiangshi, duishu, fanxiang,
                              fangcha_xuanze, jiancha_qiyue, qiyue_moban,
                              xiangguan_xuanze, yunxing_tezheng)

_kehu = None
_LINGPAI = {}


def setUpModule():
    global _kehu
    _kehu = TestClient(app)
    _kehu.__enter__()
    for ming, mima in (('tigong1', '123456'), ('shiyong1', '123456')):
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': mima}).json()
        _LINGPAI[ming] = bao['data']['token']


def tearDownModule():
    _kehu.__exit__(None, None, None)


def _tou(ming):
    return {'Authorization': 'Bearer ' + _LINGPAI[ming]}


def _csv(neirong):
    f = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False,
                                    encoding='utf-8', newline='')
    f.write(neirong)
    f.close()
    return Path(f.name)


class BianhuanTest(unittest.TestCase):
    def test_duo_xiangshi(self):
        X = np.array([[1.0, 2.0], [3.0, 4.0]])
        Xin, ming = duo_xiangshi(X, ['a', 'b'])
        self.assertEqual(Xin.shape, (2, 5))
        self.assertEqual(ming, ['a', 'b', 'a^2', 'b^2', 'a*b'])
        self.assertEqual(Xin[0].tolist(), [1, 2, 1, 4, 2])

    def test_duo_xiangshi_wu_jiaocha(self):
        X = np.array([[1.0, 2.0]])
        Xin, ming = duo_xiangshi(X, ['a', 'b'], jiaocha=False)
        self.assertEqual(Xin.shape, (1, 4))
        self.assertNotIn('a*b', ming)

    def test_fanxiang(self):
        X = np.array([[0.0], [5.0], [10.0]])
        bian = fanxiang(X, 0, 5)
        self.assertEqual(bian[0], 0)
        self.assertEqual(bian[2], 4)
        with self.assertRaises(ValueError):
            fanxiang(X, 0, 1)

    def test_fanxiang_changliang_lie(self):
        X = np.array([[3.0], [3.0]])
        self.assertEqual(fanxiang(X, 0, 5).tolist(), [0.0, 0.0])

    def test_du_re(self):
        X = np.array([[1.0, 10.0], [2.0, 20.0], [1.0, 30.0]])
        Xin, ming = du_re(X, [0], ['a', 'b'])
        self.assertEqual(Xin.shape, (3, 3))
        self.assertEqual(ming, ['b', 'a=1', 'a=2'])
        self.assertEqual(Xin[:, 1].tolist(), [1.0, 0.0, 1.0])
        # 无效列下标被忽略
        Xin2, ming2 = du_re(X, [99], ['a', 'b'])
        self.assertEqual(Xin2.shape, (3, 2))

    def test_duishu(self):
        X = np.array([[-1.0], [0.0], [1.0]])
        Xin = duishu(X, [0])
        self.assertAlmostEqual(float(Xin[0, 0]), 0.0)
        self.assertAlmostEqual(float(Xin[2, 0]), np.log(2))

    def test_fangcha_xuanze(self):
        X = np.array([[1.0, 5.0], [1.0, 7.0], [1.0, 9.0]])
        Xin, bao, shan = fangcha_xuanze(X, ['a', 'b'], 1e-8)
        self.assertEqual(Xin.shape, (3, 1))
        self.assertEqual(bao, ['b'])
        self.assertEqual(shan, ['a'])

    def test_xiangguan_xuanze(self):
        rng = np.random.default_rng(1)
        X = rng.normal(size=(100, 4))
        y = (X[:, 0] * 3 + X[:, 1] * 0.1 > 0).astype(int)
        Xin, bao, shan = xiangguan_xuanze(X, y, ['a', 'b', 'c', 'd'], 2)
        self.assertEqual(Xin.shape[1], 2)
        self.assertIn('a', bao)
        self.assertEqual(len(shan), 2)
        with self.assertRaises(ValueError):
            xiangguan_xuanze(X, y, ['a'], 0)


class QiyueTest(unittest.TestCase):
    def test_moban(self):
        X = np.array([[1.0, 5.0], [2.0, 6.0]])
        q = qiyue_moban(['a', 'b'], X, np.array([0, 1]))
        self.assertEqual(q['a']['zuixiao'], 1.0)
        self.assertEqual(q['a']['zuida'], 2.0)
        self.assertIn('label', q)

    def test_jiancha_tongguo(self):
        hang = [{'a': 1, 'b': 2}]
        jieguo = jiancha_qiyue(hang, {'a': {'leixing': 'number',
                                          'zuixiao': 0, 'zuida': 10}})
        self.assertEqual(jieguo['weigui_shu'], 0)
        self.assertEqual(jieguo['tongguo_lv'], 1.0)

    def test_jiancha_gezhong_weigui(self):
        hang = [{'a': None}, {'a': 100}, {'a': 'x'}, {'a': 5}]
        jieguo = jiancha_qiyue(hang, {'a': {
            'leixing': 'number', 'zuixiao': 0, 'zuida': 10,
            'feikong': True}})
        self.assertEqual(jieguo['weigui_shu'], 3)
        wenti = [x['wenti'] for x in jieguo['weigui']]
        self.assertTrue(any('不能为空' in w for w in wenti))
        self.assertTrue(any('最大值' in w for w in wenti))
        self.assertTrue(any('不是数值' in w for w in wenti))

    def test_meiju_yu_weiyi(self):
        hang = [{'a': 1}, {'a': 2}, {'a': 2}]
        jieguo = jiancha_qiyue(hang, {'a': {
            'leixing': 'number', 'meiju': [1], 'weiyi': True}})
        self.assertEqual(jieguo['weigui_shu'], 2)
        self.assertIn('weiyi_chongfu', jieguo)

    def test_kong_qiyue(self):
        with self.assertRaises(ValueError):
            jiancha_qiyue([{'a': 1}], {})


class TezhengLiuchengTest(unittest.TestCase):
    def test_zuhe_liucheng(self):
        rng = np.random.default_rng(2)
        X = rng.normal(size=(50, 4))
        y = (X[:, 0] > 0).astype(int)
        jieguo = yunxing_tezheng(X, y, ['a', 'b', 'c', 'd'], {
            'duo_xiangshi': True, 'fangcha_yuzhi': 1e-8,
            'xiangguan_top': 5})
        self.assertGreater(jieguo['ziduan_shu'], 4)
        self.assertEqual(len(jieguo['yangben_li']), 3)
        self.assertTrue(any(x['buzhou'] == 'duo_xiangshi'
                            for x in jieguo['buzhou']))
        self.assertTrue(any(x['buzhou'] == 'xiangguan_xuanze'
                            for x in jieguo['buzhou']))
        self.assertIn('a', jieguo['xueyuan'])

    def test_fanxiang_yu_dure_buzhou(self):
        X = np.array([[1.0, 0.0], [2.0, 1.0], [3.0, 0.0]])
        y = np.array([0, 1, 0])
        jieguo = yunxing_tezheng(X, y, ['a', 'b'], {
            'fanxiang': {'lie': 0, 'bin_shu': 3}, 'du_re': [1]})
        buzhou = [x['buzhou'] for x in jieguo['buzhou']]
        self.assertIn('fanxiang', buzhou)
        self.assertIn('du_re', buzhou)
        self.assertTrue(any(z.endswith('_bin') for z in jieguo['ziduan']))


class TezhengJiekouTest(unittest.TestCase):
    def test_features_zhengchang(self):
        p = _csv('a,b,label\n1,2,0\n2,3,1\n3,4,0\n')
        try:
            bao = _kehu.post('/shuju/features', headers=_tou('tigong1'), json={
                'lujing': str(p), 'geshi': 'csv',
                'peizhi': {'duo_xiangshi': True}}).json()
        finally:
            p.unlink()
        self.assertEqual(bao['code'], 0)
        self.assertNotIn('X', bao['data'])
        self.assertGreater(bao['data']['ziduan_shu'], 2)

    def test_features_quanxian(self):
        bao = _kehu.post('/shuju/features', headers=_tou('shiyong1'), json={
            'lujing': 'x.csv'})
        self.assertEqual(bao.status_code, 403)

    def test_features_wenjian_bucunzai(self):
        bao = _kehu.post('/shuju/features', headers=_tou('tigong1'), json={
            'lujing': 'D:/no/such.csv'})
        self.assertEqual(bao.status_code, 404)

    def test_qiyue_zhengchang(self):
        p = _csv('a,b,label\n1,2,0\n2,3,1\n')
        try:
            bao = _kehu.post('/shuju/qiyue', headers=_tou('tigong1'), json={
                'lujing': str(p),
                'qiyue': {'a': {'leixing': 'number', 'zuixiao': 0,
                                'zuida': 2}}}).json()
        finally:
            p.unlink()
        self.assertEqual(bao['code'], 0)
        self.assertEqual(bao['data']['weigui_shu'], 0)

    def test_qiyue_kong(self):
        bao = _kehu.post('/shuju/qiyue', headers=_tou('tigong1'), json={
            'lujing': 'x.csv', 'qiyue': {}})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

    def test_qiyue_quanxian(self):
        bao = _kehu.post('/shuju/qiyue', headers=_tou('shiyong1'), json={
            'lujing': 'x.csv', 'qiyue': {'a': {}}})
        self.assertEqual(bao.status_code, 403)

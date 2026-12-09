"""RDP 隐私会计：公式、组合、换算与接口。"""

import math
import unittest

from fastapi.testclient import TestClient

from main import app
from backend import dao
from backend.privacy import (gaosi_rdp, jiancheng_eps, lap_rdp, rdp_dao_dp,
                             zonghe_rdp, zuijia_alpha)

_kehu = None
_LINGPAI = {}


def setUpModule():
    global _kehu
    _kehu = TestClient(app)
    _kehu.__enter__()
    for ming, mima in (('shiyong1', '123456'), ('shiyong2', '123456')):
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': mima}).json()
        _LINGPAI[ming] = bao['data']['token']


def tearDownModule():
    _kehu.__exit__(None, None, None)


def _tou(ming):
    return {'Authorization': 'Bearer ' + _LINGPAI[ming]}


def _shujuji(mingcheng):
    for xiang in dao.shujuji_liechu(None, True, 1, 100)['items']:
        if xiang['mingcheng'] == mingcheng:
            return xiang['id']
    raise AssertionError(mingcheng)


class LapRdpTest(unittest.TestCase):
    def test_shuzhi(self):
        self.assertAlmostEqual(lap_rdp(2.0, 1.0, 2.0), 0.200304, places=6)

    def test_ling_mingan_du(self):
        self.assertEqual(lap_rdp(2.0, 0.0, 2.0), 0.0)

    def test_canshu_jiaoyan(self):
        with self.assertRaises(ValueError):
            lap_rdp(1.0, 1.0, 2.0)
        with self.assertRaises(ValueError):
            lap_rdp(2.0, 1.0, 0.0)
        with self.assertRaises(ValueError):
            lap_rdp(2.0, -1.0, 2.0)


class GaosiRdpTest(unittest.TestCase):
    def test_gongshi(self):
        self.assertAlmostEqual(gaosi_rdp(4.0, 1.0, 2.0), 0.5)

    def test_canshu_jiaoyan(self):
        with self.assertRaises(ValueError):
            gaosi_rdp(1.0, 1.0, 2.0)
        with self.assertRaises(ValueError):
            gaosi_rdp(2.0, 1.0, 0.0)
        with self.assertRaises(ValueError):
            gaosi_rdp(2.0, -1.0, 2.0)


class ZongheTest(unittest.TestCase):
    def test_xianxing_zonghe(self):
        dan = lap_rdp(2.0, 1.0, 2.0)
        self.assertAlmostEqual(zonghe_rdp(6, 2.0, 1.0, 2.0), 6 * dan)

    def test_gaosi_zonghe(self):
        self.assertAlmostEqual(zonghe_rdp(3, 4.0, 1.0, 2.0, 'gaussian'), 1.5)

    def test_canshu_jiaoyan(self):
        with self.assertRaises(ValueError):
            zonghe_rdp(-1, 2.0, 1.0, 2.0)
        with self.assertRaises(ValueError):
            zonghe_rdp(1, 2.0, 1.0, 2.0, 'buzhidao')


class DaoDpTest(unittest.TestCase):
    def test_huansuan(self):
        jieguo = rdp_dao_dp(1.0, 2.0, 1e-5)
        self.assertAlmostEqual(jieguo, 1.0 + math.log(1e5), places=6)

    def test_canshu_jiaoyan(self):
        with self.assertRaises(ValueError):
            rdp_dao_dp(1.0, 1.0, 1e-5)
        with self.assertRaises(ValueError):
            rdp_dao_dp(1.0, 2.0, 0.0)
        with self.assertRaises(ValueError):
            rdp_dao_dp(1.0, 2.0, 1.0)


class ZuiyouAlphaTest(unittest.TestCase):
    def test_fanhui_zui_xiao(self):
        jieguo = zuijia_alpha(6, 1.0, 2.0, 1e-5)
        zuiyou = jieguo['zuiyou']
        self.assertEqual(zuiyou['alpha'], 256.0)
        for xiang in jieguo['quxian']:
            self.assertGreaterEqual(xiang['dp_eps'], zuiyou['dp_eps'] - 1e-12)
        self.assertEqual(len(jieguo['quxian']), 24)

    def test_zidingyi_alpha(self):
        jieguo = zuijia_alpha(2, 1.0, 2.0, 1e-5, alphas=[2.0, 4.0])
        self.assertEqual(len(jieguo['quxian']), 2)

    def test_jiancheng(self):
        self.assertAlmostEqual(jiancheng_eps(6, 0.5), 3.0)


class KuaijiJiekouTest(unittest.TestCase):
    def setUp(self):
        bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
            'mingcheng': '会计测试任务', 'lunshu': 2, 'piliang_daxiao': 16,
            'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
            'yusuan_shangxian': 2.0, 'yunxing_moshi': 'moni',
            'canjia': [{'shujuji_id': _shujuji('医疗影像特征集')},
                       {'shujuji_id': _shujuji('金融风控特征集')}]}).json()
        self.rid = bao['data']['id']

    def tearDown(self):
        _kehu.patch(f'/guanli/renwu/{self.rid}', headers={
            'Authorization': 'Bearer ' + _kehu.post(
                '/yonghu/denglu', json={'yonghuming': 'admin',
                                        'mima': 'admin123'}).json()['data']['token']},
            json={'zhuangtai': 'yiquxiao'})

    def test_kuaiji_baogao(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/yinsi/kuaiji',
                        headers=_tou('shiyong1')).json()
        self.assertEqual(bao['code'], 0)
        shuju = bao['data']
        self.assertEqual(shuju['lunshu'], 2)
        self.assertEqual(shuju['chidu'], 2.0)
        self.assertGreater(shuju['rdp_eps'], 0)
        self.assertAlmostEqual(shuju['jiancheng_eps'], 1.0)
        self.assertEqual(len(shuju['quxian']), 24)

    def test_yuequan(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/yinsi/kuaiji',
                        headers=_tou('shiyong2'))
        self.assertEqual(bao.status_code, 403)

    def test_bucunzai(self):
        bao = _kehu.get('/xunlian/999999/yinsi/kuaiji',
                        headers=_tou('shiyong1'))
        self.assertEqual(bao.status_code, 404)

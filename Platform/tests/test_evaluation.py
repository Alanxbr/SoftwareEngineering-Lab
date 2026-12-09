"""模型评估：参数回读、离线指标与逐轮对比。"""

import time
import unittest

from fastapi.testclient import TestClient

from main import app
from backend import dao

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


def _jian_renwu(ming, lunshu=2):
    bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
        'mingcheng': ming, 'lunshu': lunshu, 'piliang_daxiao': 16,
        'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
        'yusuan_shangxian': 5.0, 'yunxing_moshi': 'moni',
        'canjia': [{'shujuji_id': _shujuji('医疗影像特征集')},
                   {'shujuji_id': _shujuji('金融风控特征集')}]}).json()
    return bao['data']['id']


def _deng(rid, mubiao, huan=200):
    renwu = dao.renwu_an_id(rid)
    for _ in range(huan):
        if renwu['zhuangtai'] in mubiao:
            return renwu
        time.sleep(0.1)
        renwu = dao.renwu_an_id(rid)
    return renwu


class PingguJiekouTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rid = _jian_renwu('评估测试任务', lunshu=2)
        _kehu.post(f'/xunlian/{cls.rid}/qidong', headers=_tou('shiyong1'))
        _deng(cls.rid, ('yiwancheng', 'yichang'))

    def test_pinggu_moren_zuixin_lun(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/pinggu',
                        headers=_tou('shiyong1')).json()
        self.assertEqual(bao['code'], 0)
        shuju = bao['data']
        self.assertEqual(shuju['lunci'], 2)
        self.assertIn('auc', shuju)
        self.assertIn('hunxiao_juzhen', shuju)
        self.assertGreaterEqual(shuju['zhunquelv'], 0.0)

    def test_pinggu_zhi_ding_lun(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/pinggu?lunci=1',
                        headers=_tou('shiyong1')).json()
        self.assertEqual(bao['data']['lunci'], 1)

    def test_pinggu_bucunzai_lun(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/pinggu?lunci=99',
                        headers=_tou('shiyong1'))
        self.assertEqual(bao.status_code, 404)

    def test_pinggu_zonglan(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/pinggu/zonglan',
                        headers=_tou('shiyong1')).json()
        self.assertEqual(bao['code'], 0)
        lun = bao['data']['lunci']
        self.assertEqual(len(lun), 2)
        self.assertTrue(all(x['kexuan'] for x in lun))
        self.assertIsNotNone(bao['data']['zuiyou'])

    def test_yuequan(self):
        bao = _kehu.get(f'/xunlian/{self.rid}/pinggu',
                        headers=_tou('shiyong2'))
        self.assertEqual(bao.status_code, 403)

    def test_renwu_bucunzai(self):
        bao = _kehu.get('/xunlian/999999/pinggu',
                        headers=_tou('shiyong1'))
        self.assertEqual(bao.status_code, 404)


class PingguBianjieTest(unittest.TestCase):
    def test_wu_lunci(self):
        rid = _jian_renwu('评估无轮次任务', lunshu=1)
        try:
            bao = _kehu.get(f'/xunlian/{rid}/pinggu',
                            headers=_tou('shiyong1'))
            self.assertEqual(bao.status_code, 404)
            self.assertEqual(bao.json()['code'], 4040)
        finally:
            _kehu.patch(f'/guanli/renwu/{rid}', headers={
                'Authorization': 'Bearer ' + _kehu.post(
                    '/yonghu/denglu', json={'yonghuming': 'admin',
                                            'mima': 'admin123'}).json()['data']['token']},
                json={'zhuangtai': 'yiquxiao'})

    def test_canshu_wenjian_bucunzai(self):
        rid = _jian_renwu('评估坏参数任务', lunshu=1)
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, 'D:/no/such/canshu.json', 2)
        try:
            bao = _kehu.get(f'/xunlian/{rid}/pinggu',
                            headers=_tou('shiyong1'))
            self.assertEqual(bao.status_code, 400)
            self.assertEqual(bao.json()['code'], 4005)
        finally:
            _kehu.patch(f'/guanli/renwu/{rid}', headers={
                'Authorization': 'Bearer ' + _kehu.post(
                    '/yonghu/denglu', json={'yonghuming': 'admin',
                                            'mima': 'admin123'}).json()['data']['token']},
                json={'zhuangtai': 'yiquxiao'})

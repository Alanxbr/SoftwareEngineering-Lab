"""推理、HTML 报告、系统自检与任务对比。"""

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


def _jian(ming, lunshu=1):
    bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
        'mingcheng': ming, 'lunshu': lunshu, 'piliang_daxiao': 16,
        'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
        'yusuan_shangxian': 3.0, 'yunxing_moshi': 'moni',
        'canjia': [{'shujuji_id': _shujuji('医疗影像特征集')},
                   {'shujuji_id': _shujuji('金融风控特征集')}]}).json()
    return bao['data']['id']


class TuiliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rid = _jian('推理测试任务', lunshu=1)
        _kehu.post(f'/xunlian/{cls.rid}/qidong', headers=_tou('shiyong1'))
        renwu = dao.renwu_an_id(cls.rid)
        for _ in range(150):
            if renwu['zhuangtai'] in ('yiwancheng', 'yichang'):
                break
            time.sleep(0.1)
            renwu = dao.renwu_an_id(cls.rid)
        cls.bid = _kehu.post('/moxing/banben', headers=_tou('shiyong1'),
                             json={'renwu_id': cls.rid, 'lunci_hao': 1,
                                   'mingcheng': '推理版本'}).json()['data']['id']

    def test_yuce_zhengchang(self):
        bao = _kehu.post('/moxing/yuce', headers=_tou('shiyong1'), json={
            'banben_id': self.bid, 'tezheng': [0.1] * 8}).json()
        self.assertEqual(bao['code'], 0)
        self.assertIn(bao['data']['leibie'], (0, 1))
        self.assertEqual(len(bao['data']['gailv']), 2)
        self.assertAlmostEqual(sum(bao['data']['gailv']), 1.0, places=5)

    def test_weidu_cuowu(self):
        bao = _kehu.post('/moxing/yuce', headers=_tou('shiyong1'), json={
            'banben_id': self.bid, 'tezheng': [0.1] * 3})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

    def test_banben_bucunzai(self):
        bao = _kehu.post('/moxing/yuce', headers=_tou('shiyong1'), json={
            'banben_id': 999999, 'tezheng': [0.1] * 8})
        self.assertEqual(bao.status_code, 404)

    def test_yuequan(self):
        bao = _kehu.post('/moxing/yuce', headers=_tou('shiyong2'), json={
            'banben_id': self.bid, 'tezheng': [0.1] * 8})
        self.assertEqual(bao.status_code, 403)


class BaogaoTest(unittest.TestCase):
    def test_baogao_html(self):
        rid = _jian('报告测试任务', lunshu=1)
        _kehu.post(f'/xunlian/{rid}/qidong', headers=_tou('shiyong1'))
        for _ in range(100):
            if dao.renwu_an_id(rid)['zhuangtai'] in ('yiwancheng', 'yichang'):
                break
            time.sleep(0.1)
        xiangying = _kehu.get(f'/xunlian/{rid}/baogao',
                              headers=_tou('shiyong1'))
        self.assertEqual(xiangying.status_code, 200)
        self.assertIn('text/html', xiangying.headers['content-type'])
        self.assertIn('损失曲线', xiangying.text)
        self.assertIn('<svg', xiangying.text)

    def test_baogao_bucunzai(self):
        self.assertEqual(
            _kehu.get('/xunlian/999999/baogao',
                      headers=_tou('shiyong1')).status_code, 404)


class ZijianTest(unittest.TestCase):
    def test_zijian(self):
        bao = _kehu.get('/xitong/zijian').json()
        self.assertEqual(bao['code'], 0)
        self.assertIn(bao['data']['zhuangtai'], ('ok', 'warn', 'error'))
        ming = [x['ming'] for x in bao['data']['xiang']]
        self.assertIn('数据库', ming)
        self.assertIn('JWT 密钥', ming)


class DuibiTest(unittest.TestCase):
    def test_duibi(self):
        a = _jian('对比任务A')
        b = _jian('对比任务B')
        bao = _kehu.get(f'/xunlian/duibi?ids={a},{b}',
                        headers=_tou('shiyong1')).json()
        self.assertEqual(bao['code'], 0)
        self.assertEqual(len(bao['data']['renwu']), 2)
        self.assertIn('zuiyou', bao['data'])

    def test_kong_ids(self):
        bao = _kehu.get('/xunlian/duibi', headers=_tou('shiyong1'))
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

    def test_yuequan(self):
        a = _jian('对比越权任务')
        bao = _kehu.get(f'/xunlian/duibi?ids={a}',
                        headers=_tou('shiyong2'))
        self.assertEqual(bao.status_code, 403)

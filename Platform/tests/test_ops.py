"""运维增强：任务模板、告警、模型版本、实验跟踪与审计。"""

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
    for ming, mima in (('admin', 'admin123'), ('shiyong1', '123456'),
                       ('shiyong2', '123456'), ('tigong1', '123456')):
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


def _jian_renwu(ming, lunshu=1):
    bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
        'mingcheng': ming, 'lunshu': lunshu, 'piliang_daxiao': 16,
        'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
        'yusuan_shangxian': 3.0, 'yunxing_moshi': 'moni',
        'canjia': [{'shujuji_id': _shujuji('医疗影像特征集')},
                   {'shujuji_id': _shujuji('金融风控特征集')}]}).json()
    assert bao['code'] == 0, bao
    return bao['data']['id']


def _pao_wan(rid):
    _kehu.post(f'/xunlian/{rid}/qidong', headers=_tou('shiyong1'))
    renwu = dao.renwu_an_id(rid)
    for _ in range(200):
        if renwu['zhuangtai'] in ('yiwancheng', 'yichang'):
            return renwu
        time.sleep(0.1)
        renwu = dao.renwu_an_id(rid)
    return renwu


class MobanTest(unittest.TestCase):
    def test_cong_renwu_baocun_bing_yingyong(self):
        rid = _jian_renwu('模板来源任务')
        bao = _kehu.post('/moban', headers=_tou('shiyong1'), json={
            'renwu_id': rid, 'mingcheng': '标准两方模板'}).json()
        self.assertEqual(bao['code'], 0)
        mid = bao['data']['id']
        lie = _kehu.get('/moban', headers=_tou('shiyong1')).json()
        self.assertIn(mid, [x['id'] for x in lie['data']])
        ying = _kehu.post(f'/moban/{mid}/yingyong', headers=_tou('shiyong1'),
                          json={'mingcheng': '模板生成任务'}).json()
        self.assertEqual(ying['code'], 0)
        self.assertEqual(ying['data']['mingcheng'], '模板生成任务')
        shan = _kehu.delete(f'/moban/{mid}', headers=_tou('shiyong1'))
        self.assertEqual(shan.json()['code'], 0)

    def test_moban_quanxian(self):
        rid = _jian_renwu('模板权限任务')
        bao = _kehu.post('/moban', headers=_tou('shiyong2'), json={
            'renwu_id': rid, 'mingcheng': '越权模板'})
        self.assertEqual(bao.status_code, 403)

    def test_moban_bucunzai(self):
        bao = _kehu.post('/moban/999999/yingyong',
                         headers=_tou('shiyong1'), json={})
        self.assertEqual(bao.status_code, 404)


class GaojingTest(unittest.TestCase):
    def test_crud_yu_pinggu(self):
        bao = _kehu.post('/gaojing', headers=_tou('admin'), json={
            'mingcheng': '异常任务告警', 'zhibiao': 'yichang_renwu',
            'bijiao': '>=', 'yuzhi': 0, 'jibie': 'warn'}).json()
        self.assertEqual(bao['code'], 0)
        gid = bao['data']['id']
        lie = _kehu.get('/gaojing', headers=_tou('admin')).json()
        self.assertIn(gid, [x['id'] for x in lie['data']])
        pg = _kehu.post('/gaojing/pinggu', headers=_tou('admin')).json()
        self.assertGreaterEqual(pg['data']['shu'], 1)
        jilu = _kehu.get('/gaojing/jilu', headers=_tou('admin')).json()
        self.assertGreaterEqual(len(jilu['data']), 1)
        gai = _kehu.patch(f'/gaojing/{gid}', headers=_tou('admin'), json={
            'mingcheng': '改名', 'zhibiao': 'bingfa', 'bijiao': '>',
            'yuzhi': 100, 'jibie': 'info'})
        self.assertEqual(gai.json()['data']['mingcheng'], '改名')
        shan = _kehu.delete(f'/gaojing/{gid}', headers=_tou('admin'))
        self.assertEqual(shan.json()['code'], 0)

    def test_feiguanliyuan(self):
        self.assertEqual(_kehu.get('/gaojing', headers=_tou('tigong1')).status_code, 403)
        self.assertEqual(_kehu.post('/gaojing/pinggu', headers=_tou('tigong1')).status_code, 403)


class BanbenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rid = _jian_renwu('版本测试任务', lunshu=1)
        _pao_wan(cls.rid)

    def test_zhuce_liechu_duibi_shanchu(self):
        bao = _kehu.post('/moxing/banben', headers=_tou('shiyong1'), json={
            'renwu_id': self.rid, 'lunci_hao': 1,
            'mingcheng': 'v1', 'biaoqian': '首个版本'}).json()
        self.assertEqual(bao['code'], 0)
        bid = bao['data']['id']
        lie = _kehu.get('/moxing/banben', headers=_tou('shiyong1')).json()
        self.assertIn(bid, [x['id'] for x in lie['data']])
        db = _kehu.post('/moxing/banben/duibi', headers=_tou('shiyong1'),
                        json={'ids': [bid]}).json()
        self.assertEqual(db['data']['zuiyou']['id'], bid)
        shan = _kehu.delete(f'/moxing/banben/{bid}', headers=_tou('shiyong1'))
        self.assertEqual(shan.json()['code'], 0)

    def test_lunci_bucunzai(self):
        bao = _kehu.post('/moxing/banben', headers=_tou('shiyong1'), json={
            'renwu_id': self.rid, 'lunci_hao': 99, 'mingcheng': 'v99'})
        self.assertEqual(bao.status_code, 404)


class ShiyanTest(unittest.TestCase):
    def test_crud_yu_duibi(self):
        a = _kehu.post('/shiyan', headers=_tou('shiyong1'), json={
            'mingcheng': '实验A', 'canshu': {'lr': 0.05},
            'zhibiao': {'acc': 0.9}, 'biaoqian': 'baseline'}).json()
        b = _kehu.post('/shiyan', headers=_tou('shiyong1'), json={
            'mingcheng': '实验B', 'canshu': {'lr': 0.1},
            'zhibiao': {'acc': 0.92}}).json()
        self.assertEqual(a['code'], 0)
        db = _kehu.post('/shiyan/duibi', headers=_tou('shiyong1'),
                        json={'ids': [a['data']['id'], b['data']['id']]}).json()
        self.assertEqual(db['data']['canshu_jian'], ['lr'])
        self.assertEqual(db['data']['zhibiao_jian'], ['acc'])
        lie = _kehu.get('/shiyan', headers=_tou('shiyong1')).json()
        self.assertGreaterEqual(len(lie['data']), 2)
        shan = _kehu.delete(f"/shiyan/{a['data']['id']}",
                            headers=_tou('shiyong1'))
        self.assertEqual(shan.json()['code'], 0)

    def test_yuequan(self):
        a = _kehu.post('/shiyan', headers=_tou('shiyong1'), json={
            'mingcheng': '私有实验'}).json()
        bao = _kehu.delete(f"/shiyan/{a['data']['id']}",
                           headers=_tou('shiyong2'))
        self.assertEqual(bao.status_code, 403)


class AuditTest(unittest.TestCase):
    def test_daochu_yu_tongji(self):
        bao = _kehu.get('/guanli/audit/daochu', headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        self.assertIn('时间', bao['data']['neirong'])
        tong = _kehu.get('/guanli/audit/tongji', headers=_tou('admin')).json()
        self.assertIn('leixing', tong['data'])
        self.assertIn('meiri', tong['data'])

    def test_feiguanliyuan(self):
        self.assertEqual(
            _kehu.get('/guanli/audit/daochu', headers=_tou('tigong1')).status_code, 403)

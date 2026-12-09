"""数据文件、批量操作与通知模板。"""

import base64
import unittest
import uuid

from fastapi.testclient import TestClient

from main import app
from backend import dao

_kehu = None
_LINGPAI = {}


def setUpModule():
    global _kehu
    _kehu = TestClient(app)
    _kehu.__enter__()
    for ming, mima in (('admin', 'admin123'), ('tigong1', '123456'),
                       ('shiyong1', '123456')):
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': mima}).json()
        _LINGPAI[ming] = bao['data']['token']


def tearDownModule():
    _kehu.__exit__(None, None, None)


def _tou(ming):
    return {'Authorization': 'Bearer ' + _LINGPAI[ming]}


def _b64(neirong: bytes) -> str:
    return base64.b64encode(neirong).decode('ascii')


class WenjianTest(unittest.TestCase):
    def test_shangchuan_liechu_yulan_shanchu(self):
        neirong = b'a,b,label\n1,2,0\n3,4,1\n'
        bao = _kehu.post('/wenjian', headers=_tou('tigong1'), json={
            'neirong': _b64(neirong), 'geshi': 'csv'}).json()
        self.assertEqual(bao['code'], 0)
        ming = bao['data']['wenjian']
        self.assertGreater(bao['data']['daxiao'], 0)
        lie = _kehu.get('/wenjian', headers=_tou('tigong1')).json()
        self.assertIn(ming, [x['wenjian'] for x in lie['data']])
        yulan = _kehu.get(f'/wenjian/{ming}/yulan',
                          headers=_tou('tigong1')).json()
        self.assertEqual(yulan['data']['zong_hang'], 3)
        shan = _kehu.delete(f'/wenjian/{ming}', headers=_tou('tigong1'))
        self.assertEqual(shan.json()['code'], 0)

    def test_feifa_base64(self):
        bao = _kehu.post('/wenjian', headers=_tou('tigong1'), json={
            'neirong': 'not base64!!!', 'geshi': 'csv'})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

    def test_geshi_buhefa(self):
        bao = _kehu.post('/wenjian', headers=_tou('tigong1'), json={
            'neirong': _b64(b'x'), 'geshi': 'exe'})
        self.assertEqual(bao.status_code, 400)

    def test_yuequan(self):
        bao = _kehu.post('/wenjian', headers=_tou('shiyong1'), json={
            'neirong': _b64(b'x'), 'geshi': 'csv'})
        self.assertEqual(bao.status_code, 403)

    def test_lujing_chuanyue(self):
        from backend import files
        from backend.db import YewuCuowu
        with self.assertRaises(YewuCuowu):
            files._anquan_lujing(dao.yonghu_an_ming('tigong1'), '../pingtai.db')
        with self.assertRaises(YewuCuowu):
            files._anquan_lujing(dao.yonghu_an_ming('tigong1'), 'a/b.csv')

    def test_yulan_bucunzai(self):
        bao = _kehu.get('/wenjian/bucunzai.csv/yulan',
                        headers=_tou('tigong1'))
        self.assertEqual(bao.status_code, 404)


class PiliangTest(unittest.TestCase):
    def test_piliang_dengji(self):
        ming = '批量_' + uuid.uuid4().hex[:4]
        bao = _kehu.post('/piliang/shuju', headers=_tou('tigong1'), json={
            'xiang': [
                {'mingcheng': ming + '_a', 'geshi': 'csv', 'daxiao': 1000,
                 'yangben_shu': 10, 'ziduan': ['a', 'label']},
                {'mingcheng': ming + '_b', 'geshi': 'csv', 'daxiao': 1000,
                 'yangben_shu': 0, 'ziduan': ['a']},
            ]}).json()
        self.assertEqual(bao['data']['zongshu'], 2)
        self.assertEqual(bao['data']['chenggong'], 1)
        self.assertEqual(len(bao['data']['shibai']), 1)

    def test_piliang_pinggu(self):
        wancheng = [x for x in _kehu.get(
            '/xunlian', headers=_tou('shiyong1')).json()['data']['items']
            if x['zhuangtai'] == 'yiwancheng']
        if not wancheng:
            self.skipTest('没有已完成任务')
        bao = _kehu.post('/piliang/pinggu', headers=_tou('shiyong1'),
                         json={'ids': [wancheng[0]['id']]}).json()
        self.assertEqual(bao['code'], 0)
        self.assertEqual(bao['data']['zongshu'], 1)

    def test_piliang_banben(self):
        bao = _kehu.post('/piliang/banben', headers=_tou('shiyong1'), json={
            'xiang': [{'renwu_id': 999999, 'lunci_hao': 1,
                       'mingcheng': 'x'}]}).json()
        self.assertEqual(bao['data']['chenggong'], 0)
        self.assertEqual(len(bao['data']['shibai']), 1)


class TongzhiMobanTest(unittest.TestCase):
    def test_crud_yu_yulan(self):
        moban = _kehu.get('/tongzhi/moban', headers=_tou('admin')).json()
        self.assertGreaterEqual(len(moban['data']), 3)
        bao = _kehu.post('/tongzhi/moban', headers=_tou('admin'), json={
            'mingcheng': '自定义', 'biaoti': '任务 {renwu} 完成',
            'neirong': '共 {lunshu} 轮', 'leixing': 'good'}).json()
        self.assertEqual(bao['code'], 0)
        tid = bao['data']['id']
        yulan = _kehu.post(f'/tongzhi/moban/{tid}/yulan',
                           headers=_tou('admin'),
                           json={'renwu': '演示', 'lunshu': 3}).json()
        self.assertEqual(yulan['data']['biaoti'], '任务 演示 完成')
        gai = _kehu.patch(f'/tongzhi/moban/{tid}', headers=_tou('admin'),
                          json={'mingcheng': '改名', 'biaoti': 'b',
                                'neirong': '', 'leixing': 'info'})
        self.assertEqual(gai.json()['data']['mingcheng'], '改名')
        shan = _kehu.delete(f'/tongzhi/moban/{tid}', headers=_tou('admin'))
        self.assertEqual(shan.json()['code'], 0)

    def test_que_bianliang(self):
        bao = _kehu.post('/tongzhi/moban/1/yulan', headers=_tou('admin'),
                         json={'renwu': 'x'})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

    def test_yuequan(self):
        self.assertEqual(
            _kehu.get('/tongzhi/moban', headers=_tou('tigong1')).status_code, 403)

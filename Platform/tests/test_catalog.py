"""数据目录、血缘、公告与用户偏好。"""

import unittest

from fastapi.testclient import TestClient

from main import app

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


class CatalogTest(unittest.TestCase):
    def test_zidian(self):
        bao = _kehu.get('/catalog/zidian/1', headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        self.assertEqual(bao['data']['shujuji_id'], 1)
        self.assertGreater(bao['data']['ziduan_shu'], 0)
        self.assertEqual(bao['data']['ziduan'][-1]['fenlei'], 'label')

    def test_quanmu(self):
        bao = _kehu.get('/catalog/quanmu', headers=_tou('admin')).json()
        self.assertGreaterEqual(bao['data']['shuju_shu'], 6)
        self.assertIn('csv', bao['data']['an_geshi'])
        self.assertTrue(bao['data']['changgong_ziduan'])

    def test_ziduan_shencha(self):
        bao = _kehu.get('/catalog/ziduan/label',
                        headers=_tou('admin')).json()
        self.assertGreaterEqual(len(bao['data']['chuxian']), 6)
        cuo = _kehu.get('/catalog/ziduan/bucunzai_ziduan',
                        headers=_tou('admin'))
        self.assertEqual(cuo.status_code, 404)

    def test_renwu_zhaiyao(self):
        bao = _kehu.get('/catalog/renwu', headers=_tou('admin')).json()
        self.assertIn('zhuangtai', bao['data'])
        self.assertIn('moxing', bao['data'])


class LineageTest(unittest.TestCase):
    def test_renwu_lineage(self):
        bao = _kehu.get('/lineage/renwu/1', headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        leixing = {x['leixing'] for x in bao['data']['jiedian']}
        self.assertIn('renwu', leixing)
        self.assertIn('shuju', leixing)
        self.assertTrue(bao['data']['bian'])

    def test_shuju_lineage(self):
        bao = _kehu.get('/lineage/shuju/1', headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        self.assertTrue(bao['data']['jiedian'])

    def test_shuju_lineage_wu_renwu(self):
        from backend import dao
        from backend.db import YewuCuowu
        from backend import lineage
        t = dao.yonghu_an_ming('tigong1')
        sid = dao.chuangjian_shujuji(t['id'], {
            'mingcheng': '孤儿数据集', 'geshi': 'csv', 'daxiao': 10,
            'yangben_shu': 1, 'ziduan': ['a']})
        with self.assertRaises(YewuCuowu):
            lineage.shuju_lineage(dao.yonghu_an_ming('admin'), sid)

    def test_quanju_lineage(self):
        bao = _kehu.get('/lineage/quanju', headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        self.assertTrue(bao['data']['jiedian'])


class GonggaoTest(unittest.TestCase):
    def test_crud_yu_dangqian(self):
        bao = _kehu.post('/gonggao', headers=_tou('admin'), json={
            'biaoti': '课程通知', 'neirong': '周五演示', 'qiyong': True}).json()
        self.assertEqual(bao['code'], 0)
        gid = bao['data']['id']
        dang = _kehu.get('/gonggao/dangqian', headers=_tou('shiyong1')).json()
        self.assertIn(gid, [x['id'] for x in dang['data']])
        gai = _kehu.patch(f'/gonggao/{gid}', headers=_tou('admin'), json={
            'biaoti': '课程通知（改）', 'neirong': '', 'qiyong': True})
        self.assertEqual(gai.json()['data']['biaoti'], '课程通知（改）')
        shan = _kehu.delete(f'/gonggao/{gid}', headers=_tou('admin'))
        self.assertEqual(shan.json()['code'], 0)

    def test_feiguanliyuan(self):
        bao = _kehu.post('/gonggao', headers=_tou('shiyong1'), json={
            'biaoti': '越权公告'})
        self.assertEqual(bao.status_code, 403)

    def test_gonggao_bucunzai(self):
        self.assertEqual(
            _kehu.delete('/gonggao/999999', headers=_tou('admin')).status_code, 404)


class PianhaoTest(unittest.TestCase):
    def test_moren_yu_gengxin(self):
        bao = _kehu.get('/pianhao', headers=_tou('shiyong1')).json()
        self.assertEqual(bao['data']['zhuti'], 'light')
        gai = _kehu.patch('/pianhao/zhuti', headers=_tou('shiyong1'),
                          json={'zhi': 'dark'}).json()
        self.assertEqual(gai['data']['zhuti'], 'dark')

    def test_weizhi_jian(self):
        bao = _kehu.patch('/pianhao/bucunzai', headers=_tou('shiyong1'),
                          json={'zhi': 'x'})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

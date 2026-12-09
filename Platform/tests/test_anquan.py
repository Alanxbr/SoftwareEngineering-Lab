"""安全增强：登录限流、刷新令牌轮换、权限点映射与配置存储。"""

import time
import unittest
import uuid

from fastapi.testclient import TestClient

from main import app
from backend import dao, quanxian
from backend.db import YewuCuowu
from backend.limiter import DengluXianliu, xianliu

_kehu = None
_LINGPAI = {}


def setUpModule():
    global _kehu
    _kehu = TestClient(app)
    _kehu.__enter__()
    for ming, mima in (('admin', 'admin123'), ('tigong1', '123456'),
                       ('shiyong1', '123456'), ('shiyong2', '123456')):
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': mima}).json()
        _LINGPAI[ming] = bao['data']


def tearDownModule():
    _kehu.__exit__(None, None, None)


def _tou(ming):
    return {'Authorization': 'Bearer ' + _LINGPAI[ming]['token']}


class XianliuDanweiTest(unittest.TestCase):
    def test_liuci_shibai_dongjie(self):
        xl = DengluXianliu(zuida_shibai=3, chuangkou_miao=60,
                           dongjie_miao=60)
        for _ in range(3):
            xl.shibai('k')
        with self.assertRaises(ValueError):
            xl.jiancha('k')
        self.assertGreater(xl.dongjie_shengyu('k'), 0)

    def test_chenggong_qingchu(self):
        xl = DengluXianliu(zuida_shibai=3, chuangkou_miao=60,
                           dongjie_miao=60)
        xl.shibai('k')
        xl.chenggong('k')
        xl.jiancha('k')
        self.assertEqual(xl.dongjie_shengyu('k'), 0)

    def test_chuangkou_guoqi_chongzhi(self):
        xl = DengluXianliu(zuida_shibai=2, chuangkou_miao=0,
                           dongjie_miao=0)
        xl.shibai('k')
        time.sleep(0.01)
        xl.shibai('k')
        # 窗口为 0 时旧记录立即过期，不会触发冻结
        self.assertEqual(xl.dongjie_shengyu('k'), 0)

    def test_jian_zhijian_geli(self):
        xl = DengluXianliu(zuida_shibai=1, chuangkou_miao=60,
                           dongjie_miao=60)
        xl.shibai('a')
        xl.jiancha('b')

    def test_qingkong(self):
        xl = DengluXianliu(zuida_shibai=1, chuangkou_miao=60,
                           dongjie_miao=60)
        xl.shibai('k')
        xl.qingkong()
        xl.jiancha('k')


class DengluXianliuLuyouTest(unittest.TestCase):
    def tearDown(self):
        xianliu.qingkong()

    def test_wuci_cuowu_hou_429(self):
        ming = 'xl_' + uuid.uuid4().hex[:6]
        # 用户不存在也计入失败
        for _ in range(5):
            bao = _kehu.post('/yonghu/denglu',
                             json={'yonghuming': ming, 'mima': 'bad'})
            self.assertEqual(bao.status_code, 401)
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': 'bad'})
        self.assertEqual(bao.status_code, 429)
        self.assertEqual(bao.json()['code'], 4031)

    def test_chenggong_keyi_chongzhi(self):
        ming = 'xlok_' + uuid.uuid4().hex[:6]
        _kehu.post('/yonghu/zhuce', json={
            'yonghuming': ming, 'mima': 'abc12345',
            'youxiang': 'a@b.com', 'jiaose': 'shiyongfang'})
        for _ in range(3):
            _kehu.post('/yonghu/denglu',
                       json={'yonghuming': ming, 'mima': 'bad'})
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': 'abc12345'})
        self.assertEqual(bao.status_code, 200)
        self.assertIn('shua_xin', bao.json()['data'])


class ShuaxinLingpaiTest(unittest.TestCase):
    def tearDown(self):
        xianliu.qingkong()

    def test_denglu_fanhui_shuaxin_lingpai(self):
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': 'shiyong1',
                               'mima': '123456'}).json()
        self.assertIn('shua_xin', bao['data'])
        self.assertIn('shua_xin_guoqi', bao['data'])

    def test_shuaxin_lunhuan_yu_jiu_lingpai_zuofei(self):
        dl = _kehu.post('/yonghu/denglu', json={
            'yonghuming': 'shiyong1', 'mima': '123456'}).json()['data']
        bao = _kehu.post('/yonghu/shuaxin',
                         json={'shua_xin': dl['shua_xin']})
        self.assertEqual(bao.status_code, 200)
        xin = bao.json()['data']
        self.assertNotEqual(xin['shua_xin'], dl['shua_xin'])
        # 旧刷新令牌已作废
        chong = _kehu.post('/yonghu/shuaxin',
                           json={'shua_xin': dl['shua_xin']})
        self.assertEqual(chong.status_code, 401)
        # 新访问令牌可用
        wo = _kehu.get('/yonghu/wo', headers={
            'Authorization': 'Bearer ' + xin['token']})
        self.assertEqual(wo.status_code, 200)

    def test_tuichu_hou_shuaxin_shibai(self):
        dl = _kehu.post('/yonghu/denglu', json={
            'yonghuming': 'shiyong1', 'mima': '123456'}).json()['data']
        tuichu = _kehu.post('/yonghu/tuichu',
                            json={'shua_xin': dl['shua_xin']})
        self.assertEqual(tuichu.status_code, 200)
        bao = _kehu.post('/yonghu/shuaxin',
                         json={'shua_xin': dl['shua_xin']})
        self.assertEqual(bao.status_code, 401)

    def test_wuxiao_shuaxin_lingpai(self):
        bao = _kehu.post('/yonghu/shuaxin',
                         json={'shua_xin': 'not-a-valid-token'})
        self.assertEqual(bao.status_code, 401)
        self.assertEqual(bao.json()['code'], 4010)

    def test_tingyong_hou_shuaxin_shibai(self):
        admin = _tou('admin')
        t = dao.yonghu_an_ming('shiyong2')
        dl = _kehu.post('/yonghu/denglu', json={
            'yonghuming': 'shiyong2', 'mima': '123456'}).json()['data']
        _kehu.patch(f"/guanli/yonghu/{t['id']}", headers=admin,
                    json={'zhuangtai': 'tingyong'})
        try:
            bao = _kehu.post('/yonghu/shuaxin',
                             json={'shua_xin': dl['shua_xin']})
            self.assertEqual(bao.status_code, 403)
        finally:
            _kehu.patch(f"/guanli/yonghu/{t['id']}", headers=admin,
                        json={'zhuangtai': 'zhengchang'})


class QuanxianDianTest(unittest.TestCase):
    def test_jiaose_yingse(self):
        self.assertTrue(quanxian.you_quanxian('guanliyuan', 'guanli:beifen'))
        self.assertTrue(quanxian.you_quanxian('tigongfang', 'shuju:dengji'))
        self.assertFalse(quanxian.you_quanxian('tigongfang', 'xunlian:chuangjian'))
        self.assertTrue(quanxian.you_quanxian('shiyongfang', 'xunlian:chuangjian'))
        self.assertFalse(quanxian.you_quanxian('shiyongfang', 'shuju:dengji'))
        self.assertFalse(quanxian.you_quanxian('weizhi', 'shuju:liechu'))

    def test_yilai_fangxing(self):
        jiancha = quanxian.yaoqiu_quanxian('shuju:dengji')
        tg = dao.yonghu_an_ming('tigong1')
        self.assertEqual(jiancha(tg)['yonghuming'], 'tigong1')
        admin = dao.yonghu_an_ming('admin')
        self.assertEqual(jiancha(admin)['yonghuming'], 'admin')
        with self.assertRaises(YewuCuowu) as e:
            jiancha(dao.yonghu_an_ming('shiyong1'))
        self.assertEqual(e.exception.cuowu_ma, 4030)

    def test_quanxian_dingyi_dou_you_zhuse(self):
        for quan in quanxian.QUANXIAN_DINGYI:
            juese = [j for j, s in quanxian.JIAOSE_QUANXIAN.items() if quan in s]
            self.assertTrue(juese, quan)


class PeizhiCunchuTest(unittest.TestCase):
    def test_baocun_yu_duqu(self):
        dao.peizhi_baocun('ceshi.jian', 'zhi1', '测试配置')
        hang = dao.peizhi_an_jian('ceshi.jian')
        self.assertEqual(hang['zhi'], 'zhi1')
        dao.peizhi_baocun('ceshi.jian', 'zhi2')
        self.assertEqual(dao.peizhi_an_jian('ceshi.jian')['zhi'], 'zhi2')
        self.assertTrue(any(x['jian'] == 'ceshi.jian'
                            for x in dao.peizhi_liechu()))

"""运维能力：监控指标、配置中心、用户导入导出。"""

import unittest
import uuid

from fastapi.testclient import TestClient

from main import app
from backend import jiankong

_kehu = None
_LINGPAI = {}


def setUpModule():
    global _kehu
    _kehu = TestClient(app)
    _kehu.__enter__()
    for ming, mima in (('admin', 'admin123'), ('tigong1', '123456')):
        bao = _kehu.post('/yonghu/denglu',
                         json={'yonghuming': ming, 'mima': mima}).json()
        _LINGPAI[ming] = bao['data']['token']


def tearDownModule():
    _kehu.__exit__(None, None, None)


def _tou(ming):
    return {'Authorization': 'Bearer ' + _LINGPAI[ming]}


class JiankongTest(unittest.TestCase):
    def test_metrics_wenben(self):
        xiangying = _kehu.get('/xitong/metrics')
        self.assertEqual(xiangying.status_code, 200)
        wenben = xiangying.text
        self.assertIn('pingtai_qingqiu_zongshu', wenben)
        self.assertIn('pingtai_yonghu_zongshu', wenben)
        self.assertIn('pingtai_renwu_zhuangtai', wenben)
        self.assertIn('pingtai_xunlian_bingfa', wenben)
        self.assertIn('# TYPE', wenben)

    def test_qingqiu_jishu_zengjia(self):
        qian = jiankong.jiankong.qingqiu_zongshu
        _kehu.get('/xitong/xinxi')
        self.assertGreater(jiankong.jiankong.qingqiu_zongshu, qian)

    def test_jilu_zhuangtai(self):
        jiankong.jiankong.jilu('GET', '/ceshi', 200)
        jiankong.jiankong.jilu('GET', '/ceshi', 500)
        self.assertGreaterEqual(jiankong.jiankong.cuowu_zongshu, 1)
        self.assertGreaterEqual(jiankong.jiankong.lujing_jishu.get('GET /ceshi', 0), 2)


class PeizhiZhongxinTest(unittest.TestCase):
    def test_guanliyuan_du_qu_moren(self):
        bao = _kehu.get('/xitong/peizhi', headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        jian = {x['jian'] for x in bao['data']}
        self.assertIn('xunlian.zuidabingfa', jian)
        self.assertIn('beifen.baoliu', jian)

    def test_feiguanliyuan_jujue(self):
        bao = _kehu.get('/xitong/peizhi', headers=_tou('tigong1'))
        self.assertEqual(bao.status_code, 403)
        self.assertEqual(bao.json()['code'], 4030)

    def test_gengxin_yu_jiaoyan(self):
        bao = _kehu.patch('/xitong/peizhi/beifen.baoliu',
                          headers=_tou('admin'), json={'zhi': '5'})
        self.assertEqual(bao.status_code, 200)
        self.assertEqual(bao.json()['data']['zhi'], '5')
        # 非整数
        cuo = _kehu.patch('/xitong/peizhi/beifen.baoliu',
                          headers=_tou('admin'), json={'zhi': 'abc'})
        self.assertEqual(cuo.status_code, 400)
        self.assertEqual(cuo.json()['code'], 4005)
        # 越界
        cuo = _kehu.patch('/xitong/peizhi/beifen.baoliu',
                          headers=_tou('admin'), json={'zhi': '999999'})
        self.assertEqual(cuo.status_code, 400)
        # 未知配置项
        cuo = _kehu.patch('/xitong/peizhi/bucunzai',
                          headers=_tou('admin'), json={'zhi': '1'})
        self.assertEqual(cuo.status_code, 400)
        self.assertEqual(cuo.json()['code'], 4005)


class DaochuDaoruTest(unittest.TestCase):
    def test_daochu(self):
        bao = _kehu.get('/guanli/yonghu/daochu',
                        headers=_tou('admin')).json()
        self.assertEqual(bao['code'], 0)
        self.assertIn('yonghuming', bao['data']['neirong'])
        self.assertIn('admin', bao['data']['neirong'])
        self.assertTrue(bao['data']['wenjian'].endswith('.csv'))

    def test_daochu_feiguanliyuan(self):
        bao = _kehu.get('/guanli/yonghu/daochu', headers=_tou('tigong1'))
        self.assertEqual(bao.status_code, 403)

    def test_daoru_chenggong_yu_shibai(self):
        a = 'dr_' + uuid.uuid4().hex[:6]
        b = 'dr_' + uuid.uuid4().hex[:6]
        neirong = (f'yonghuming,mima,youxiang,jiaose\n'
                   f'{a},abc12345,a@b.com,shiyongfang\n'
                   f'{b},abc12345,b@b.com,tigongfang\n'
                   f'admin,abc12345,c@b.com,shiyongfang\n'
                   f'bad,1,d@b.com,shiyongfang\n')
        bao = _kehu.post('/guanli/yonghu/daoru', headers=_tou('admin'),
                         json={'neirong': neirong}).json()
        self.assertEqual(bao['code'], 0)
        self.assertEqual(bao['data']['zongshu'], 4)
        self.assertEqual(bao['data']['chenggong'], 2)
        self.assertEqual(len(bao['data']['shibai']), 2)

    def test_daoru_kong_yu_chaoxian(self):
        bao = _kehu.post('/guanli/yonghu/daoru', headers=_tou('admin'),
                         json={'neirong': '\n\n'})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)
        hang = ['yonghuming,mima,youxiang,jiaose']
        for i in range(201):
            hang.append(f'u{i}_{uuid.uuid4().hex[:4]},abc12345,a@b.com,shiyongfang')
        bao = _kehu.post('/guanli/yonghu/daoru', headers=_tou('admin'),
                         json={'neirong': '\n'.join(hang)})
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

    def test_daoru_feiguanliyuan(self):
        bao = _kehu.post('/guanli/yonghu/daoru', headers=_tou('tigong1'),
                         json={'neirong': 'a,b,c,d'})
        self.assertEqual(bao.status_code, 403)


class JiankongYichangTest(unittest.TestCase):
    def test_shujuku_yichang_reng_you_yewu_zhibiao(self):
        from unittest import mock as mk
        with mk.patch('backend.jiankong.dao.chaxun_yi',
                      side_effect=RuntimeError('db down')):
            wenben = jiankong.jiankong.wenben()
        self.assertIn('pingtai_xunlian_bingfa', wenben)

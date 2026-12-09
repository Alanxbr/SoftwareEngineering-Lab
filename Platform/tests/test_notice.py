"""站内通知：发布、未读、已读、清理与训练事件触发。"""

import time
import unittest

from fastapi.testclient import TestClient

from main import app
from backend import dao, notice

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


def _yonghu(ming):
    return dao.yonghu_an_ming(ming)


class NoticeFuwuTest(unittest.TestCase):
    def test_fabu_liechu_weidu_yidu(self):
        u = _yonghu('shiyong2')
        dao.tongzhi_qingli(u['id'])
        notice.fabu(u['id'], '测试通知', '内容', 'info')
        lie = notice.liechu(u)
        self.assertEqual(lie['total'], 1)
        self.assertEqual(notice.weidu_shu(u)['weidu'], 1)
        tid = lie['items'][0]['id']
        jieguo = notice.biaoji_yidu(u, tid)
        self.assertEqual(jieguo['weidu'], 0)
        self.assertEqual(notice.weidu_shu(u)['weidu'], 0)

    def test_quanbu_yidu(self):
        u = _yonghu('shiyong2')
        dao.tongzhi_qingli(u['id'])
        for i in range(3):
            notice.fabu(u['id'], f'n{i}')
        jieguo = notice.biaoji_yidu(u)
        self.assertEqual(jieguo['gengxin'], 3)
        self.assertEqual(notice.weidu_shu(u)['weidu'], 0)

    def test_yidu_404(self):
        from backend.db import YewuCuowu
        with self.assertRaises(YewuCuowu) as e:
            notice.biaoji_yidu(_yonghu('shiyong2'), 999999)
        self.assertEqual(e.exception.cuowu_ma, 4040)

    def test_qingli(self):
        u = _yonghu('shiyong2')
        notice.fabu(u['id'], 'x')
        jieguo = notice.qingli(u)
        self.assertGreaterEqual(jieguo['shanchu'], 1)
        self.assertEqual(notice.liechu(u)['total'], 0)

    def test_zhi_weidu_shaixuan(self):
        u = _yonghu('shiyong2')
        dao.tongzhi_qingli(u['id'])
        notice.fabu(u['id'], 'a')
        notice.fabu(u['id'], 'b')
        notice.biaoji_yidu(u, notice.liechu(u)['items'][0]['id'])
        self.assertEqual(notice.liechu(u, zhi_weidu=True)['total'], 1)


class NoticeJiekouTest(unittest.TestCase):
    def test_jiekou_liucheng(self):
        u = _yonghu('shiyong1')
        dao.tongzhi_qingli(u['id'])
        bao = _kehu.get('/tongzhi/weidu', headers=_tou('shiyong1')).json()
        self.assertEqual(bao['data']['weidu'], 0)
        notice.fabu(u['id'], '接口通知')
        lie = _kehu.get('/tongzhi', headers=_tou('shiyong1')).json()
        self.assertGreaterEqual(lie['data']['total'], 1)
        tid = lie['data']['items'][0]['id']
        du = _kehu.patch(f'/tongzhi/{tid}/du', headers=_tou('shiyong1'))
        self.assertEqual(du.status_code, 200)
        quan = _kehu.post('/tongzhi/quanbu_du', headers=_tou('shiyong1'))
        self.assertEqual(quan.json()['code'], 0)
        shan = _kehu.delete('/tongzhi', headers=_tou('shiyong1'))
        self.assertEqual(shan.json()['code'], 0)

    def test_tongzhi_geli(self):
        u1 = _yonghu('shiyong1')
        u2 = _yonghu('shiyong2')
        dao.tongzhi_qingli(u1['id'])
        dao.tongzhi_qingli(u2['id'])
        notice.fabu(u1['id'], '只给一号')
        self.assertEqual(notice.liechu(u2)['total'], 0)
        self.assertEqual(notice.liechu(u1)['total'], 1)


class XunlianTongzhiTest(unittest.TestCase):
    def test_xunlian_wancheng_zidong_tongzhi(self):
        u = _yonghu('shiyong1')
        dao.tongzhi_qingli(u['id'])
        shujuji = []
        for xiang in dao.shujuji_liechu(None, True, 1, 100)['items']:
            if xiang['mingcheng'] in ('医疗影像特征集', '金融风控特征集'):
                shujuji.append(xiang['id'])
                if len(shujuji) == 2:
                    break
        bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
            'mingcheng': '通知联动任务', 'lunshu': 1, 'piliang_daxiao': 16,
            'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
            'yusuan_shangxian': 2.0, 'yunxing_moshi': 'moni',
            'canjia': [{'shujuji_id': x} for x in shujuji]}).json()
        rid = bao['data']['id']
        _kehu.post(f'/xunlian/{rid}/qidong', headers=_tou('shiyong1'))
        renwu = dao.renwu_an_id(rid)
        for _ in range(100):
            if renwu['zhuangtai'] in ('yiwancheng', 'yichang'):
                break
            time.sleep(0.1)
            renwu = dao.renwu_an_id(rid)
        # 后台线程写通知比状态迁移略晚，轮询等待一下
        you = False
        for _ in range(30):
            lie = notice.liechu(u)
            if any('训练完成' in x['biaoti'] for x in lie['items']):
                you = True
                break
            time.sleep(0.1)
        self.assertTrue(you)

"""任务队列与调度：排队、权限、取消、超时、重试与断点续训。"""

import time
import unittest

from fastapi.testclient import TestClient

from main import app
from backend import dao, db
from backend.db import YewuCuowu
from backend.federated import xietiao
from backend.scheduler import diaoduqi, duilie_fuwu
from backend.schemas import PaiduiRuku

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


def _yonghu(ming):
    return dao.yonghu_an_ming(ming)


def _shujuji(mingcheng):
    for xiang in dao.shujuji_liechu(None, True, 1, 100)['items']:
        if xiang['mingcheng'] == mingcheng:
            return xiang['id']
    raise AssertionError(mingcheng)


def _jian_renwu(ming, lunshu=2, shangxian=2.0):
    bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
        'mingcheng': ming, 'lunshu': lunshu, 'piliang_daxiao': 16,
        'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
        'yusuan_shangxian': shangxian, 'yunxing_moshi': 'moni',
        'canjia': [{'shujuji_id': _shujuji('医疗影像特征集')},
                   {'shujuji_id': _shujuji('金融风控特征集')}]}).json()
    assert bao['code'] == 0, bao
    return bao['data']['id']


def _deng(rid, mubiao, huan=100):
    renwu = dao.renwu_an_id(rid)
    for _ in range(huan):
        if renwu['zhuangtai'] in mubiao:
            return renwu
        time.sleep(0.1)
        renwu = dao.renwu_an_id(rid)
    return renwu


class PaiduiFuwuTest(unittest.TestCase):
    def tearDown(self):
        # 清掉测试队列，避免影响其他用例
        for x in dao.duilie_liechu():
            dao.duilie_shanchu(x['renwu_id'])

    def test_paidui_moren_qishi_yi(self):
        rid = _jian_renwu('排队默认任务')
        hang = duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        self.assertEqual(hang['zhuangtai'], 'dengdai')
        self.assertEqual(hang['qishi_lunci'], 1)
        self.assertEqual(hang['youxian'], 5)

    def test_yichang_renwu_zidong_jiexu(self):
        rid = _jian_renwu('异常续训任务')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, 'a.json', 2)
        dao.renwu_gengxin_zhuangtai(rid, 'yichang', '中断')
        hang = duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        self.assertEqual(hang['qishi_lunci'], 2)

    def test_zhi_ding_qishi_lunci(self):
        rid = _jian_renwu('指定起始任务')
        hang = duilie_fuwu.paidui(_yonghu('shiyong1'), rid,
                                  PaiduiRuku(qishi_lunci=2))
        self.assertEqual(hang['qishi_lunci'], 2)
        # 超过总轮数时被截断
        hang = duilie_fuwu.paidui(_yonghu('shiyong1'), rid,
                                  PaiduiRuku(qishi_lunci=99))
        self.assertEqual(hang['qishi_lunci'], 2)

    def test_feichuangjianzhe_jujue(self):
        rid = _jian_renwu('排队越权任务')
        with self.assertRaises(YewuCuowu) as e:
            duilie_fuwu.paidui(_yonghu('shiyong2'), rid, PaiduiRuku())
        self.assertEqual(e.exception.cuowu_ma, 4030)
        self.assertEqual(
            _kehu.post(f'/xunlian/{rid}/paidui', headers=_tou('tigong1'),
                       json={}).status_code, 403)

    def test_zhuangtai_buhefa(self):
        rid = _jian_renwu('排队状态任务')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        with self.assertRaises(YewuCuowu) as e:
            duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        self.assertEqual(e.exception.cuowu_ma, 4004)

    def test_quxiao_paidui(self):
        rid = _jian_renwu('取消排队任务')
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        jieguo = duilie_fuwu.quxiao_paidui(_yonghu('shiyong1'), rid)
        self.assertEqual(jieguo['zhuangtai'], 'quxiao')
        with self.assertRaises(YewuCuowu) as e:
            duilie_fuwu.quxiao_paidui(_yonghu('shiyong1'), rid)
        self.assertEqual(e.exception.cuowu_ma, 4004)

    def test_quxiao_bucunzai(self):
        with self.assertRaises(YewuCuowu) as e:
            duilie_fuwu.quxiao_paidui(_yonghu('admin'), 999999)
        self.assertEqual(e.exception.cuowu_ma, 4040)

    def test_liechu_quanxian(self):
        rid = _jian_renwu('排队列表任务')
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        ziji = duilie_fuwu.duilie_liechu(_yonghu('shiyong1'))
        self.assertIn(rid, [x['renwu_id'] for x in ziji])
        bieren = duilie_fuwu.duilie_liechu(_yonghu('shiyong2'))
        self.assertNotIn(rid, [x['renwu_id'] for x in bieren])
        guanli = duilie_fuwu.duilie_liechu(_yonghu('admin'))
        self.assertIn(rid, [x['renwu_id'] for x in guanli])

    def test_luyou_liechu_yu_canshu(self):
        rid = _jian_renwu('排队路由任务')
        bao = _kehu.post(f'/xunlian/{rid}/paidui', headers=_tou('shiyong1'),
                         json={'youxian': 8})
        self.assertEqual(bao.json()['data']['youxian'], 8)
        lie = _kehu.get('/xunlian/duilie', headers=_tou('shiyong1')).json()
        self.assertIn(rid, [x['renwu_id'] for x in lie['data']])
        shan = _kehu.delete(f'/xunlian/duilie/{rid}',
                            headers=_tou('shiyong1'))
        self.assertEqual(shan.json()['data']['zhuangtai'], 'quxiao')


class DiaoduQiTest(unittest.TestCase):
    def tearDown(self):
        for x in dao.duilie_liechu():
            dao.duilie_shanchu(x['renwu_id'])
        for _ in range(50):
            if xietiao.bingfa_shu() == 0:
                break
            time.sleep(0.1)

    def test_paichu_qidong_yu_huishou(self):
        rid = _jian_renwu('调度启动任务', lunshu=2)
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        jieguo = diaoduqi.paichu()
        self.assertGreaterEqual(jieguo['qidong'], 1)
        self.assertEqual(dao.duilie_an_renwu(rid)['zhuangtai'], 'yunxing')
        renwu = _deng(rid, ('yiwancheng', 'yichang'), 200)
        self.assertEqual(renwu['zhuangtai'], 'yiwancheng')
        for _ in range(50):
            if xietiao.bingfa_shu() == 0:
                break
            time.sleep(0.1)
        diaoduqi.paichu()
        self.assertEqual(dao.duilie_an_renwu(rid)['zhuangtai'], 'wancheng')

    def test_chaoshi_biaozhi_yichang(self):
        rid = _jian_renwu('调度超时任务')
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        dao.duilie_biaoji(rid, 'yunxing', qishi_lunci=1)
        db.zhixing("UPDATE diaodu_duilie SET qidong_shijian = "
                   "'2000-01-01 00:00:00', chaoshi_miao = 60 WHERE renwu_id = ?",
                   (rid,))
        diaoduqi.paichu()
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yichang')
        self.assertEqual(dao.duilie_an_renwu(rid)['zhuangtai'], 'shibai')

    def test_shibai_chongshi_jiexu(self):
        rid = _jian_renwu('调度重试任务', lunshu=3)
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, 'a.json', 2)
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        dao.renwu_gengxin_zhuangtai(rid, 'yichang', '第一轮中断')
        dao.duilie_biaoji(rid, 'yunxing', qishi_lunci=1)
        diaoduqi.paichu()
        hang = dao.duilie_an_renwu(rid)
        # 重试记录已写好；同一轮调度可能立即再次启动，所以状态允许两种
        self.assertIn(hang['zhuangtai'], ('dengdai', 'yunxing'))
        self.assertEqual(hang['changshi'], 1)
        self.assertEqual(hang['qishi_lunci'], 2)

    def test_chongshi_daozhi_shibai(self):
        rid = _jian_renwu('调度放弃任务', lunshu=2)
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid,
                           PaiduiRuku(zuida_changshi=0))
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        dao.renwu_gengxin_zhuangtai(rid, 'yichang', '失败')
        dao.duilie_biaoji(rid, 'yunxing', qishi_lunci=1)
        diaoduqi.paichu()
        self.assertEqual(dao.duilie_an_renwu(rid)['zhuangtai'], 'shibai')

    def test_yiquxiao_renwu_huishou(self):
        rid = _jian_renwu('调度取消任务')
        duilie_fuwu.paidui(_yonghu('shiyong1'), rid, PaiduiRuku())
        dao.renwu_gengxin_zhuangtai(rid, 'yiquxiao', '管理员取消')
        dao.duilie_biaoji(rid, 'yunxing', qishi_lunci=1)
        diaoduqi.paichu()
        self.assertEqual(dao.duilie_an_renwu(rid)['zhuangtai'], 'quxiao')


class DuanDianXunlianTest(unittest.TestCase):
    def test_cong_zhi_ding_lunci_jixu(self):
        rid = _jian_renwu('断点续训任务', lunshu=2)
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        lujing = xietiao._baocun_canshu(rid, 1, [0.1] * 178)
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, lujing, 2)
        dao.charu_yusuan(rid, 1, 0.5, 0.5)
        xietiao._yunxing(rid, 2)
        lunci = dao.lunci_liechu(rid)
        self.assertEqual([x['lunci_hao'] for x in lunci], [1, 2])
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yiwancheng')
        self.assertAlmostEqual(dao.yusuan_leiji(rid), 1.0)

"""实时推送与新增接口：事件总线、SSE、模型清单、数据管道。"""

import queue
import tempfile
import unittest
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from main import app
from backend import dao
from backend.realtime.shijian import ShijianZongxian, zongxian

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
    assert bao['code'] == 0, bao
    return bao['data']['id']


class ZongxianTest(unittest.TestCase):
    def setUp(self):
        self.zx = ShijianZongxian(huancun_changdu=5)

    def test_dingyue_fabu_quxiao(self):
        sid, q = self.zx.dingyue(1)
        self.assertEqual(self.zx.dingyue_shu(1), 1)
        self.zx.fabu(1, 'lunci', {'n': 1})
        xiaoxi = q.get_nowait()
        self.assertEqual(xiaoxi['leixing'], 'lunci')
        self.assertEqual(xiaoxi['shuju']['n'], 1)
        self.zx.quxiao(sid)
        self.assertEqual(self.zx.dingyue_shu(1), 0)

    def test_renwu_zhijian_geli(self):
        _, q1 = self.zx.dingyue(1)
        _, q2 = self.zx.dingyue(2)
        self.zx.fabu(1, 'lunci')
        self.assertEqual(q1.qsize(), 1)
        self.assertEqual(q2.qsize(), 0)

    def test_lishi_huancun_you_shangxian(self):
        for i in range(8):
            self.zx.fabu(1, 'lunci', {'n': i})
        lishi = self.zx.lishi(1)
        self.assertEqual(len(lishi), 5)
        self.assertEqual(lishi[-1]['shuju']['n'], 7)

    def test_man_duilie_diuqi_bu_zuse(self):
        _, q = self.zx.dingyue(1)
        for i in range(1100):
            self.zx.fabu(1, 'lunci', {'n': i})
        self.assertEqual(q.qsize(), 1000)

    def test_qingkong(self):
        self.zx.dingyue(1)
        self.zx.fabu(1, 'lunci')
        self.zx.qingkong()
        self.assertEqual(self.zx.dingyue_shu(), 0)
        self.assertEqual(self.zx.lishi(1), [])


class LiushiLuyouTest(unittest.TestCase):
    def test_quanju_zongxian_ke_dingyue(self):
        sid, q = zongxian.dingyue(999999)
        try:
            zongxian.fabu(999999, 'ceshi', {'ok': True})
            self.assertEqual(q.get_nowait()['shuju']['ok'], True)
        finally:
            zongxian.quxiao(sid)

    def test_queyi_token(self):
        # 全局校验异常处理器把 422 统一改成 400/4005
        xiangying = _kehu.get('/xunlian/1/liushi')
        self.assertEqual(xiangying.status_code, 400)
        self.assertEqual(xiangying.json()['code'], 4005)

    def test_wuxiao_token(self):
        xiangying = _kehu.get('/xunlian/1/liushi',
                              params={'token': 'abc.def.ghi'})
        self.assertEqual(xiangying.status_code, 401)

    def test_feicanshi_yuequan(self):
        rid = _jian_renwu('推送越权任务')
        try:
            xiangying = _kehu.get(
                f'/xunlian/{rid}/liushi',
                params={'token': _LINGPAI['shiyong2']})
            self.assertEqual(xiangying.status_code, 403)
            self.assertEqual(xiangying.json()['code'], 4030)
        finally:
            _kehu.patch(f'/guanli/renwu/{rid}', headers=_tou('admin'),
                        json={'zhuangtai': 'yiquxiao'})

    def test_lishi_shijian_huifang(self):
        rid = _jian_renwu('推送历史任务')
        try:
            zongxian.fabu(rid, 'lunci', {'lunci': 1, 'sunshi': 0.5})
            with _kehu.stream('GET', f'/xunlian/{rid}/liushi',
                              params={'token': _LINGPAI['shiyong1']}) as r:
                self.assertEqual(r.status_code, 200)
                hang = next(r.iter_lines())
            self.assertIn('lunci', hang)
            self.assertIn('sunshi', hang)
        finally:
            _kehu.patch(f'/guanli/renwu/{rid}', headers=_tou('admin'),
                        json={'zhuangtai': 'yiquxiao'})


class XinJiekouTest(unittest.TestCase):
    def test_moxing_liebiao(self):
        bao = _kehu.get('/shuju/moxing').json()
        self.assertEqual(bao['code'], 0)
        zhi = {x['zhi'] for x in bao['data']}
        self.assertIn('mlp_8_16_2', zhi)
        self.assertIn('cnn_1d', zhi)
        self.assertIn('juece_shu', zhi)

    def test_guandao_zhengchang(self):
        f = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False,
                                        encoding='utf-8', newline='')
        f.write('a,b,label\n1,2,0\n3,4,1\n5,6,0\n')
        f.close()
        try:
            bao = _kehu.post('/shuju/pipeline', headers=_tou('tigong1'), json={
                'lujing': f.name, 'geshi': 'csv',
                'biaozhunhua': 'zscore', 'quchong': True}).json()
        finally:
            Path(f.name).unlink()
        self.assertEqual(bao['code'], 0)
        self.assertNotIn('X', bao['data'])
        self.assertNotIn('y', bao['data'])
        self.assertIn('zhiliang', bao['data'])
        self.assertIn('pingfen', bao['data'])
        self.assertGreater(bao['data']['qingxi']['yangben_hou'], 0)

    def test_guandao_quanxian(self):
        bao = _kehu.post('/shuju/pipeline', headers=_tou('shiyong1'), json={
            'lujing': 'x.csv', 'geshi': 'csv'})
        self.assertEqual(bao.status_code, 403)
        self.assertEqual(bao.json()['code'], 4030)

    def test_guandao_wenjian_bucunzai(self):
        bao = _kehu.post('/shuju/pipeline', headers=_tou('tigong1'), json={
            'lujing': 'D:/no/such/file.csv', 'geshi': 'csv'})
        self.assertEqual(bao.status_code, 404)
        self.assertEqual(bao.json()['code'], 4040)

    def test_guandao_geshi_cuowu(self):
        f = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False,
                                        encoding='utf-8', newline='')
        f.write('a,b\n')
        f.close()
        try:
            bao = _kehu.post('/shuju/pipeline', headers=_tou('tigong1'), json={
                'lujing': f.name, 'geshi': 'csv'})
        finally:
            Path(f.name).unlink()
        self.assertEqual(bao.status_code, 400)
        self.assertEqual(bao.json()['code'], 4005)

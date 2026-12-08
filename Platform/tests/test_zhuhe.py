"""全链路组合测试：路由、服务、DAO 串起来后的跨模块行为。

单个模块测试通过，不代表拼起来还能工作：权限链、状态机、后台线程、
预算记账在组合点最容易出问题，这里专门盯这些接缝。
"""

import time
import unittest
import uuid
from unittest import mock

from fastapi.testclient import TestClient

from main import app
from backend import dao, deps, security
from backend.db import YewuCuowu
from backend.services import xitong_fuwu

_kehu = None
_LINGPAI = {}


def setUpModule():
    global _kehu
    _kehu = TestClient(app)
    _kehu.__enter__()
    for ming, mima in (('admin', 'admin123'), ('tigong1', '123456'),
                       ('tigong2', '123456'), ('tigong3', '123456'),
                       ('shiyong1', '123456'), ('shiyong2', '123456')):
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


def _jian_renwu(ming, lunshu=2, moshi='moni', shangxian=2.0,
                jia=('医疗影像特征集', '金融风控特征集')):
    bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
        'mingcheng': ming, 'moxing_leixing': 'mlp_8_16_2', 'lunshu': lunshu,
        'piliang_daxiao': 16, 'xuexilv': 0.05, 'yinsipi': 0.5,
        'jiancai_yuzhi': 1.0, 'yusuan_shangxian': shangxian,
        'yunxing_moshi': moshi,
        'canjia': [{'shujuji_id': _shujuji(x)} for x in jia],
    }).json()
    assert bao['code'] == 0, bao
    return bao['data']['id']


def _deng_zhuangtai(renwu_id, mubiao, huan=100):
    renwu = dao.renwu_an_id(renwu_id)
    for _ in range(huan):
        if renwu['zhuangtai'] in mubiao:
            return renwu
        time.sleep(0.1)
        renwu = dao.renwu_an_id(renwu_id)
    return renwu


class GuanliLianluTest(unittest.TestCase):
    """系统管理接口的完整链路。"""

    def test_yonghu_liechu_yu_zhuangtai_gengxin(self):
        liebiao = _kehu.get('/guanli/yonghu', headers=_tou('admin')).json()
        self.assertEqual(liebiao['code'], 0)
        items = liebiao['data']['items']
        self.assertTrue(items)
        self.assertTrue(all('mima_hash' not in x for x in items))
        t3 = _yonghu('tigong3')
        gai = _kehu.patch(f"/guanli/yonghu/{t3['id']}", headers=_tou('admin'),
                          json={'zhuangtai': 'tingyong'})
        self.assertEqual(gai.status_code, 200)
        try:
            self.assertEqual(
                _kehu.get('/yonghu/wo', headers=_tou('tigong3')).status_code, 403)
        finally:
            _kehu.patch(f"/guanli/yonghu/{t3['id']}", headers=_tou('admin'),
                        json={'zhuangtai': 'zhengchang'})
        admin_id = _yonghu('admin')['id']
        self.assertEqual(
            _kehu.patch(f'/guanli/yonghu/{admin_id}', headers=_tou('admin'),
                        json={'zhuangtai': 'tingyong'}).status_code, 403)
        self.assertEqual(
            _kehu.patch('/guanli/yonghu/999999', headers=_tou('admin'),
                        json={'zhuangtai': 'tingyong'}).status_code, 404)

    def test_renwu_liechu_xiangqing_yu_guanli_gengxin(self):
        yiwancheng = _kehu.get('/guanli/renwu', headers=_tou('admin'),
                               params={'zhuangtai': 'yiwancheng'}).json()
        self.assertTrue(all(x['zhuangtai'] == 'yiwancheng'
                            for x in yiwancheng['data']['items']))
        xiangqing = _kehu.get('/guanli/renwu/1', headers=_tou('admin')).json()
        self.assertIn('canjiafang', xiangqing['data'])
        self.assertIn('lunci_jilu', xiangqing['data'])
        self.assertEqual(
            _kehu.get('/guanli/renwu/999999', headers=_tou('admin')).status_code, 404)
        rid = _jian_renwu('管理取消组合任务')
        qx = _kehu.patch(f'/guanli/renwu/{rid}', headers=_tou('admin'),
                         json={'zhuangtai': 'yiquxiao', 'yuanyin': '组合测试取消'})
        self.assertEqual(qx.json()['data']['zhuangtai'], 'yiquxiao')
        self.assertTrue(all(x['zhuangtai'] == 'diaoxian'
                            for x in dao.canjiafang_an_renwu(rid)))
        rid2 = _jian_renwu('管理标记异常组合任务')
        yc = _kehu.patch(f'/guanli/renwu/{rid2}', headers=_tou('admin'),
                         json={'zhuangtai': 'yichang', 'yuanyin': '组合测试异常'})
        self.assertEqual(yc.json()['data']['zhuangtai'], 'yichang')

    def test_xunlian_liechu_quanxian(self):
        bao = _kehu.get('/xunlian', headers=_tou('shiyong1')).json()
        self.assertEqual(bao['code'], 0)
        self.assertIn('items', bao['data'])
        self.assertTrue(all(x['chuangjianzhe_ming']
                            for x in bao['data']['items']))

    def test_beifen_quanliucheng_yu_rizhi_liandong(self):
        xin = _kehu.post('/guanli/beifen', headers=_tou('admin')).json()
        self.assertEqual(xin['code'], 0)
        ming = xin['data']['wenjian']
        lie = _kehu.get('/guanli/beifen', headers=_tou('admin')).json()
        self.assertIn(ming, [x['wenjian'] for x in lie['data']])
        xiazai = _kehu.get(f'/guanli/beifen/{ming}', headers=_tou('admin'))
        self.assertEqual(xiazai.status_code, 200)
        self.assertTrue(xiazai.content.startswith(b'SQLite'))
        self.assertEqual(
            _kehu.get('/guanli/beifen/wu.db', headers=_tou('admin')).status_code, 404)
        rizhi = _kehu.get('/guanli/rizhi', headers=_tou('admin'),
                          params={'leixing': '创建备份'}).json()
        self.assertGreaterEqual(rizhi['data']['total'], 1)

    def test_shuju_jiaoyan_lujing(self):
        tong = _kehu.post('/shuju/jiaoyan', headers=_tou('tigong1'), json={
            'ziduan': [f'f{i}' for i in range(8)] + ['label'],
            'yangben_shu': 100, 'geshi': 'csv'}).json()
        self.assertTrue(tong['data']['tongguo'])
        bu = _kehu.post('/shuju/jiaoyan', headers=_tou('tigong1'), json={
            'ziduan': [], 'yangben_shu': 100, 'geshi': 'csv'}).json()
        self.assertFalse(bu['data']['tongguo'])

    def test_shuju_xiangqing_yu_zhuangtai(self):
        ming = '组合测试数据集_' + uuid.uuid4().hex[:6]
        deng = _kehu.post('/shuju', headers=_tou('tigong1'), json={
            'mingcheng': ming, 'geshi': 'csv', 'daxiao': 1024,
            'yangben_shu': 100,
            'ziduan': [f'f{i}' for i in range(8)] + ['label']}).json()
        sid = deng['data']['id']
        self.assertEqual(
            _kehu.get(f'/shuju/{sid}', headers=_tou('shiyong1')).status_code, 200)
        self.assertEqual(
            _kehu.get('/shuju/999999', headers=_tou('shiyong1')).status_code, 404)
        ting = _kehu.patch(f'/shuju/{sid}/zhuangtai', headers=_tou('tigong1'),
                           json={'zhuangtai': 'yitingyong'})
        self.assertEqual(ting.json()['data']['zhuangtai'], 'yitingyong')
        self.assertEqual(
            _kehu.patch(f'/shuju/{sid}/zhuangtai', headers=_tou('tigong2'),
                        json={'zhuangtai': 'yijiaoyan'}).status_code, 403)
        kai = _kehu.patch(f'/shuju/{sid}/zhuangtai', headers=_tou('tigong1'),
                          json={'zhuangtai': 'yijiaoyan'})
        self.assertEqual(kai.json()['data']['zhuangtai'], 'yijiaoyan')

    def test_xunlian_quxian_yinsi_yu_quanxian(self):
        rid = _jian_renwu('曲线预算组合任务')
        try:
            qu = _kehu.get(f'/xunlian/{rid}/quxian',
                           headers=_tou('shiyong1')).json()
            self.assertEqual(qu['data']['rounds'], [])
            self.assertIsNone(qu['data']['zuiyou'])
            ys = _kehu.get(f'/xunlian/{rid}/yinsi',
                           headers=_tou('shiyong1')).json()
            self.assertEqual(ys['data']['leiji_eps'], 0.0)
            self.assertEqual(
                _kehu.get(f'/xunlian/{rid}', headers=_tou('shiyong2')).status_code, 403)
            self.assertEqual(
                _kehu.post(f'/xunlian/{rid}/qidong',
                           headers=_tou('shiyong2')).status_code, 403)
            self.assertEqual(
                _kehu.get('/xunlian/999999', headers=_tou('shiyong1')).status_code, 404)
        finally:
            _kehu.patch(f'/guanli/renwu/{rid}', headers=_tou('admin'),
                        json={'zhuangtai': 'yiquxiao'})

    def test_kehuduan_lujing(self):
        lie = _kehu.get('/kehuduan/renwu', headers=_tou('tigong1')).json()
        self.assertTrue(lie['data'])
        rid = lie['data'][0]['id']
        zt = _kehu.get(f'/kehuduan/renwu/{rid}', headers=_tou('tigong1')).json()
        self.assertEqual(zt['data']['canshu_weidu'], 178)
        self.assertEqual(
            _kehu.get(f'/kehuduan/renwu/{rid}', headers=_tou('shiyong2')).status_code,
            403)
        self.assertEqual(
            _kehu.get('/kehuduan/renwu/999999',
                      headers=_tou('tigong1')).status_code, 404)

    def test_kehuduan_tijiao_lujing(self):
        rid = _jian_renwu('参与方提交组合任务', lunshu=1, moshi='zhenshi')
        with mock.patch('backend.federated.xietiao.FEDENG_CHAOSHI', 0.5):
            qd = _kehu.post(f'/xunlian/{rid}/qidong',
                            headers=_tou('shiyong1')).json()
            self.assertEqual(qd['code'], 0)
            for _ in range(50):
                if int(dao.renwu_an_id(rid)['dangqian_lunci']) >= 1:
                    break
                time.sleep(0.1)
            tijiao = _kehu.post(f'/kehuduan/renwu/{rid}/tijiao',
                                headers=_tou('tigong1'),
                                json={'lunci_hao': 1, 'gengxin': [0.01] * 178,
                                      'yangben_shu': 100})
            self.assertEqual(tijiao.json()['data']['zhuangtai'], 'yijieshou')
        _deng_zhuangtai(rid, ('yichang', 'yiwancheng'), 120)

    def test_zonglan_sanzhong_juese_yu_xitong_xinxi(self):
        for ming in ('admin', 'tigong1', 'shiyong1'):
            bao = _kehu.get('/zonglan', headers=_tou(ming)).json()
            self.assertEqual(bao['code'], 0)
        xinxi = _kehu.get('/xitong/xinxi').json()
        self.assertEqual(xinxi['data']['mingcheng'], '隐私计算数据共享平台')
        self.assertEqual(xinxi['data']['moxing']['canshu_weidu'], 178)

    def test_zhuce_yu_wo_bing_touguo_zhuanfa_ip(self):
        ming = 'zhuce_' + uuid.uuid4().hex[:8]
        bao = _kehu.post('/yonghu/zhuce',
                         headers={'X-Forwarded-For': '10.1.1.1, 10.2.2.2'},
                         json={'yonghuming': ming, 'mima': 'abc12345',
                               'youxiang': 'a@b.com', 'jiaose': 'shiyongfang'})
        self.assertEqual(bao.status_code, 200)
        rizhi = dao.rizhi_liechu(leixing='用户注册', yonghuming=ming, meiye=5)
        self.assertEqual(rizhi['items'][0]['kehu_ip'], '10.1.1.1')
        chong = _kehu.post('/yonghu/zhuce', json={
            'yonghuming': ming, 'mima': 'abc12345',
            'youxiang': 'a@b.com', 'jiaose': 'shiyongfang'})
        self.assertEqual(chong.status_code, 409)
        self.assertEqual(chong.json()['code'], 4006)
        ruo = _kehu.post('/yonghu/zhuce', json={
            'yonghuming': 'ruo_' + uuid.uuid4().hex[:6], 'mima': '123',
            'youxiang': 'a@b.com', 'jiaose': 'shiyongfang'})
        self.assertEqual(ruo.status_code, 400)
        self.assertEqual(ruo.json()['code'], 4005)
        dl = _kehu.post('/yonghu/denglu',
                        json={'yonghuming': ming, 'mima': 'abc12345'}).json()
        wo = _kehu.get('/yonghu/wo',
                       headers={'Authorization': 'Bearer ' + dl['data']['token']})
        self.assertEqual(wo.status_code, 200)
        self.assertNotIn('mima_hash', wo.json()['data'])

    def test_yonghu_liechu_yu_zhuangtai_lujing(self):
        lie = _kehu.get('/yonghu', headers=_tou('admin')).json()
        self.assertGreaterEqual(lie['data']['total'], 6)
        self.assertEqual(
            _kehu.get('/yonghu', headers=_tou('tigong1')).status_code, 403)
        t2 = _yonghu('tigong2')
        gai = _kehu.patch(f"/yonghu/{t2['id']}/zhuangtai",
                          headers=_tou('admin'), json={'zhuangtai': 'tingyong'})
        self.assertEqual(gai.json()['data']['zhuangtai'], 'tingyong')
        _kehu.patch(f"/yonghu/{t2['id']}/zhuangtai",
                    headers=_tou('admin'), json={'zhuangtai': 'zhengchang'})


class KuaMokuaiZuheTest(unittest.TestCase):
    """模块组合后的接缝：账号、数据集、训练任务、后台线程互相影响。"""

    def test_tingyong_tigongfang_hou_jian_renwu_bei_ju(self):
        t3 = _yonghu('tigong3')
        _kehu.patch(f"/guanli/yonghu/{t3['id']}", headers=_tou('admin'),
                    json={'zhuangtai': 'tingyong'})
        try:
            sid = _shujuji('制造质检特征集')
            bao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
                'mingcheng': '停用提供方组合任务', 'lunshu': 2,
                'piliang_daxiao': 16, 'xuexilv': 0.05, 'yinsipi': 0.5,
                'jiancai_yuzhi': 1.0, 'yusuan_shangxian': 2.0,
                'yunxing_moshi': 'moni',
                'canjia': [{'shujuji_id': sid}]})
            self.assertEqual(bao.status_code, 400)
            self.assertEqual(bao.json()['code'], 4003)
            self.assertIn('停用', bao.json()['message'])
        finally:
            _kehu.patch(f"/guanli/yonghu/{t3['id']}", headers=_tou('admin'),
                        json={'zhuangtai': 'zhengchang'})
        hao = _kehu.post('/xunlian', headers=_tou('shiyong1'), json={
            'mingcheng': '恢复后组合任务', 'lunshu': 1,
            'piliang_daxiao': 16, 'xuexilv': 0.05, 'yinsipi': 0.5,
            'jiancai_yuzhi': 1.0, 'yusuan_shangxian': 1.0,
            'yunxing_moshi': 'moni',
            'canjia': [{'shujuji_id': sid}]}).json()
        self.assertEqual(hao['code'], 0)
        _kehu.patch(f"/guanli/renwu/{hao['data']['id']}", headers=_tou('admin'),
                    json={'zhuangtai': 'yiquxiao'})

    def test_xunlian_quanliucheng_yusuan_quxian(self):
        rid = _jian_renwu('全流程组合任务', lunshu=2, shangxian=2.0)
        self.assertEqual(_kehu.post(f'/xunlian/{rid}/qidong',
                                    headers=_tou('shiyong1')).json()['code'], 0)
        renwu = _deng_zhuangtai(rid, ('yiwancheng', 'yichang'), 200)
        self.assertEqual(renwu['zhuangtai'], 'yiwancheng')
        qu = _kehu.get(f'/xunlian/{rid}/quxian',
                       headers=_tou('shiyong1')).json()
        self.assertEqual(len(qu['data']['rounds']), 2)
        self.assertIn(qu['data']['zuiyou']['lunci'], (1, 2))
        ys = _kehu.get(f'/xunlian/{rid}/yinsi',
                       headers=_tou('shiyong1')).json()
        self.assertAlmostEqual(ys['data']['leiji_eps'], 1.0, places=6)
        self.assertEqual(len(ys['data']['jilu']), 2)
        xq = _kehu.get(f'/xunlian/{rid}', headers=_tou('shiyong1')).json()
        self.assertAlmostEqual(xq['data']['jindu'], 1.0)
        self.assertTrue(all(x['zhuangtai'] == 'yiwancheng'
                            for x in xq['data']['canjiafang']))

    def test_qidong_hou_liji_quxiao_bubei_houtai_fugai(self):
        from backend.federated import xietiao
        rid = _jian_renwu('取消竞态组合任务', lunshu=20, shangxian=10.0)
        self.assertEqual(_kehu.post(f'/xunlian/{rid}/qidong',
                                    headers=_tou('shiyong1')).json()['code'], 0)
        _kehu.patch(f'/guanli/renwu/{rid}', headers=_tou('admin'),
                    json={'zhuangtai': 'yiquxiao', 'yuanyin': '竞态测试'})
        time.sleep(1.0)
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yiquxiao')
        for _ in range(100):
            if xietiao.bingfa_shu() == 0:
                break
            time.sleep(0.1)

    def test_shujuji_xunlianzhong_buneng_tingyong(self):
        from backend.services import shuju_fuwu
        rid = _jian_renwu('数据集互斥组合任务')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        sid = dao.canjiafang_an_renwu(rid)[0]['shujuji_id']
        try:
            with self.assertRaises(YewuCuowu) as qingjing:
                shuju_fuwu.gengxin_zhuangtai(
                    _yonghu('tigong1'), sid, 'yitingyong')
            self.assertEqual(qingjing.exception.cuowu_ma, 4004)
        finally:
            dao.renwu_gengxin_zhuangtai(rid, 'yiquxiao', '清理')


class _FakeQingqiu:
    def __init__(self, tou=None, host='1.2.3.4'):
        self.headers = tou or {}
        self.client = (type('Kehu', (), {'host': host})()
                       if host is not None else None)


class YilaiTest(unittest.TestCase):
    """deps 依赖函数的分支。"""

    def test_kehu_ip_zhuanfa_yu_zhijie(self):
        self.assertEqual(
            deps.kehu_ip(_FakeQingqiu({'x-forwarded-for': ' 8.8.8.8 , 9.9.9.9'})),
            '8.8.8.8')
        self.assertEqual(deps.kehu_ip(_FakeQingqiu()), '1.2.3.4')
        self.assertEqual(deps.kehu_ip(_FakeQingqiu(host=None)), '')

    def test_dangqian_yonghu_fenzhi(self):
        with self.assertRaises(YewuCuowu) as e:
            deps.dangqian_yonghu(None)
        self.assertEqual(e.exception.cuowu_ma, 4010)
        with self.assertRaises(YewuCuowu) as e:
            deps.dangqian_yonghu('Basic xyz')
        self.assertEqual(e.exception.cuowu_ma, 4010)
        with self.assertRaises(YewuCuowu) as e:
            deps.dangqian_yonghu('Bearer abc.def.ghi')
        self.assertEqual(e.exception.cuowu_ma, 4010)
        meiyou = security.chuangjian_token(
            {'id': 999999, 'yonghuming': 'ghost', 'jiaose': 'shiyongfang'})
        with self.assertRaises(YewuCuowu) as e:
            deps.dangqian_yonghu('Bearer ' + meiyou)
        self.assertEqual(e.exception.xiaoxi, '用户不存在')
        t3 = _yonghu('tigong3')
        dao.yonghu_gengxin_zhuangtai(t3['id'], 'tingyong')
        try:
            token = security.chuangjian_token(dict(t3))
            with self.assertRaises(YewuCuowu) as e:
                deps.dangqian_yonghu('Bearer ' + token)
            self.assertEqual(e.exception.http_zhuangtai, 403)
        finally:
            dao.yonghu_gengxin_zhuangtai(t3['id'], 'zhengchang')

    def test_yaoqiu_jiaose(self):
        jia = deps.yaoqiu_jiaose('tigongfang')
        self.assertEqual(jia(_yonghu('tigong1'))['yonghuming'], 'tigong1')
        self.assertEqual(jia(_yonghu('admin'))['yonghuming'], 'admin')
        with self.assertRaises(YewuCuowu) as e:
            jia(_yonghu('shiyong1'))
        self.assertEqual(e.exception.cuowu_ma, 4030)

    def test_gongkai_yonghu_qu_hash(self):
        jieguo = deps.gongkai_yonghu(_yonghu('tigong1'))
        self.assertNotIn('mima_hash', jieguo)
        self.assertIn('mima_hash', _yonghu('tigong1'))


class JiankangTest(unittest.TestCase):
    """健康检查的数据库异常分支和路由 503。"""

    def test_shujuku_yichang_biaoji(self):
        with mock.patch('backend.services.xitong_fuwu.dao.chaxun_yi',
                        side_effect=RuntimeError('db down')):
            jieguo = xitong_fuwu.jiankang()
        self.assertEqual(jieguo['zhuangtai'], 'error')
        self.assertEqual(jieguo['shujuku'], 'yichang')
        self.assertEqual(jieguo['yonghu_shu'], 0)

    def test_luyou_503(self):
        with mock.patch('backend.services.xitong_fuwu.jiankang',
                        return_value={'zhuangtai': 'error'}):
            xiangying = _kehu.get('/xitong/jiankang')
        self.assertEqual(xiangying.status_code, 503)
        self.assertEqual(xiangying.json()['code'], 5000)


class YichangChuliTest(unittest.TestCase):
    """main.py 的全局兜底异常与无前端首页分支。"""

    def test_weizhi_yichang_fanhui_500(self):
        import asyncio
        import json
        from main import weizhi_yichang

        class _Qingqiu:
            method = 'GET'

            class url:
                path = '/x'

        jieguo = asyncio.run(weizhi_yichang(_Qingqiu(), RuntimeError('boom')))
        self.assertEqual(jieguo.status_code, 500)
        self.assertEqual(json.loads(jieguo.body)['code'], 5000)

    def test_shouye_wu_qian_duan_fanhui_xinxi(self):
        from pathlib import Path
        import main

        with mock.patch.object(main, 'QIANDUAN_MULU',
                               Path('D:/no/such/frontend')):
            jieguo = main.shouye()
        self.assertEqual(jieguo['data']['wendang'], '/docs')
        self.assertEqual(jieguo['data']['mingcheng'], '隐私计算数据共享平台')


if __name__ == '__main__':
    unittest.main()

"""命令行客户端：配置持久化、请求封装、错误处理与命令分发。"""

import io
import json
import tempfile
import unittest
import urllib.error
from unittest import mock

from cli import pingtai


def _xiangying(body, status=200):
    xiang = mock.MagicMock()
    xiang.__enter__.return_value.read.return_value = json.dumps(
        body, ensure_ascii=False).encode('utf-8')
    xiang.status = status
    return xiang


def _http_cuowu(body, status=400):
    return urllib.error.HTTPError(
        'http://x', status, 'err', {},
        io.BytesIO(json.dumps(body, ensure_ascii=False).encode('utf-8')))


class PeizhiTest(unittest.TestCase):
    def test_baocun_yu_zairu(self):
        with tempfile.TemporaryDirectory() as mulu:
            lujing = pingtai.Path(mulu) / 'kehu.json'
            kehu = pingtai.Kehu('http://a', 'tok', 'ref', lujing)
            kehu.baocun()
            du = pingtai.Kehu(peizhi_lujing=lujing).zairu()
            self.assertEqual(du.fuwu_url, 'http://a')
            self.assertEqual(du.token, 'tok')
            self.assertEqual(du.shua_xin, 'ref')

    def test_peizhi_sunhuai_shi_yong_moren(self):
        with tempfile.TemporaryDirectory() as mulu:
            lujing = pingtai.Path(mulu) / 'kehu.json'
            lujing.write_text('not json', encoding='utf-8')
            du = pingtai.Kehu(peizhi_lujing=lujing).zairu()
            self.assertEqual(du.fuwu_url, pingtai.MO_REN_URL)


class QingqiuTest(unittest.TestCase):
    def _kehu(self):
        return pingtai.Kehu('http://x', 'tok', 'ref',
                            pingtai.Path(tempfile.gettempdir()) / 'none.json')

    def test_chenggong(self):
        with mock.patch('cli.pingtai.urllib.request.urlopen',
                        return_value=_xiangying({'code': 0, 'data': {'a': 1}})):
            jieguo = self._kehu().qingqiu('GET', '/x')
        self.assertEqual(jieguo, {'a': 1})

    def test_yewu_cuowu(self):
        with mock.patch('cli.pingtai.urllib.request.urlopen',
                        side_effect=_http_cuowu(
                            {'code': 4010, 'message': '未登录'}, 401)):
            with self.assertRaises(pingtai.PingtaiCuowu) as e:
                self._kehu().qingqiu('GET', '/x')
        self.assertEqual(e.exception.code, 4010)
        self.assertEqual(e.exception.http, 401)

    def test_lianjie_shibai(self):
        with mock.patch('cli.pingtai.urllib.request.urlopen',
                        side_effect=urllib.error.URLError('refused')):
            with self.assertRaises(pingtai.PingtaiCuowu) as e:
                self._kehu().qingqiu('GET', '/x')
        self.assertEqual(e.exception.code, 5001)

    def test_feijson_xiangying(self):
        xiang = mock.MagicMock()
        xiang.__enter__.return_value.read.return_value = b'<html>'
        with mock.patch('cli.pingtai.urllib.request.urlopen',
                        return_value=xiang):
            with self.assertRaises(pingtai.PingtaiCuowu):
                self._kehu().qingqiu('GET', '/x')

    def test_401_zidong_shuaxin(self):
        kehu = self._kehu()
        with mock.patch.object(kehu, 'shuaxin') as shuaxin, \
                mock.patch('cli.pingtai.urllib.request.urlopen',
                           side_effect=[
                               _http_cuowu({'code': 4010, 'message': '过期'}, 401),
                               _xiangying({'code': 0, 'data': 'ok'})]):
            jieguo = kehu.qingqiu_zidong('GET', '/x')
        self.assertEqual(jieguo, 'ok')
        shuaxin.assert_called_once()


class DengluTest(unittest.TestCase):
    def test_denglu_baocun_lingpai(self):
        with tempfile.TemporaryDirectory() as mulu:
            lujing = pingtai.Path(mulu) / 'kehu.json'
            kehu = pingtai.Kehu('http://x', peizhi_lujing=lujing)
            with mock.patch('cli.pingtai.urllib.request.urlopen',
                            return_value=_xiangying({'code': 0, 'data': {
                                'token': 't1', 'shua_xin': 'r1',
                                'user': {'yonghuming': 'admin',
                                         'jiaose': 'guanliyuan'}}})):
                jieguo = kehu.denglu('admin', 'admin123')
            self.assertEqual(jieguo['token'], 't1')
            self.assertEqual(kehu.token, 't1')
            du = json.loads(lujing.read_text(encoding='utf-8'))
            self.assertEqual(du['shua_xin'], 'r1')

    def test_shuaxin_wu_lingpai(self):
        kehu = pingtai.Kehu('http://x', token='t', shua_xin='')
        with self.assertRaises(pingtai.PingtaiCuowu):
            kehu.shuaxin()

    def test_tuichu_qingkong(self):
        kehu = pingtai.Kehu('http://x', token='t', shua_xin='r',
                            peizhi_lujing=pingtai.Path(tempfile.gettempdir()) / 'n.json')
        with mock.patch.object(kehu, 'qingqiu'):
            kehu.tuichu()
        self.assertEqual(kehu.token, '')
        self.assertEqual(kehu.shua_xin, '')


class MinglingTest(unittest.TestCase):
    def _main(self, argv, kehu):
        with mock.patch('cli.pingtai.Kehu') as K:
            K.return_value.zairu.return_value = kehu
            with mock.patch('sys.stdout', new_callable=io.StringIO) as out:
                fanhui = pingtai.main(argv)
            return fanhui, out.getvalue()

    def test_datasets_list(self):
        kehu = mock.MagicMock()
        kehu.shuju_liebiao.return_value = {
            'items': [{'id': 1, 'mingcheng': '医疗', 'yangben_shu': 100,
                       'zhuangtai': 'yijiaoyan', 'tigongfang_ming': 'tg1'}],
            'total': 1}
        fanhui, out = self._main(['datasets', 'list'], kehu)
        self.assertEqual(fanhui, 0)
        self.assertIn('医疗', out)
        self.assertIn('共 1 条', out)

    def test_tasks_create(self):
        kehu = mock.MagicMock()
        kehu.renwu_chuangjian.return_value = {'id': 7}
        fanhui, out = self._main(
            ['tasks', 'create', '--name', '演示', '--datasets', '1,2'], kehu)
        self.assertEqual(fanhui, 0)
        self.assertIn('7', out)
        args = kehu.renwu_chuangjian.call_args[0]
        self.assertEqual(args[1], [1, 2])

    def test_privacy(self):
        kehu = mock.MagicMock()
        kehu.renwu_kuaiji.return_value = {
            'renwu_id': 1, 'meilun_eps': 0.5, 'lunshu': 3,
            'jiancheng_eps': 1.5, 'rdp_eps': 1.6, 'zuiyou_alpha': 256.0}
        fanhui, out = self._main(['privacy', '1'], kehu)
        self.assertEqual(fanhui, 0)
        self.assertIn('1.5', out)
        self.assertIn('1.6', out)

    def test_client_submit_wenjian_cuowu(self):
        kehu = mock.MagicMock()
        with mock.patch('sys.stderr', new_callable=io.StringIO):
            fanhui, _ = self._main(
                ['client', 'submit', '1', '--file', 'D:/no/such.json'], kehu)
        self.assertEqual(fanhui, 2)

    def test_pingtai_cuowu_fanhui_1(self):
        kehu = mock.MagicMock()
        kehu.wo.side_effect = pingtai.PingtaiCuowu(4010, '未登录', 401)
        with mock.patch('sys.stderr', new_callable=io.StringIO):
            fanhui, _ = self._main(['whoami'], kehu)
        self.assertEqual(fanhui, 1)


class MinglingFugaiTest(unittest.TestCase):
    def _main(self, argv, kehu):
        with mock.patch('cli.pingtai.Kehu') as K:
            K.return_value.zairu.return_value = kehu
            with mock.patch('sys.stdout', new_callable=io.StringIO) as out:
                fanhui = pingtai.main(argv)
            return fanhui, out.getvalue()

    def _kehu(self):
        k = mock.MagicMock()
        k.renwu_liebiao.return_value = {'items': [{
            'id': 1, 'mingcheng': 'x', 'zhuangtai': 'yiwancheng',
            'lunshu': 2, 'dangqian_lunci': 2}], 'total': 1}
        k.renwu_xiangqing.return_value = {
            'id': 1, 'mingcheng': 'x', 'zhuangtai': 'yiwancheng',
            'jindu': 1.0, 'lunci': [{'lunci_hao': 1, 'sunshi': 0.5,
                                     'zhunquelv': 0.9}]}
        k.renwu_quxian.return_value = {'rounds': [{
            'lunci': 1, 'sunshi': 0.5, 'zhunquelv': 0.9, 'haoshi': 0.1}]}
        k.kehuduan_renwu.return_value = [{
            'id': 1, 'mingcheng': 'x', 'zhuangtai': 'yiwancheng',
            'dangqian_lunci': 1}]
        k.kehuduan_canshu.return_value = {
            'renwu_id': 1, 'dangqian_lunci': 1, 'canshu': [0.0] * 178,
            'xuexilv': 0.1, 'piliang_daxiao': 16, 'yinsipi': 0.5}
        k.kehuduan_tijiao.return_value = {'zhuangtai': 'yijieshou'}
        k.yonghu_liebiao.return_value = {'items': [{
            'id': 1, 'yonghuming': 'admin', 'jiaose': 'guanliyuan',
            'zhuangtai': 'zhengchang'}]}
        k.rizhi.return_value = {'items': [{
            'rizhi_shijian': '2026-01-01', 'caozuo_leixing': '登录',
            'jieguo': 'chenggong', 'xiangqing': 'x'}], 'total': 1}
        k.peizhi.return_value = [{'jian': 'a', 'zhi': '1', 'shuoming': 's'}]
        k.peizhi_gengxin.return_value = {'jian': 'a', 'zhi': '2'}
        k.shuju_liebiao.return_value = {'items': [{
            'id': 1, 'mingcheng': 'd', 'yangben_shu': 10,
            'zhuangtai': 'yijiaoyan', 'tigongfang_ming': 't'}], 'total': 1}
        k.shuju_dengji.return_value = {'id': 3}
        k.shuju_guandao.return_value = {
            'pingfen': {'fenshu': 90}, 'qingxi': {'yangben_hou': 10},
            'zhiliang': {'queshi_lv': 0.0}}
        k.wo.return_value = {'yonghuming': 'admin', 'jiaose': 'guanliyuan',
                             'zhuangtai': 'zhengchang'}
        k.denglu.return_value = {'user': {'yonghuming': 'admin',
                                          'jiaose': 'guanliyuan'}}
        return k

    def test_login_logout_whoami(self):
        k = self._kehu()
        f, out = self._main(['login', '--user', 'a', '--password', 'b'], k)
        self.assertEqual(f, 0)
        self.assertIn('登录成功', out)
        f, _ = self._main(['logout'], k)
        self.assertEqual(f, 0)
        f, out = self._main(['whoami'], k)
        self.assertEqual(f, 0)
        self.assertIn('admin', out)

    def test_tasks_mingling(self):
        k = self._kehu()
        for argv in (['tasks', 'list'], ['tasks', 'show', '1'],
                     ['tasks', 'curve', '1']):
            f, out = self._main(argv, k)
            self.assertEqual(f, 0, argv)
        f, out = self._main(['tasks', 'start', '1'], k)
        self.assertEqual(f, 0)

    def test_client_mingling(self):
        k = self._kehu()
        for argv in (['client', 'tasks'], ['client', 'params', '1']):
            f, out = self._main(argv, k)
            self.assertEqual(f, 0, argv)
        import tempfile as tf
        import os as os_m
        wen = tf.NamedTemporaryFile('w', suffix='.json', delete=False,
                                    encoding='utf-8')
        wen.write(json.dumps({'gengxin': [0.1] * 178}))
        wen.close()
        try:
            f, out = self._main(
                ['client', 'submit', '1', '--file', wen.name], k)
        finally:
            os_m.unlink(wen.name)
        self.assertEqual(f, 0)
        self.assertIn('yijieshou', out)

    def test_users_logs_config(self):
        k = self._kehu()
        for argv in (['users', 'list'], ['users', 'set', '1', '--state', 'tingyong'],
                     ['logs'], ['config'], ['config', '--key', 'a', '--value', '2']):
            f, out = self._main(argv, k)
            self.assertEqual(f, 0, argv)

    def test_datasets_mingling(self):
        k = self._kehu()
        f, out = self._main(
            ['datasets', 'register', '--name', 'x', '--samples', '10',
             '--fields', 'a,b'], k)
        self.assertEqual(f, 0)
        f, out = self._main(['datasets', 'pipeline', 'x.csv'], k)
        self.assertEqual(f, 0)
        self.assertIn('90', out)

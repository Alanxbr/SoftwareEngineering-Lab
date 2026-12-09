"""Python SDK：认证、自动刷新、分页、等待、指标与错误处理。"""

import io
import json
import unittest
import urllib.error
from unittest import mock

from sdk import PingtaiSdk, SdkCuowu


def _xiangying(body, wenben=False):
    xiang = mock.MagicMock()
    if wenben:
        xiang.__enter__.return_value.read.return_value = body.encode('utf-8')
    else:
        xiang.__enter__.return_value.read.return_value = json.dumps(
            body, ensure_ascii=False).encode('utf-8')
    return xiang


def _http(body, status=400):
    return urllib.error.HTTPError(
        'http://x', status, 'err', {},
        io.BytesIO(json.dumps(body, ensure_ascii=False).encode('utf-8')))


class SdkTest(unittest.TestCase):
    def _sdk(self):
        return PingtaiSdk('http://x', token='t', shua_xin='r')

    def test_denglu_baocun_lingpai(self):
        sd = PingtaiSdk('http://x')
        with mock.patch('sdk.pingtai_sdk.urllib.request.urlopen',
                        return_value=_xiangying({'code': 0, 'data': {
                            'token': 't1', 'shua_xin': 'r1',
                            'user': {'yonghuming': 'admin'}}})):
            jieguo = sd.denglu('admin', 'admin123')
        self.assertEqual(jieguo['token'], 't1')
        self.assertEqual(sd.token, 't1')
        self.assertEqual(sd.shua_xin, 'r1')

    def test_401_zidong_shuaxin(self):
        sd = self._sdk()
        with mock.patch.object(sd, 'shuaxin') as fx, \
                mock.patch('sdk.pingtai_sdk.urllib.request.urlopen',
                           side_effect=[
                               _http({'code': 4010, 'message': '过期'}, 401),
                               _xiangying({'code': 0, 'data': 'ok'})]):
            self.assertEqual(sd.qingqiu('GET', '/x'), 'ok')
        fx.assert_called_once()

    def test_yewu_cuowu(self):
        with mock.patch('sdk.pingtai_sdk.urllib.request.urlopen',
                        return_value=_xiangying({'code': 4005,
                                                 'message': '参数错误'},
                                                )) as _:
            with self.assertRaises(SdkCuowu) as e:
                self._sdk().qingqiu('GET', '/x')
        self.assertEqual(e.exception.code, 4005)

    def test_lianjie_cuowu(self):
        with mock.patch('sdk.pingtai_sdk.urllib.request.urlopen',
                        side_effect=urllib.error.URLError('refused')):
            with self.assertRaises(SdkCuowu) as e:
                self._sdk().qingqiu('GET', '/x')
        self.assertEqual(e.exception.code, 5001)

    def test_fenye_diedai(self):
        sd = self._sdk()
        ye1 = {'items': [{'id': 1}, {'id': 2}], 'total': 3}
        ye2 = {'items': [{'id': 3}], 'total': 3}
        with mock.patch.object(sd, 'shuju_liechu', side_effect=[ye1, ye2]):
            hang = list(sd.shuju_diedai(meiye=2))
        self.assertEqual([x['id'] for x in hang], [1, 2, 3])

    def test_renwu_deng_chenggong(self):
        sd = self._sdk()
        with mock.patch.object(sd, 'renwu_xiangqing', side_effect=[
                {'zhuangtai': 'xunlianzhong'},
                {'zhuangtai': 'yiwancheng'}]):
            jieguo = sd.renwu_deng(1, chaoshi=5, jiange=0.01)
        self.assertEqual(jieguo['zhuangtai'], 'yiwancheng')

    def test_renwu_deng_chaoshi(self):
        sd = self._sdk()
        with mock.patch.object(sd, 'renwu_xiangqing',
                               return_value={'zhuangtai': 'xunlianzhong'}):
            with self.assertRaises(SdkCuowu) as e:
                sd.renwu_deng(1, chaoshi=0.05, jiange=0.01)
        self.assertEqual(e.exception.code, 5002)

    def test_metrics_jiexi(self):
        wen = '\n'.join([
            '# HELP x',
            'pingtai_qingqiu_zongshu 12',
            'pingtai_yunxing_miao 3.5',
            'pingtai_renwu_zhuangtai{zhuangtai="yichang"} 2',
        ])
        with mock.patch('sdk.pingtai_sdk.urllib.request.urlopen',
                        return_value=_xiangying(wen, wenben=True)):
            jieguo = self._sdk().metrics()
        self.assertEqual(jieguo['pingtai_qingqiu_zongshu'], 12.0)
        self.assertEqual(jieguo['pingtai_yunxing_miao'], 3.5)
        self.assertEqual(jieguo['pingtai_renwu_zhuangtai{zhuangtai="yichang"}'], 2.0)

    def test_shuaxin_wu_lingpai(self):
        sd = PingtaiSdk('http://x', token='t', shua_xin='')
        with self.assertRaises(SdkCuowu):
            sd.shuaxin()

    def test_fei_json_xiangying(self):
        xiang = mock.MagicMock()
        xiang.__enter__.return_value.read.return_value = b'<html>'
        with mock.patch('sdk.pingtai_sdk.urllib.request.urlopen',
                        return_value=xiang):
            with self.assertRaises(SdkCuowu):
                self._sdk().qingqiu('GET', '/x')

    def test_banben_yu_paidui_lujing(self):
        sd = self._sdk()
        with mock.patch.object(sd, 'qingqiu', return_value={'ok': 1}) as q:
            sd.renwu_paidui(3, youxian=8, qishi_lunci=2)
            sd.banben_zhuce(3, 2, 'v1', 'tag')
            sd.renwu_pinggu(3, 2)
        self.assertIn('/xunlian/3/paidui', q.call_args_list[0][0][1])
        self.assertEqual(q.call_args_list[0][0][2]['qishi_lunci'], 2)
        self.assertEqual(q.call_args_list[1][0][2]['renwu_id'], 3)
        self.assertIn('lunci=2', q.call_args_list[2][0][1])

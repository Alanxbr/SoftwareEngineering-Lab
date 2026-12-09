"""隐私计算平台 Python SDK。

用法：
    from sdk import PingtaiSdk
    sd = PingtaiSdk('http://127.0.0.1:8000')
    sd.denglu('admin', 'admin123')
    for x in sd.shuju_diedai():
        print(x['id'], x['mingcheng'])

SDK 只依赖标准库，自动处理访问令牌过期（401 时用刷新令牌续期）。
"""

import json
import time
import urllib.error
import urllib.request


class SdkCuowu(Exception):
    def __init__(self, code: int, message: str, http: int = 0):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http = http


class PingtaiSdk:
    def __init__(self, fuwu_url: str = 'http://127.0.0.1:8000',
                 token: str = '', shua_xin: str = '', chaoshi: float = 15.0):
        self.fuwu_url = fuwu_url.rstrip('/')
        self.token = token
        self.shua_xin = shua_xin
        self.chaoshi = chaoshi

    # ------------------------------------------------------------ 基础请求
    def _qingqiu(self, fangfa: str, lujing: str, shuju=None,
                 renzheng: bool = True) -> dict:
        tou = {'Accept': 'application/json'}
        ti = None
        if shuju is not None:
            ti = json.dumps(shuju, ensure_ascii=False).encode('utf-8')
            tou['Content-Type'] = 'application/json'
        if renzheng and self.token:
            tou['Authorization'] = 'Bearer ' + self.token
        qingqiu = urllib.request.Request(
            self.fuwu_url + lujing, data=ti, headers=tou,
            method=fangfa.upper())
        try:
            with urllib.request.urlopen(qingqiu, timeout=self.chaoshi) as f:
                wen = f.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            wen = e.read().decode('utf-8', errors='replace')
            try:
                xiang = json.loads(wen)
            except json.JSONDecodeError:
                raise SdkCuowu(5000, wen[:200] or 'HTTP 错误', e.code)
            raise SdkCuowu(xiang.get('code', 5000),
                           xiang.get('message', '请求失败'), e.code)
        except urllib.error.URLError as e:
            raise SdkCuowu(5001, f'无法连接服务：{e.reason}')
        try:
            xiang = json.loads(wen)
        except json.JSONDecodeError:
            raise SdkCuowu(5000, '响应不是合法 JSON')
        if xiang.get('code') != 0:
            raise SdkCuowu(xiang.get('code', 5000),
                           xiang.get('message', '请求失败'))
        return xiang.get('data')

    def qingqiu(self, fangfa: str, lujing: str, shuju=None) -> dict:
        try:
            return self._qingqiu(fangfa, lujing, shuju)
        except SdkCuowu as e:
            if e.http != 401 or not self.shua_xin:
                raise
            self.shuaxin()
            return self._qingqiu(fangfa, lujing, shuju)

    # ------------------------------------------------------------ 认证
    def denglu(self, yonghuming: str, mima: str) -> dict:
        shuju = self._qingqiu('POST', '/yonghu/denglu',
                              {'yonghuming': yonghuming, 'mima': mima},
                              renzheng=False)
        self.token = shuju['token']
        self.shua_xin = shuju.get('shua_xin', '')
        return shuju

    def shuaxin(self) -> dict:
        if not self.shua_xin:
            raise SdkCuowu(4010, '没有刷新令牌')
        shuju = self._qingqiu('POST', '/yonghu/shuaxin',
                              {'shua_xin': self.shua_xin}, renzheng=False)
        self.token = shuju['token']
        self.shua_xin = shuju.get('shua_xin', self.shua_xin)
        return shuju

    def wo(self) -> dict:
        return self.qingqiu('GET', '/yonghu/wo')

    # ------------------------------------------------------------ 数据集
    def shuju_liechu(self, ye: int = 1, meiye: int = 50) -> dict:
        return self.qingqiu('GET', f'/shuju?ye={ye}&meiye={meiye}')

    def shuju_diedai(self, meiye: int = 50):
        """分页迭代所有可见数据集。"""
        ye = 1
        while True:
            bao = self.shuju_liechu(ye, meiye)
            for x in bao.get('items', []):
                yield x
            if ye * meiye >= int(bao.get('total', 0)):
                break
            ye += 1

    def shuju_dengji(self, mingcheng: str, yangben: int, ziduan: list[str],
                     geshi: str = 'csv', daxiao: int = 1024) -> dict:
        return self.qingqiu('POST', '/shuju', {
            'mingcheng': mingcheng, 'geshi': geshi, 'daxiao': daxiao,
            'yangben_shu': yangben, 'ziduan': ziduan})

    def shuju_guandao(self, lujing: str, geshi: str = 'csv',
                      peizhi: dict | None = None) -> dict:
        return self.qingqiu('POST', '/shuju/pipeline', {
            'lujing': lujing, 'geshi': geshi, **(peizhi or {})})

    def shuju_tezheng(self, lujing: str, peizhi: dict,
                      geshi: str = 'csv') -> dict:
        return self.qingqiu('POST', '/shuju/features', {
            'lujing': lujing, 'geshi': geshi, 'peizhi': peizhi})

    def shuju_qiyue(self, lujing: str, qiyue: dict,
                    geshi: str = 'csv') -> dict:
        return self.qingqiu('POST', '/shuju/qiyue', {
            'lujing': lujing, 'geshi': geshi, 'qiyue': qiyue})

    # ------------------------------------------------------------ 训练任务
    def renwu_liechu(self, zhuangtai: str = '', ye: int = 1,
                     meiye: int = 50) -> dict:
        return self.qingqiu(
            'GET', f'/xunlian?zhuangtai={zhuangtai}&ye={ye}&meiye={meiye}')

    def renwu_chuangjian(self, mingcheng: str, shujuji: list[int],
                         lunshu: int = 3, yinsipi: float = 0.5,
                         shangxian: float = 2.0, moshi: str = 'moni',
                         moxing: str = 'mlp_8_16_2') -> dict:
        return self.qingqiu('POST', '/xunlian', {
            'mingcheng': mingcheng, 'lunshu': lunshu,
            'piliang_daxiao': 16, 'xuexilv': 0.05, 'yinsipi': yinsipi,
            'jiancai_yuzhi': 1.0, 'yusuan_shangxian': shangxian,
            'yunxing_moshi': moshi, 'moxing_leixing': moxing,
            'canjia': [{'shujuji_id': x} for x in shujuji]})

    def renwu_xiangqing(self, renwu_id: int) -> dict:
        return self.qingqiu('GET', f'/xunlian/{renwu_id}')

    def renwu_qidong(self, renwu_id: int) -> dict:
        return self.qingqiu('POST', f'/xunlian/{renwu_id}/qidong')

    def renwu_paidui(self, renwu_id: int, youxian: int = 5,
                     qishi_lunci: int = 0) -> dict:
        return self.qingqiu('POST', f'/xunlian/{renwu_id}/paidui', {
            'youxian': youxian, 'qishi_lunci': qishi_lunci})

    def renwu_deng(self, renwu_id: int, chaoshi: float = 120.0,
                   jiange: float = 0.5) -> dict:
        """轮询直到任务进入终态。"""
        jiezhi = time.time() + chaoshi
        while time.time() < jiezhi:
            renwu = self.renwu_xiangqing(renwu_id)
            if renwu['zhuangtai'] in ('yiwancheng', 'yichang', 'yiquxiao'):
                return renwu
            time.sleep(jiange)
        raise SdkCuowu(5002, f'等待任务 {renwu_id} 超时')

    def renwu_quxian(self, renwu_id: int) -> dict:
        return self.qingqiu('GET', f'/xunlian/{renwu_id}/quxian')

    def renwu_yinsi(self, renwu_id: int) -> dict:
        return self.qingqiu('GET', f'/xunlian/{renwu_id}/yinsi')

    def renwu_kuaiji(self, renwu_id: int) -> dict:
        return self.qingqiu('GET', f'/xunlian/{renwu_id}/yinsi/kuaiji')

    def renwu_pinggu(self, renwu_id: int, lunci: int | None = None) -> dict:
        lujing = f'/xunlian/{renwu_id}/pinggu'
        if lunci is not None:
            lujing += f'?lunci={lunci}'
        return self.qingqiu('GET', lujing)

    def renwu_pinggu_zonglan(self, renwu_id: int) -> dict:
        return self.qingqiu('GET', f'/xunlian/{renwu_id}/pinggu/zonglan')

    # ------------------------------------------------------------ 参与方
    def kehuduan_renwu(self) -> list:
        return self.qingqiu('GET', '/kehuduan/renwu')

    def kehuduan_canshu(self, renwu_id: int) -> dict:
        return self.qingqiu('GET', f'/kehuduan/renwu/{renwu_id}')

    def kehuduan_tijiao(self, renwu_id: int, gengxin: list[float],
                        yangben: int, lunci: int) -> dict:
        return self.qingqiu('POST', f'/kehuduan/renwu/{renwu_id}/tijiao', {
            'lunci_hao': lunci, 'gengxin': gengxin,
            'yangben_shu': yangben})

    # ------------------------------------------------------------ 版本与实验
    def banben_zhuce(self, renwu_id: int, lunci: int, mingcheng: str,
                     biaoqian: str = '') -> dict:
        return self.qingqiu('POST', '/moxing/banben', {
            'renwu_id': renwu_id, 'lunci_hao': lunci,
            'mingcheng': mingcheng, 'biaoqian': biaoqian})

    def banben_liechu(self, renwu_id: int | None = None) -> list:
        lujing = '/moxing/banben'
        if renwu_id is not None:
            lujing += f'?renwu_id={renwu_id}'
        return self.qingqiu('GET', lujing)

    def banben_duibi(self, ids: list[int]) -> dict:
        return self.qingqiu('POST', '/moxing/banben/duibi', {'ids': ids})

    def shiyan_chuangjian(self, mingcheng: str, canshu: dict,
                          zhibiao: dict, biaoqian: str = '') -> dict:
        return self.qingqiu('POST', '/shiyan', {
            'mingcheng': mingcheng, 'canshu': canshu,
            'zhibiao': zhibiao, 'biaoqian': biaoqian})

    def shiyan_liechu(self) -> list:
        return self.qingqiu('GET', '/shiyan')

    # ------------------------------------------------------------ 模板与通知
    def moban_cong_renwu(self, renwu_id: int, mingcheng: str) -> dict:
        return self.qingqiu('POST', '/moban', {
            'renwu_id': renwu_id, 'mingcheng': mingcheng})

    def moban_liechu(self) -> list:
        return self.qingqiu('GET', '/moban')

    def moban_yingyong(self, moban_id: int, mingcheng: str = '') -> dict:
        return self.qingqiu('POST', f'/moban/{moban_id}/yingyong',
                            {'mingcheng': mingcheng or None})

    def tongzhi_liechu(self, zhi_weidu: bool = False) -> dict:
        return self.qingqiu(
            'GET', f'/tongzhi?zhi_weidu={str(zhi_weidu).lower()}')

    def tongzhi_weidu(self) -> int:
        return self.qingqiu('GET', '/tongzhi/weidu')['weidu']

    # ------------------------------------------------------------ 运维
    def metrics(self) -> dict:
        """读取 /xitong/metrics 并解析成字典。"""
        qingqiu = urllib.request.Request(
            self.fuwu_url + '/xitong/metrics')
        with urllib.request.urlopen(qingqiu, timeout=self.chaoshi) as f:
            wen = f.read().decode('utf-8')
        jieguo = {}
        for hang in wen.splitlines():
            if not hang or hang.startswith('#'):
                continue
            i = hang.rfind(' ')
            if i > 0:
                jieguo[hang[:i]] = float(hang[i + 1:])
        return jieguo

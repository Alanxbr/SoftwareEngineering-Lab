"""运行指标：请求计数、错误计数与业务指标，按 Prometheus 文本格式输出。

不引入 prometheus_client，课程环境只需要一个可抓取的 /metrics 端点。
"""

import threading
import time

from backend import dao
from backend.federated import xietiao


class Jiankong:
    def __init__(self):
        self._suo = threading.Lock()
        self.qidong_shijian = time.time()
        self.qingqiu_zongshu = 0
        self.cuowu_zongshu = 0
        self.lujing_jishu: dict[str, int] = {}
        self.zhuangtai_jishu: dict[int, int] = {}

    def jilu(self, fangfa: str, lujing: str, zhuangtai: int) -> None:
        with self._suo:
            self.qingqiu_zongshu += 1
            if zhuangtai >= 500:
                self.cuowu_zongshu += 1
            jian = f'{fangfa} {lujing}'
            self.lujing_jishu[jian] = self.lujing_jishu.get(jian, 0) + 1
            self.zhuangtai_jishu[zhuangtai] = \
                self.zhuangtai_jishu.get(zhuangtai, 0) + 1

    def _ye_wu_zhibiao(self) -> list[tuple[str, float]]:
        jieguo = []
        try:
            hang = dao.chaxun_yi(
                "SELECT COUNT(*) AS n FROM yonghu")
            jieguo.append(('pingtai_yonghu_zongshu', float(hang['n'])))
            hang = dao.chaxun_yi(
                "SELECT COUNT(*) AS n FROM shujuji")
            jieguo.append(('pingtai_shujuji_zongshu', float(hang['n'])))
            hang = dao.chaxun_yi(
                "SELECT COALESCE(SUM(yangben_shu), 0) AS n FROM shujuji")
            jieguo.append(('pingtai_yangben_zongshu', float(hang['n'])))
            for zt in ('daichufa', 'xunlianzhong', 'yiwancheng',
                       'yichang', 'yiquxiao'):
                hang = dao.chaxun_yi(
                    'SELECT COUNT(*) AS n FROM xunlian_renwu WHERE zhuangtai = ?',
                    (zt,))
                jieguo.append((f'pingtai_renwu_zhuangtai{{zhuangtai="{zt}"}}',
                               float(hang['n'])))
            hang = dao.chaxun_yi(
                "SELECT COUNT(*) AS n FROM xitong_rizhi")
            jieguo.append(('pingtai_rizhi_zongshu', float(hang['n'])))
        except Exception:
            pass
        jieguo.append(('pingtai_xunlian_bingfa', float(xietiao.bingfa_shu())))
        return jieguo

    def wenben(self) -> str:
        with self._suo:
            qingqiu = self.qingqiu_zongshu
            cuowu = self.cuowu_zongshu
            lujing = dict(self.lujing_jishu)
            zhuangtai = dict(self.zhuangtai_jishu)
            yunxing = time.time() - self.qidong_shijian
        hang = [
            '# HELP pingtai_qingqiu_zongshu HTTP 请求总数',
            '# TYPE pingtai_qingqiu_zongshu counter',
            f'pingtai_qingqiu_zongshu {qingqiu}',
            '# HELP pingtai_cuowu_zongshu HTTP 5xx 响应数',
            '# TYPE pingtai_cuowu_zongshu counter',
            f'pingtai_cuowu_zongshu {cuowu}',
            '# HELP pingtai_yunxing_miao 进程运行秒数',
            '# TYPE pingtai_yunxing_miao gauge',
            f'pingtai_yunxing_miao {yunxing:.3f}',
        ]
        for jian, shu in sorted(lujing.items()):
            fangfa, _, lujing_zhi = jian.partition(' ')
            biaoqian = lujing_zhi.replace('\\', '\\\\').replace('"', '\\"')
            hang.append(
                f'pingtai_qingqiu_lujing{{fangfa="{fangfa}",lujing="{biaoqian}"}} {shu}')
        for zt, shu in sorted(zhuangtai.items()):
            hang.append(f'pingtai_qingqiu_zhuangtai{{zhuangtai="{zt}"}} {shu}')
        for ming, zhi in self._ye_wu_zhibiao():
            hang.append(f'{ming} {zhi:g}')
        return '\n'.join(hang) + '\n'


jiankong = Jiankong()

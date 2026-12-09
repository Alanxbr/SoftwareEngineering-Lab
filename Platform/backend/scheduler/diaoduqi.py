"""调度器：按优先级取任务、控制并发、监控超时、失败重试与断点续训。

调度线程只做“决定下一个跑谁”，真正的训练仍在 xietiao 的后台线程里。
两者通过任务状态和队列状态配合，任何一步失败都不会把任务卡死。
"""

import threading
from datetime import datetime

from backend import dao
from backend.federated import xietiao

SHIJIAN_GESHI = '%Y-%m-%d %H:%M:%S'


def _chaoshi(qidong_shijian, chaoshi_miao: int) -> bool:
    if not qidong_shijian:
        return False
    try:
        kaishi = datetime.strptime(str(qidong_shijian), SHIJIAN_GESHI)
    except ValueError:
        return False
    return (datetime.now() - kaishi).total_seconds() > chaoshi_miao


class DiaoduQi:
    def __init__(self, jiange_miao: float = 1.0):
        self.jiange_miao = jiange_miao
        self._xiancheng = None
        self._tingzhi = threading.Event()
        self._suo = threading.Lock()

    # ------------------------------------------------------------ 生命周期
    def qidong(self) -> None:
        with self._suo:
            if self._xiancheng and self._xiancheng.is_alive():
                return
            self._tingzhi.clear()
            self._xiancheng = threading.Thread(
                target=self._xunhuan, name='diaoduqi', daemon=True)
            self._xiancheng.start()

    def tingzhi(self) -> None:
        self._tingzhi.set()

    def _xunhuan(self) -> None:
        while not self._tingzhi.wait(self.jiange_miao):
            try:
                self.paichu()
            except Exception:
                # 调度线程必须兜底：单次异常不能让整个队列停摆
                continue

    # ------------------------------------------------------------ 单轮调度
    def paichu(self) -> dict:
        """执行一次调度：先回收运行中的任务，再排入等待任务。"""
        jieguo = {'huishou': 0, 'qidong': 0, 'chaoshi': 0, 'chongshi': 0}
        for x in dao.duilie_liechu('yunxing'):
            renwu_id = int(x['renwu_id'])
            renwu = dao.renwu_an_id(renwu_id)
            if not renwu:
                dao.duilie_biaoji(renwu_id, 'quxiao', '任务不存在')
                jieguo['huishou'] += 1
                continue
            if renwu['zhuangtai'] == 'yiwancheng':
                dao.duilie_biaoji(renwu_id, 'wancheng')
                jieguo['huishou'] += 1
                continue
            if renwu['zhuangtai'] in ('yichang', 'yiquxiao'):
                self._chuli_shibai(x, renwu, jieguo)
                continue
            if _chaoshi(x['qidong_shijian'], int(x['chaoshi_miao'])):
                dao.renwu_gengxin_zhuangtai(renwu_id, 'yichang', '调度器超时')
                dao.canjiafang_gengxin_zhuangtai(renwu_id, 'diaoxian')
                dao.duilie_biaoji(renwu_id, 'shibai', '超过最大运行时间')
                jieguo['chaoshi'] += 1
        self._pai_dengdai(jieguo)
        return jieguo

    def _chuli_shibai(self, x: dict, renwu: dict, jieguo: dict) -> None:
        renwu_id = int(x['renwu_id'])
        if renwu['zhuangtai'] == 'yiquxiao':
            dao.duilie_biaoji(renwu_id, 'quxiao', '任务已取消')
            jieguo['huishou'] += 1
            return
        changshi = int(x['changshi'])
        zuida = int(x['zuida_changshi'])
        zuixin = dao.lunci_zuixin(renwu_id)
        qishi = int(zuixin['lunci_hao']) + 1 if zuixin else int(x['qishi_lunci'])
        if changshi < zuida and qishi <= int(renwu['lunshu']):
            dao.duilie_chongshi(renwu_id, qishi,
                                renwu['cuowu_xiaoxi'] or '训练异常，等待重试')
            jieguo['chongshi'] += 1
        else:
            dao.duilie_biaoji(renwu_id, 'shibai',
                              renwu['cuowu_xiaoxi'] or '训练异常')
            jieguo['huishou'] += 1

    def _pai_dengdai(self, jieguo: dict) -> None:
        for x in dao.duilie_qu_dai(50):
            if xietiao.bingfa_shu() >= xietiao.ZUIDA_BINGFA:
                break
            renwu_id = int(x['renwu_id'])
            renwu = dao.renwu_an_id(renwu_id)
            if not renwu:
                dao.duilie_biaoji(renwu_id, 'quxiao', '任务不存在')
                continue
            if renwu['zhuangtai'] not in ('daichufa', 'yichang'):
                dao.duilie_biaoji(renwu_id, 'quxiao',
                                  f'任务状态为 {renwu["zhuangtai"]}')
                continue
            if not dao.renwu_tiaojian_zhuangtai(
                    renwu_id, renwu['zhuangtai'], 'xunlianzhong'):
                continue
            qishi = int(x['qishi_lunci'])
            dao.duilie_biaoji(renwu_id, 'yunxing', qishi_lunci=qishi)
            if xietiao.qidong(renwu_id, qishi):
                jieguo['qidong'] += 1
            else:
                # 并发槽位被占满或线程启动失败，回滚状态继续等待
                dao.renwu_tiaojian_zhuangtai(renwu_id, 'xunlianzhong',
                                             renwu['zhuangtai'])
                dao.duilie_biaoji(renwu_id, 'dengdai')


diaoduqi = DiaoduQi()

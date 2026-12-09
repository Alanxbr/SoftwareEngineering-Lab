"""进程内事件总线：训练线程发布事件，SSE 连接按任务订阅。

进度推送不引入消息中间件：训练在后台线程里跑，订阅者在事件循环里读队列，
两者通过线程安全的 queue.Queue 解耦。进程重启后订阅自然失效，符合演示场景。
"""

import queue
import threading
from collections import deque


class ShijianZongxian:
    def __init__(self, huancun_changdu: int = 200):
        self._suo = threading.Lock()
        self._dingyue: dict[int, tuple[int, queue.Queue]] = {}
        self._xuhao = 0
        self._zuijin: dict[int, deque] = {}
        self._huancun = huancun_changdu

    def dingyue(self, renwu_id: int) -> tuple[int, queue.Queue]:
        with self._suo:
            self._xuhao += 1
            dingyue_id = self._xuhao
            duilie = queue.Queue(maxsize=1000)
            self._dingyue[dingyue_id] = (renwu_id, duilie)
            return dingyue_id, duilie

    def quxiao(self, dingyue_id: int) -> None:
        with self._suo:
            self._dingyue.pop(dingyue_id, None)

    def fabu(self, renwu_id: int, leixing: str, shuju=None) -> dict:
        xiaoxi = {'leixing': leixing, 'renwu_id': renwu_id, 'shuju': shuju}
        with self._suo:
            huancun = self._zuijin.setdefault(
                renwu_id, deque(maxlen=self._huancun))
            huancun.append(xiaoxi)
            for dingyue_id, (rid, duilie) in self._dingyue.items():
                if rid != renwu_id:
                    continue
                try:
                    duilie.put_nowait(xiaoxi)
                except queue.Full:
                    # 消费者太慢时丢弃旧事件，不阻塞训练线程
                    pass
        return xiaoxi

    def lishi(self, renwu_id: int) -> list[dict]:
        with self._suo:
            return list(self._zuijin.get(renwu_id, ()))

    def dingyue_shu(self, renwu_id: int | None = None) -> int:
        with self._suo:
            if renwu_id is None:
                return len(self._dingyue)
            return sum(1 for rid, _ in self._dingyue.values() if rid == renwu_id)

    def qingkong(self) -> None:
        with self._suo:
            self._dingyue.clear()
            self._zuijin.clear()


zongxian = ShijianZongxian()

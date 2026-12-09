"""登录限流：按“客户端地址 + 用户名”记录失败次数，超限后短暂冻结。

进程内实现，适合单实例课程演示；多实例部署时应换成 Redis 等共享存储。
"""

import threading
import time
from collections import deque


class DengluXianliu:
    def __init__(self, zuida_shibai: int = 5, chuangkou_miao: int = 300,
                 dongjie_miao: int = 600):
        self.zuida_shibai = zuida_shibai
        self.chuangkou = chuangkou_miao
        self.dongjie = dongjie_miao
        self._suo = threading.Lock()
        self._shibai: dict[str, deque] = {}
        self._dongjie_dao: dict[str, float] = {}

    def _qingli(self, jian: str, xianzai: float) -> None:
        jilu = self._shibai.get(jian)
        if jilu is None:
            return
        while jilu and xianzai - jilu[0] > self.chuangkou:
            jilu.popleft()
        if not jilu:
            self._shibai.pop(jian, None)

    def jiancha(self, jian: str) -> None:
        """未冻结时返回；冻结中抛 ValueError（由服务层转成业务异常）。"""
        xianzai = time.time()
        with self._suo:
            dao = self._dongjie_dao.get(jian, 0.0)
            if dao > xianzai:
                shengyu = int(dao - xianzai)
                raise ValueError(f'登录失败次数过多，请 {shengyu} 秒后再试')
            if dao:
                self._dongjie_dao.pop(jian, None)
            self._qingli(jian, xianzai)

    def shibai(self, jian: str) -> int:
        """记录一次失败，返回窗口内失败次数。"""
        xianzai = time.time()
        with self._suo:
            jilu = self._shibai.setdefault(jian, deque())
            jilu.append(xianzai)
            self._qingli(jian, xianzai)
            cishu = len(jilu)
            if cishu >= self.zuida_shibai:
                self._dongjie_dao[jian] = xianzai + self.dongjie
                jilu.clear()
            return cishu

    def chenggong(self, jian: str) -> None:
        with self._suo:
            self._shibai.pop(jian, None)
            self._dongjie_dao.pop(jian, None)

    def dongjie_shengyu(self, jian: str) -> int:
        xianzai = time.time()
        with self._suo:
            dao = self._dongjie_dao.get(jian, 0.0)
            return max(0, int(dao - xianzai))

    def qingkong(self) -> None:
        with self._suo:
            self._shibai.clear()
            self._dongjie_dao.clear()


xianliu = DengluXianliu()

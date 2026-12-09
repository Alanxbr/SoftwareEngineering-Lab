"""示例 2：任务排队、观察队列，以及异常任务从断点续训。

运行前先启动平台。
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sdk import PingtaiSdk  # noqa: E402

URL = 'http://127.0.0.1:8000'


def main():
    sd = PingtaiSdk(URL)
    sd.denglu('shiyong1', '123456')
    shuju = [x['id'] for x in sd.shuju_diedai()
             if x['zhuangtai'] == 'yijiaoyan'][:2]
    if len(shuju) < 2:
        print('可用数据集不足')
        return
    renwu = sd.renwu_chuangjian('排队与续训示例', shuju, lunshu=4,
                                yinsipi=0.5, shangxian=2.0)
    rid = renwu['id']
    sd.renwu_paidui(rid, youxian=9)
    print(f'任务 {rid} 已排队（优先级 9）')

    for _ in range(30):
        duilie = sd.qingqiu('GET', '/xunlian/duilie')
        xiang = next((x for x in duilie if x['renwu_id'] == rid), None)
        if xiang is None:
            break
        print(f"  队列状态：{xiang['zhuangtai']}，起始轮次 {xiang['qishi_lunci']}")
        if xiang['zhuangtai'] == 'yunxing':
            break
        time.sleep(1.0)

    renwu = sd.renwu_deng(rid, chaoshi=60)
    print('任务结束：', renwu['zhuangtai'])
    if renwu['zhuangtai'] == 'yichang':
        # 异常后重新排队，默认从已完成轮次的下一轮继续
        sd.renwu_paidui(rid, youxian=9)
        print('已重新排队，等待续训…')
        print(sd.renwu_deng(rid, chaoshi=60)['zhuangtai'])


if __name__ == '__main__':
    main()

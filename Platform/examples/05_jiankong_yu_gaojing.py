"""示例 5：读取运行指标并做一次告警评估。

需要管理员账号。运行前先启动平台。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sdk import PingtaiSdk  # noqa: E402

URL = 'http://127.0.0.1:8000'


def main():
    sd = PingtaiSdk(URL)
    sd.denglu('admin', 'admin123')

    zhibiao = sd.metrics()
    jian = [
        ('pingtai_qingqiu_zongshu', '请求总数'),
        ('pingtai_cuowu_zongshu', '5xx 响应'),
        ('pingtai_xunlian_bingfa', '并发训练'),
        ('pingtai_yangben_zongshu', '样本总量'),
        ('pingtai_yunxing_miao', '运行秒数'),
    ]
    print('运行指标：')
    for jian_ming, shuoming in jian:
        print(f"  {shuoming:<8} {zhibiao.get(jian_ming, '—')}")

    # 建一条一定会触发的规则（异常任务数 >= 0），然后评估
    sd.qingqiu('POST', '/gaojing', {
        'mingcheng': 'SDK 演示告警', 'zhibiao': 'yichang_renwu',
        'bijiao': '>=', 'yuzhi': 0, 'jibie': 'info'})
    jieguo = sd.qingqiu('POST', '/gaojing/pinggu')
    print(f"告警评估触发 {jieguo['shu']} 条")

    weidu = sd.tongzhi_weidu()
    print('未读通知：', weidu)
    lie = sd.tongzhi_liechu()['items']
    for x in lie[:3]:
        print(f"  [{x['leixing']}] {x['biaoti']}：{x['neirong']}")


if __name__ == '__main__':
    main()

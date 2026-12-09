"""示例 4：批量创建任务并汇总结果，演示 SDK 的脚本化用法。

运行前先启动平台。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sdk import PingtaiSdk  # noqa: E402

URL = 'http://127.0.0.1:8000'

# 用不同轮数做一组对比
ZIDIAN = [(2, 0.5, 2.0), (3, 0.5, 2.0), (4, 0.4, 2.0)]


def main():
    sd = PingtaiSdk(URL)
    sd.denglu('shiyong1', '123456')
    shuju = [x['id'] for x in sd.shuju_diedai()
             if x['zhuangtai'] == 'yijiaoyan'][:2]
    if len(shuju) < 2:
        print('可用数据集不足两个')
        return

    renwu_list = []
    for lunshu, eps, shangxian in ZIDIAN:
        r = sd.renwu_chuangjian(
            f'批量对比-{lunshu}轮', shuju, lunshu=lunshu,
            yinsipi=eps, shangxian=shangxian)
        renwu_list.append(r['id'])
        print(f"创建任务 #{r['id']}：{lunshu} 轮，ε={eps}")

    for rid in renwu_list:
        sd.renwu_qidong(rid)

    print('\n等待全部完成…')
    jieguo = []
    for rid in renwu_list:
        renwu = sd.renwu_deng(rid, chaoshi=120)
        quxian = sd.renwu_quxian(rid)
        zuihou = quxian['rounds'][-1] if quxian['rounds'] else {}
        jieguo.append({
            'id': rid, 'zhuangtai': renwu['zhuangtai'],
            'lunshu': len(quxian['rounds']),
            'zhunquelv': zuihou.get('zhunquelv', 0),
        })
        sd.shiyan_chuangjian(
            f'批量对比-{rid}', {'lunshu': renwu['lunshu']},
            {'zhunquelv': zuihou.get('zhunquelv', 0)}, 'sdk-batch')

    print(f"{'任务':<6}{'状态':<10}{'轮数':<6}{'准确率':<8}")
    for x in jieguo:
        print(f"{x['id']:<6}{x['zhuangtai']:<10}{x['lunshu']:<6}"
              f"{x['zhunquelv']:<8.4f}")


if __name__ == '__main__':
    main()

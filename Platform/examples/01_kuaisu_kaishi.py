"""示例 1：登录、查看数据集、创建并启动训练任务，等待完成后查看结果。

运行前先启动平台：cd Platform && python main.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sdk import PingtaiSdk  # noqa: E402

URL = 'http://127.0.0.1:8000'


def main():
    sd = PingtaiSdk(URL)
    yonghu = sd.denglu('shiyong1', '123456')
    print('登录成功：', yonghu['user']['yonghuming'])

    shuju = list(sd.shuju_diedai())
    print(f'可见数据集 {len(shuju)} 个：')
    for x in shuju[:5]:
        print(f"  #{x['id']} {x['mingcheng']}（{x['yangben_shu']} 条，{x['zhuangtai']}）")

    ke_yong = [x['id'] for x in shuju if x['zhuangtai'] == 'yijiaoyan'][:2]
    if len(ke_yong) < 2:
        print('可用数据集不足两个')
        return
    renwu = sd.renwu_chuangjian('SDK 快速开始', ke_yong, lunshu=3,
                                yinsipi=0.5, shangxian=2.0)
    print('创建任务：', renwu['id'])
    sd.renwu_qidong(renwu['id'])
    print('已启动，等待完成…')
    renwu = sd.renwu_deng(renwu['id'], chaoshi=60)
    print('最终状态：', renwu['zhuangtai'])

    quxian = sd.renwu_quxian(renwu['id'])
    for x in quxian['rounds']:
        print(f"  第 {x['lunci']} 轮  损失 {x['sunshi']:.4f}  "
              f"准确率 {x['zhunquelv']:.4f}")

    jieguo = sd.renwu_pinggu(renwu['id'])
    print('离线评估准确率：', jieguo['zhunquelv'])


if __name__ == '__main__':
    main()

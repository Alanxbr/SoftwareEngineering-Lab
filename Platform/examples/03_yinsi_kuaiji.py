"""示例 3：查看隐私预算与 RDP 会计报告。

运行前先启动平台，并确保至少有一个已完成任务。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sdk import PingtaiSdk  # noqa: E402

URL = 'http://127.0.0.1:8000'


def main():
    sd = PingtaiSdk(URL)
    sd.denglu('shiyong1', '123456')
    wancheng = sd.renwu_liechu('yiwancheng')['items']
    if not wancheng:
        print('没有已完成任务，请先运行示例 1')
        return
    rid = wancheng[0]['id']
    yusuan = sd.renwu_yinsi(rid)
    print(f'任务 {rid} 已用预算 {yusuan["leiji_eps"]} / 上限 {yusuan["shangxian"]}')

    baogao = sd.renwu_kuaiji(rid)
    print(f'每轮 ε = {baogao["meilun_eps"]}，共 {baogao["lunshu"]} 轮')
    print(f'顺序组合 ε = {baogao["jiancheng_eps"]}')
    print(f'RDP 上界 ε = {baogao["rdp_eps"]}（δ={baogao["delta"]}，'
          f'α={baogao["zuiyou_alpha"]}）')
    print('α 曲线（前 5 项）：')
    for x in baogao['quxian'][:5]:
        print(f"  α={x['alpha']:<5} RDP={x['rdp']:.4f}  折算 ε={x['dp_eps']:.4f}")


if __name__ == '__main__':
    main()

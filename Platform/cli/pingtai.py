"""隐私计算平台命令行客户端。

用法（在 Platform 目录下）：
    python -m cli.pingtai login --user admin --password admin123
    python -m cli.pingtai datasets list
    python -m cli.pingtai tasks create --name 演示 --rounds 3 --datasets 1,2
    python -m cli.pingtai tasks start 1
    python -m cli.pingtai client params 1
    python -m cli.pingtai client submit 1 --file gengxin.json
    python -m cli.pingtai privacy 1

只依赖标准库，适合在服务器或实验机上快速验证接口。
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

PEIZHI_LUJING = Path.home() / '.pingtai_cli.json'
MO_REN_URL = 'http://127.0.0.1:8000'


class PingtaiCuowu(Exception):
    def __init__(self, code: int, message: str, http: int = 0):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http = http


class Kehu:
    def __init__(self, fuwu_url: str = MO_REN_URL, token: str = '',
                 shua_xin: str = '', peizhi_lujing: Path | None = None):
        self.fuwu_url = fuwu_url.rstrip('/')
        self.token = token
        self.shua_xin = shua_xin
        self.peizhi_lujing = peizhi_lujing or PEIZHI_LUJING

    # ------------------------------------------------------------ 配置
    def zairu(self) -> 'Kehu':
        if self.peizhi_lujing.exists():
            try:
                xiang = json.loads(self.peizhi_lujing.read_text(encoding='utf-8'))
            except (OSError, json.JSONDecodeError):
                xiang = {}
            self.fuwu_url = xiang.get('fuwu_url', self.fuwu_url).rstrip('/')
            self.token = xiang.get('token', self.token)
            self.shua_xin = xiang.get('shua_xin', self.shua_xin)
        return self

    def baocun(self) -> None:
        self.peizhi_lujing.write_text(json.dumps({
            'fuwu_url': self.fuwu_url,
            'token': self.token,
            'shua_xin': self.shua_xin,
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        try:
            self.peizhi_lujing.chmod(0o600)
        except OSError:
            pass

    # ------------------------------------------------------------ 请求
    def qingqiu(self, fangfa: str, lujing: str, shuju=None,
                renzheng: bool = True, chaoshi: float = 15.0) -> dict:
        url = self.fuwu_url + lujing
        ti = None
        tou = {'Accept': 'application/json'}
        if shuju is not None:
            ti = json.dumps(shuju, ensure_ascii=False).encode('utf-8')
            tou['Content-Type'] = 'application/json'
        if renzheng and self.token:
            tou['Authorization'] = 'Bearer ' + self.token
        qingqiu = urllib.request.Request(url, data=ti, headers=tou,
                                          method=fangfa.upper())
        try:
            with urllib.request.urlopen(qingqiu, timeout=chaoshi) as f:
                wen = f.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            wen = e.read().decode('utf-8', errors='replace')
            try:
                xiang = json.loads(wen)
            except json.JSONDecodeError:
                raise PingtaiCuowu(5000, wen[:200] or 'HTTP 错误', e.code)
            raise PingtaiCuowu(xiang.get('code', 5000),
                               xiang.get('message', '请求失败'), e.code)
        except urllib.error.URLError as e:
            raise PingtaiCuowu(5001, f'无法连接服务：{e.reason}')
        try:
            xiang = json.loads(wen)
        except json.JSONDecodeError:
            raise PingtaiCuowu(5000, '响应不是合法 JSON')
        if xiang.get('code') != 0:
            raise PingtaiCuowu(xiang.get('code', 5000),
                               xiang.get('message', '请求失败'))
        return xiang.get('data')

    def qingqiu_zidong(self, fangfa: str, lujing: str, shuju=None) -> dict:
        """访问令牌过期时用刷新令牌续期并重试一次。"""
        try:
            return self.qingqiu(fangfa, lujing, shuju)
        except PingtaiCuowu as e:
            if e.http != 401 or not self.shua_xin:
                raise
            self.shuaxin()
            return self.qingqiu(fangfa, lujing, shuju)

    # ------------------------------------------------------------ 认证
    def denglu(self, yonghuming: str, mima: str) -> dict:
        shuju = self.qingqiu('POST', '/yonghu/denglu',
                             {'yonghuming': yonghuming, 'mima': mima},
                             renzheng=False)
        self.token = shuju['token']
        self.shua_xin = shuju.get('shua_xin', '')
        self.baocun()
        return shuju

    def shuaxin(self) -> dict:
        if not self.shua_xin:
            raise PingtaiCuowu(4010, '没有刷新令牌，请重新登录')
        shuju = self.qingqiu('POST', '/yonghu/shuaxin',
                             {'shua_xin': self.shua_xin}, renzheng=False)
        self.token = shuju['token']
        self.shua_xin = shuju.get('shua_xin', self.shua_xin)
        self.baocun()
        return shuju

    def tuichu(self) -> None:
        if self.shua_xin:
            try:
                self.qingqiu('POST', '/yonghu/tuichu',
                             {'shua_xin': self.shua_xin}, renzheng=False)
            except PingtaiCuowu:
                pass
        self.token = ''
        self.shua_xin = ''
        self.baocun()

    def wo(self) -> dict:
        return self.qingqiu_zidong('GET', '/yonghu/wo')

    # ------------------------------------------------------------ 业务
    def shuju_liebiao(self, ye: int = 1, meiye: int = 50) -> dict:
        return self.qingqiu_zidong(
            'GET', f'/shuju?ye={ye}&meiye={meiye}')

    def shuju_dengji(self, mingcheng: str, yangben: int, ziduan: list[str],
                     geshi: str = 'csv', daxiao: int = 1024) -> dict:
        return self.qingqiu_zidong('POST', '/shuju', {
            'mingcheng': mingcheng, 'geshi': geshi, 'daxiao': daxiao,
            'yangben_shu': yangben, 'ziduan': ziduan})

    def shuju_guandao(self, lujing: str, geshi: str = 'csv',
                      biaozhunhua: str = 'zscore') -> dict:
        return self.qingqiu_zidong('POST', '/shuju/pipeline', {
            'lujing': lujing, 'geshi': geshi, 'biaozhunhua': biaozhunhua})

    def renwu_liebiao(self, zhuangtai: str = '', ye: int = 1) -> dict:
        return self.qingqiu_zidong(
            'GET', f'/xunlian?zhuangtai={zhuangtai}&ye={ye}')

    def renwu_chuangjian(self, mingcheng: str, shujuji: list[int],
                         lunshu: int = 3, yinsipi: float = 0.5,
                         shangxian: float = 2.0, moshi: str = 'moni',
                         moxing: str = 'mlp_8_16_2') -> dict:
        return self.qingqiu_zidong('POST', '/xunlian', {
            'mingcheng': mingcheng, 'lunshu': lunshu,
            'piliang_daxiao': 16, 'xuexilv': 0.05, 'yinsipi': yinsipi,
            'jiancai_yuzhi': 1.0, 'yusuan_shangxian': shangxian,
            'yunxing_moshi': moshi, 'moxing_leixing': moxing,
            'canjia': [{'shujuji_id': x} for x in shujuji]})

    def renwu_xiangqing(self, renwu_id: int) -> dict:
        return self.qingqiu_zidong('GET', f'/xunlian/{renwu_id}')

    def renwu_qidong(self, renwu_id: int) -> dict:
        return self.qingqiu_zidong('POST', f'/xunlian/{renwu_id}/qidong')

    def renwu_quxian(self, renwu_id: int) -> dict:
        return self.qingqiu_zidong('GET', f'/xunlian/{renwu_id}/quxian')

    def renwu_yinsi(self, renwu_id: int) -> dict:
        return self.qingqiu_zidong('GET', f'/xunlian/{renwu_id}/yinsi')

    def renwu_kuaiji(self, renwu_id: int) -> dict:
        return self.qingqiu_zidong('GET', f'/xunlian/{renwu_id}/yinsi/kuaiji')

    def kehuduan_renwu(self) -> list:
        return self.qingqiu_zidong('GET', '/kehuduan/renwu')

    def kehuduan_canshu(self, renwu_id: int) -> dict:
        return self.qingqiu_zidong('GET', f'/kehuduan/renwu/{renwu_id}')

    def kehuduan_tijiao(self, renwu_id: int, gengxin: list[float],
                        yangben: int, lunci: int) -> dict:
        return self.qingqiu_zidong('POST', f'/kehuduan/renwu/{renwu_id}/tijiao', {
            'lunci_hao': lunci, 'gengxin': gengxin,
            'yangben_shu': yangben})

    def yonghu_liebiao(self) -> dict:
        return self.qingqiu_zidong('GET', '/guanli/yonghu')

    def yonghu_zhuangtai(self, yonghu_id: int, zhuangtai: str) -> dict:
        return self.qingqiu_zidong('PATCH', f'/yonghu/{yonghu_id}/zhuangtai',
                                   {'zhuangtai': zhuangtai})

    def rizhi(self, leixing: str = '', jieguo: str = '') -> dict:
        return self.qingqiu_zidong(
            'GET', f'/guanli/rizhi?leixing={leixing}&jieguo={jieguo}')

    def peizhi(self) -> list:
        return self.qingqiu_zidong('GET', '/xitong/peizhi')

    def peizhi_gengxin(self, jian: str, zhi: str) -> dict:
        return self.qingqiu_zidong('PATCH', f'/xitong/peizhi/{jian}',
                                   {'zhi': zhi})


def _dayin_biaoge(hang: list[list], tou: list[str]) -> None:
    kuandu = [len(str(x)) for x in tou]
    for h in hang:
        for i, x in enumerate(h):
            kuandu[i] = max(kuandu[i], len(str(x)))
    fenge = '  '.join('-' * w for w in kuandu)
    print('  '.join(str(x).ljust(kuandu[i]) for i, x in enumerate(tou)))
    print(fenge)
    for h in hang:
        print('  '.join(str(x).ljust(kuandu[i]) for i, x in enumerate(h)))


def cmd_login(kehu: Kehu, args) -> int:
    shuju = kehu.denglu(args.user, args.password)
    print(f"登录成功：{shuju['user']['yonghuming']}（{shuju['user']['jiaose']}）")
    return 0


def cmd_logout(kehu: Kehu, args) -> int:
    kehu.tuichu()
    print('已退出登录')
    return 0


def cmd_whoami(kehu: Kehu, args) -> int:
    yonghu = kehu.wo()
    print(f"{yonghu['yonghuming']}  角色 {yonghu['jiaose']}  状态 {yonghu['zhuangtai']}")
    return 0


def cmd_datasets_list(kehu: Kehu, args) -> int:
    jieguo = kehu.shuju_liebiao(args.page, args.size)
    hang = [[x['id'], x['mingcheng'], x['yangben_shu'], x['zhuangtai'],
             x.get('tigongfang_ming', '')] for x in jieguo['items']]
    _dayin_biaoge(hang, ['ID', '名称', '样本数', '状态', '提供方'])
    print(f"共 {jieguo['total']} 条")
    return 0


def cmd_datasets_register(kehu: Kehu, args) -> int:
    jieguo = kehu.shuju_dengji(args.name, args.samples, args.fields.split(','),
                                args.format)
    print(f"登记成功：数据集 {jieguo['id']}")
    return 0


def cmd_datasets_pipeline(kehu: Kehu, args) -> int:
    jieguo = kehu.shuju_guandao(args.path, args.format, args.scale)
    print(json.dumps(jieguo['pingfen'], ensure_ascii=False))
    print(f"样本 {jieguo['qingxi']['yangben_hou']}，"
          f"缺失 {jieguo['zhiliang']['queshi_lv']:.2%}")
    return 0


def cmd_tasks_list(kehu: Kehu, args) -> int:
    jieguo = kehu.renwu_liebiao(args.status)
    hang = [[x['id'], x['mingcheng'], x['zhuangtai'], x['lunshu'],
             x.get('dangqian_lunci', 0)] for x in jieguo['items']]
    _dayin_biaoge(hang, ['ID', '名称', '状态', '总轮数', '当前轮'])
    return 0


def cmd_tasks_create(kehu: Kehu, args) -> int:
    shujuji = [int(x) for x in args.datasets.split(',') if x.strip()]
    jieguo = kehu.renwu_chuangjian(args.name, shujuji, args.rounds,
                                   args.epsilon, args.budget, args.mode,
                                   args.model)
    print(f"任务创建成功：{jieguo['id']}")
    return 0


def cmd_tasks_start(kehu: Kehu, args) -> int:
    jieguo = kehu.renwu_qidong(args.id)
    print(f"任务 {jieguo['id']} 状态：{jieguo['zhuangtai']}")
    return 0


def cmd_tasks_show(kehu: Kehu, args) -> int:
    jieguo = kehu.renwu_xiangqing(args.id)
    print(f"任务 {jieguo['id']} {jieguo['mingcheng']}：{jieguo['zhuangtai']}，"
          f"进度 {jieguo['jindu']:.0%}")
    for x in jieguo.get('lunci', []):
        print(f"  第 {x['lunci_hao']} 轮  损失 {x['sunshi']:.4f}  "
              f"准确率 {x['zhunquelv']:.4f}")
    return 0


def cmd_tasks_curve(kehu: Kehu, args) -> int:
    jieguo = kehu.renwu_quxian(args.id)
    hang = [[x['lunci'], x['sunshi'], x['zhunquelv'], x['haoshi']]
            for x in jieguo['rounds']]
    _dayin_biaoge(hang, ['轮次', '损失', '准确率', '耗时'])
    return 0


def cmd_privacy(kehu: Kehu, args) -> int:
    jieguo = kehu.renwu_kuaiji(args.id)
    print(f"任务 {jieguo['renwu_id']}：每轮 ε={jieguo['meilun_eps']}，"
          f"轮数 {jieguo['lunshu']}")
    print(f"顺序组合 ε={jieguo['jiancheng_eps']}；"
          f"RDP 上界 ε={jieguo['rdp_eps']}（δ=1e-5，α={jieguo['zuiyou_alpha']}）")
    return 0


def cmd_client_tasks(kehu: Kehu, args) -> int:
    hang = [[x['id'], x['mingcheng'], x['zhuangtai'], x['dangqian_lunci']]
            for x in kehu.kehuduan_renwu()]
    _dayin_biaoge(hang, ['ID', '名称', '状态', '当前轮'])
    return 0


def cmd_client_params(kehu: Kehu, args) -> int:
    jieguo = kehu.kehuduan_canshu(args.id)
    print(f"任务 {jieguo['renwu_id']} 第 {jieguo['dangqian_lunci']} 轮，"
          f"参数维度 {len(jieguo['canshu'])}")
    print(f"学习率 {jieguo['xuexilv']}，批大小 {jieguo['piliang_daxiao']}，"
          f"ε={jieguo['yinsipi']}")
    return 0


def cmd_client_submit(kehu: Kehu, args) -> int:
    try:
        gengxin = json.loads(Path(args.file).read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as e:
        print(f'读取更新文件失败：{e}', file=sys.stderr)
        return 2
    if isinstance(gengxin, dict):
        gengxin = gengxin.get('gengxin', [])
    jieguo = kehu.kehuduan_tijiao(args.id, gengxin, args.samples, args.round)
    print(f"提交成功：{jieguo['zhuangtai']}")
    return 0


def cmd_users_list(kehu: Kehu, args) -> int:
    jieguo = kehu.yonghu_liebiao()
    hang = [[x['id'], x['yonghuming'], x['jiaose'], x['zhuangtai']]
            for x in jieguo['items']]
    _dayin_biaoge(hang, ['ID', '用户名', '角色', '状态'])
    return 0


def cmd_users_set(kehu: Kehu, args) -> int:
    kehu.yonghu_zhuangtai(args.id, args.state)
    print(f"用户 {args.id} 状态已改为 {args.state}")
    return 0


def cmd_logs(kehu: Kehu, args) -> int:
    jieguo = kehu.rizhi(args.type, args.result)
    for x in jieguo['items'][:20]:
        print(f"{x['rizhi_shijian']}  {x['caozuo_leixing']}  "
              f"{x['jieguo']}  {x['xiangqing'][:60]}")
    print(f"共 {jieguo['total']} 条")
    return 0


def cmd_config(kehu: Kehu, args) -> int:
    if args.key:
        kehu.peizhi_gengxin(args.key, args.value)
        print(f'{args.key} 已更新为 {args.value}')
        return 0
    for x in kehu.peizhi():
        print(f"{x['jian']} = {x['zhi']}  ({x['shuoming']})")
    return 0


def jian_gou(fu: argparse.ArgumentParser) -> None:
    fu.add_argument('--url', default=None, help='服务地址')


def goujian_jiexiqi() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog='pingtai', description='隐私计算平台客户端')
    p.add_argument('--url', default=None, help='服务地址，默认读取配置文件')
    zi = p.add_subparsers(dest='mingling', required=True)

    def jia(ming, fu, han):
        sp = zi.add_parser(ming)
        sp.set_defaults(han=han)
        jian_gou(sp)
        return sp

    sp = jia('login', None, cmd_login)
    sp.add_argument('--user', required=True)
    sp.add_argument('--password', required=True)
    jia('logout', None, cmd_logout)
    jia('whoami', None, cmd_whoami)

    shuju = zi.add_parser('datasets').add_subparsers(dest='zi', required=True)
    sp = shuju.add_parser('list'); sp.set_defaults(han=cmd_datasets_list)
    sp.add_argument('--page', type=int, default=1)
    sp.add_argument('--size', type=int, default=20)
    sp = shuju.add_parser('register'); sp.set_defaults(han=cmd_datasets_register)
    sp.add_argument('--name', required=True)
    sp.add_argument('--samples', type=int, required=True)
    sp.add_argument('--fields', required=True, help='逗号分隔的字段名')
    sp.add_argument('--format', default='csv')
    sp = shuju.add_parser('pipeline'); sp.set_defaults(han=cmd_datasets_pipeline)
    sp.add_argument('path')
    sp.add_argument('--format', default='csv')
    sp.add_argument('--scale', default='zscore')

    renwu = zi.add_parser('tasks').add_subparsers(dest='zi', required=True)
    sp = renwu.add_parser('list'); sp.set_defaults(han=cmd_tasks_list)
    sp.add_argument('--status', default='')
    sp = renwu.add_parser('create'); sp.set_defaults(han=cmd_tasks_create)
    sp.add_argument('--name', required=True)
    sp.add_argument('--datasets', required=True, help='逗号分隔的数据集 ID')
    sp.add_argument('--rounds', type=int, default=3)
    sp.add_argument('--epsilon', type=float, default=0.5)
    sp.add_argument('--budget', type=float, default=2.0)
    sp.add_argument('--mode', default='moni', choices=['moni', 'zhenshi'])
    sp.add_argument('--model', default='mlp_8_16_2')
    sp = renwu.add_parser('start'); sp.set_defaults(han=cmd_tasks_start)
    sp.add_argument('id', type=int)
    sp = renwu.add_parser('show'); sp.set_defaults(han=cmd_tasks_show)
    sp.add_argument('id', type=int)
    sp = renwu.add_parser('curve'); sp.set_defaults(han=cmd_tasks_curve)
    sp.add_argument('id', type=int)

    sp = jia('privacy', None, cmd_privacy)
    sp.add_argument('id', type=int)

    ke = zi.add_parser('client').add_subparsers(dest='zi', required=True)
    sp = ke.add_parser('tasks'); sp.set_defaults(han=cmd_client_tasks)
    sp = ke.add_parser('params'); sp.set_defaults(han=cmd_client_params)
    sp.add_argument('id', type=int)
    sp = ke.add_parser('submit'); sp.set_defaults(han=cmd_client_submit)
    sp.add_argument('id', type=int)
    sp.add_argument('--file', required=True)
    sp.add_argument('--samples', type=int, default=0)
    sp.add_argument('--round', type=int, default=1)

    yh = zi.add_parser('users').add_subparsers(dest='zi', required=True)
    sp = yh.add_parser('list'); sp.set_defaults(han=cmd_users_list)
    sp = yh.add_parser('set'); sp.set_defaults(han=cmd_users_set)
    sp.add_argument('id', type=int)
    sp.add_argument('--state', default='tingyong',
                    choices=['zhengchang', 'tingyong'])

    sp = jia('logs', None, cmd_logs)
    sp.add_argument('--type', default='')
    sp.add_argument('--result', default='')

    sp = jia('config', None, cmd_config)
    sp.add_argument('--key', default='')
    sp.add_argument('--value', default='')
    return p


def main(argv=None) -> int:
    jiexi = goujian_jiexiqi()
    args = jiexi.parse_args(argv)
    kehu = Kehu().zairu()
    if getattr(args, 'url', None):
        kehu.fuwu_url = args.url.rstrip('/')
    try:
        return args.han(kehu, args)
    except PingtaiCuowu as e:
        print(f'错误 [{e.code}]：{e.message}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

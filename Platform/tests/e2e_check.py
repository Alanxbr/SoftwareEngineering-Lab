# -*- coding: utf-8 -*-
"""端到端检查：用无头 Chrome 登录并逐页确认渲染、收集脚本异常。

用法（服务已在 127.0.0.1:8000 启动）：
    python tests/e2e_check.py

依赖：本机安装 Chrome；Python 包 websocket-client。
"""

import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket

CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
PORT = 9337
BASE = 'http://127.0.0.1:8000'

YEMIAN = [
    ('/dashboard', '工作台'),
    ('/tasks', '训练任务'),
    ('/datasets', '数据集'),
    ('/models', '模型对比'),
    ('/privacy', '隐私报表'),
    ('/evaluation', '模型评估'),
    ('/versions', '模型版本'),
    ('/templates', '任务模板'),
    ('/experiments', '实验跟踪'),
    ('/contracts', '数据契约'),
    ('/notifications', '通知中心'),
    ('/inference', '模型推理'),
    ('/reports', '训练报告'),
    ('/compare', '任务对比'),
    ('/uploads', '数据文件'),
    ('/batch', '批量操作'),
    ('/admin/users', '用户管理'),
    ('/admin/logs', '系统日志'),
    ('/admin/config', '系统配置'),
    ('/admin/schedule', '调度面板'),
    ('/admin/alerts', '告警规则'),
    ('/admin/audit', '审计日志'),
    ('/admin/diagnose', '系统诊断'),
    ('/admin/notice-templates', '通知模板'),
    ('/help', '帮助中心'),
]


class Cdp:
    def __init__(self, url):
        self.ws = websocket.create_connection(url, timeout=20)
        self.n = 0
        self.yichang = []

    def fa(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': method,
                                 'params': params}))
        while True:
            xiaoxi = json.loads(self.ws.recv())
            if xiaoxi.get('method') in ('Runtime.exceptionThrown',
                                        'Log.entryAdded'):
                self.yichang.append(xiaoxi)
            if xiaoxi.get('id') == self.n:
                return xiaoxi.get('result', {})

    def eval(self, expr, await_promise=False):
        r = self.fa('Runtime.evaluate', expression=expr, returnByValue=True,
                    awaitPromise=await_promise)
        return r.get('result', {}).get('value')


def main():
    if not Path(CHROME).exists():
        raise SystemExit('未找到 Chrome，跳过端到端检查')
    mulu = tempfile.mkdtemp(prefix='chrome_e2e_')
    proc = subprocess.Popen([
        CHROME, '--headless=new', '--disable-gpu', '--no-first-run',
        '--remote-debugging-port=%d' % PORT, '--user-data-dir=' + mulu,
        'about:blank',
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(
                    'http://127.0.0.1:%d/json/version' % PORT, timeout=1)
                break
            except Exception:
                time.sleep(0.25)
        else:
            raise SystemExit('Chrome 未启动')
        req = urllib.request.Request(
            'http://127.0.0.1:%d/json/new?about:blank' % PORT, method='PUT')
        target = json.load(urllib.request.urlopen(req, timeout=5))
        cdp = Cdp(target['webSocketDebuggerUrl'])
        cdp.fa('Runtime.enable')
        cdp.fa('Log.enable')
        cdp.fa('Page.enable')
        cdp.fa('Page.navigate', url=BASE + '/')
        for _ in range(60):
            if cdp.eval("document.readyState === 'complete' && "
                        "!!document.getElementById('app')"):
                break
            time.sleep(0.25)
        time.sleep(1.0)
        cdp.eval(
            "fetch('/yonghu/denglu',{method:'POST',"
            "headers:{'Content-Type':'application/json'},"
            "body:JSON.stringify({yonghuming:'admin',mima:'admin123'})})"
            '.then(r=>r.json()).then(b=>{'
            "localStorage.setItem('pingtai_token',b.data.token);"
            "localStorage.setItem('pingtai_yonghu',"
            'JSON.stringify(b.data.user));return b.code;})',
            await_promise=True)
        cdp.eval('location.reload()')
        time.sleep(1.5)

        shibai = []
        for lujing, guanjian in YEMIAN:
            cdp.fa('Page.navigate', url=BASE + '/#' + lujing)
            wenben = ''
            for _ in range(40):
                time.sleep(0.25)
                wenben = cdp.eval('document.body.innerText') or ''
                if guanjian in wenben:
                    break
            if guanjian not in wenben:
                shibai.append((lujing, guanjian))
        print(f'检查 {len(YEMIAN)} 个页面，失败 {len(shibai)} 个')
        for x in shibai:
            print('  未渲染：', x)
        print('脚本/网络异常数量：', len(cdp.yichang))
        for e in cdp.yichang[:5]:
            print('  ', json.dumps(e, ensure_ascii=False)[:200])
        if shibai or cdp.yichang:
            sys.exit(1)
    finally:
        proc.terminate()


if __name__ == '__main__':
    main()

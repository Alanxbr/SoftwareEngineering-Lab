# -*- coding: utf-8 -*-
"""性能基准：启动临时服务，测接口延迟、训练耗时与并发吞吐。

用法（在 Platform 目录下）：
    python tests/performance_check.py

输出关键指标的 P50/P95 与并发 QPS，便于写进实验报告。
"""

import json
import os
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

JIEGEN = Path(__file__).resolve().parents[1]
DUANKOU = 8013
URL = f'http://127.0.0.1:{DUANKOU}'


def qingqiu(fangfa, lujing, shuju=None, token='', chaoshi=10):
    tou = {'Accept': 'application/json'}
    ti = None
    if shuju is not None:
        ti = json.dumps(shuju, ensure_ascii=False).encode('utf-8')
        tou['Content-Type'] = 'application/json'
    if token:
        tou['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(URL + lujing, data=ti, headers=tou,
                                 method=fangfa)
    with urllib.request.urlopen(req, timeout=chaoshi) as f:
        return json.loads(f.read().decode('utf-8'))['data']


def jishi(fu, ci=20):
    haoshi = []
    for _ in range(ci):
        t0 = time.perf_counter()
        fu()
        haoshi.append((time.perf_counter() - t0) * 1000)
    haoshi.sort()
    return {
        'ci': ci,
        'p50': round(statistics.median(haoshi), 2),
        'p95': round(haoshi[int(len(haoshi) * 0.95) - 1], 2),
        'zuida': round(max(haoshi), 2),
        'junzhi': round(statistics.mean(haoshi), 2),
    }


def bingfa_ceshi(fu, xiancheng=20, mei=10):
    jieguo = []
    suo = threading.Lock()

    def gongzuo():
        for _ in range(mei):
            t0 = time.perf_counter()
            fu()
            with suo:
                jieguo.append((time.perf_counter() - t0) * 1000)

    t0 = time.perf_counter()
    huan = [threading.Thread(target=gongzuo) for _ in range(xiancheng)]
    for t in huan:
        t.start()
    for t in huan:
        t.join()
    zong = time.perf_counter() - t0
    jieguo.sort()
    return {
        'qingqiu_shu': len(jieguo),
        'zong_miao': round(zong, 3),
        'qps': round(len(jieguo) / zong, 1),
        'p50': round(statistics.median(jieguo), 2),
        'p95': round(jieguo[int(len(jieguo) * 0.95) - 1], 2),
    }


def main():
    mulu = tempfile.mkdtemp(prefix='pingtai_xingneng_')
    huanjing = dict(os.environ, PINGTAI_SHUJU=mulu, PYTHONIOENCODING='utf-8',
                    PINGTAI_ZIDONG_DIAODU='0')
    fuwu = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1',
         '--port', str(DUANKOU), '--log-level', 'warning'],
        cwd=str(JIEGEN), env=huanjing,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    baogao = {}
    try:
        for _ in range(120):
            try:
                qingqiu('GET', '/xitong/jiankang')
                break
            except Exception:
                time.sleep(0.25)
        else:
            raise SystemExit('服务未启动')

        token = qingqiu('POST', '/yonghu/denglu',
                        {'yonghuming': 'admin', 'mima': 'admin123'})['token']
        baogao['denglu'] = jishi(lambda: qingqiu(
            'POST', '/yonghu/denglu',
            {'yonghuming': 'admin', 'mima': 'admin123'}))

        baogao['shuju_liebiao'] = jishi(lambda: qingqiu(
            'GET', '/shuju?ye=1&meiye=50', token=token))
        baogao['renwu_liebiao'] = jishi(lambda: qingqiu(
            'GET', '/xunlian?ye=1&meiye=20', token=token))
        baogao['zonglan'] = jishi(lambda: qingqiu(
            'GET', '/zonglan', token=token))
        baogao['xitong_xinxi'] = jishi(lambda: qingqiu('GET', '/xitong/xinxi',
                                                     token=token))

        # 训练耗时：3 轮模拟训练
        shujuji = [x['id'] for x in qingqiu(
            'GET', '/shuju?ye=1&meiye=2', token=token)['items']]
        t0 = time.perf_counter()
        renwu = qingqiu('POST', '/xunlian', {
            'mingcheng': '性能基准任务', 'lunshu': 3, 'piliang_daxiao': 16,
            'xuexilv': 0.05, 'yinsipi': 0.5, 'jiancai_yuzhi': 1.0,
            'yusuan_shangxian': 2.0, 'yunxing_moshi': 'moni',
            'canjia': [{'shujuji_id': x} for x in shujuji]}, token=token)
        qingqiu('POST', f"/xunlian/{renwu['id']}/qidong", token=token)
        for _ in range(600):
            zt = qingqiu('GET', f"/xunlian/{renwu['id']}",
                         token=token)['zhuangtai']
            if zt in ('yiwancheng', 'yichang'):
                break
            time.sleep(0.1)
        baogao['xunlian_3lun_miao'] = round(time.perf_counter() - t0, 3)
        baogao['pinggu'] = jishi(lambda: qingqiu(
            'GET', f"/xunlian/{renwu['id']}/pinggu", token=token))

        baogao['bingfa'] = bingfa_ceshi(
            lambda: qingqiu('GET', '/shuju?ye=1&meiye=10', token=token))
    finally:
        fuwu.terminate()
        print(json.dumps(baogao, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

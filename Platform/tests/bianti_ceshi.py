# -*- coding: utf-8 -*-
"""变异测试：向实现注入缺陷，验证用例能否抓住。

用法（在 Platform 目录下）：
    python tests/bianti_ceshi.py

每个变异只改一处源码，运行对应测试模块，随后在 finally 中恢复原文。
测试失败说明缺陷被用例抓住；仍然通过说明用例存在盲区。
输出为 Markdown 表格，可直接粘贴进实验报告。
"""

import os
import subprocess
import sys
from pathlib import Path

PT = Path(__file__).resolve().parents[1]

# (编号, 文件, 原片段, 变异片段, 测试模块, 注入的缺陷)
BIANTI = [
    ('M-01', 'backend/services/yinsi_fuwu.py',
     'return (xiangliang * (jiancai_yuzhi / fanshu)).tolist()',
     'return (xiangliang * jiancai_yuzhi).tolist()',
     'tests.test_yinsi', '裁剪不按比例缩放'),
    ('M-02', 'backend/services/yinsi_fuwu.py',
     'if leiji_eps + benlun_eps > shangxian + 1e-9:',
     'if leiji_eps + benlun_eps >= shangxian:',
     'tests.test_yinsi', '预算刚好用完时误判超限'),
    ('M-03', 'backend/services/yinsi_fuwu.py',
     'math.floor(float(yusuan_shangxian) / float(yinsipi) + 1e-9)',
     'math.ceil(float(yusuan_shangxian) / float(yinsipi) + 1e-9)',
     'tests.test_yinsi', '可训练轮数改为向上取整'),
    ('M-04', 'backend/federated/xietiao.py',
     "leiji += xiangliang * quanzhong.get(int(g['yonghu_id']), 0)",
     'leiji += xiangliang',
     'tests.test_xietiao', '聚合不再按样本数加权'),
    ('M-05', 'backend/deps.py',
     "if yonghu['zhuangtai'] != 'zhengchang':", 'if False:',
     'tests.test_zhuhe', '停用账号仍可通过鉴权'),
    ('M-06', 'backend/services/shuju_fuwu.py',
     "if yonghu['jiaose'] not in (JIAOSE_TIGONGFANG, JIAOSE_GUANLIYUAN):",
     'if False:',
     'tests.test_shuju_fuwu', '去掉了登记数据集的角色限制'),
    ('M-07', 'backend/services/xunlian_fuwu.py',
     "if (yonghu['jiaose'] != JIAOSE_GUANLIYUAN\n            and int(renwu['chuangjianzhe_id']) != int(yonghu['id'])):",
     'if False:',
     'tests.test_xunlian', '非创建者也能启动任务'),
    ('M-08', 'backend/dao.py',
     'if len(jieshu) == 10:', 'if len(jieshu) == 999:',
     'tests.test_guanli', '日志结束日期不再补齐到 23:59:59'),
    ('M-09', 'backend/services/guanli_fuwu.py',
     'if lujing.parent != BEIFEN_MULU.resolve() or not lujing.exists():',
     'if not lujing.exists():',
     'tests.test_guanli', '备份下载允许目录穿越'),
    ('M-10', 'backend/security.py',
     'if len(mima) < 6:', 'if len(mima) <= 6:',
     'tests.test_bianjie.PeizhiAnquanTest', '6 位密码被误判过短'),
    ('M-11', 'backend/dao.py',
     'AND zhuangtai = ?', 'AND ? IS NOT NULL',
     'tests.test_bianjie.DaoBianjieTest', '条件迁移不再校验前置状态'),
    ('M-12', 'backend/services/kehuduan_fuwu.py',
     "yangben_shu = int(canjia['yangben_shu'])",
     'yangben_shu = int(shuru.yangben_shu)',
     'tests.test_kehuduan', '客户端自报样本数被采信'),
    ('M-13', 'backend/federated/xietiao.py',
     "if not renwu or renwu['zhuangtai'] in ('yiwancheng', 'yiquxiao'):",
     'if not renwu:',
     'tests.test_bianjie.XietiaoFengxianTest', '失败处理不再保护已结束任务'),
    ('M-14', 'backend/services/yonghu_fuwu.py',
     "if yonghu['zhuangtai'] != 'zhengchang':", 'if False:',
     'tests.test_yonghu', '停用账号仍能登录'),
    ('M-15', 'backend/services/shuju_fuwu.py',
     "    gongkai.pop('benzhi_lujing', None)\n", '',
     'tests.test_shuju_fuwu', '使用方能看到数据集本地路径'),
    ('M-16', 'backend/routers/xitong.py',
     "if jieguo.get('zhuangtai') != 'ok':", 'if False:',
     'tests.test_zhuhe', '数据库故障时健康检查仍返回正常'),
    ('M-17', 'backend/schemas.py',
     "if not all(c.isascii() and (c.isalnum() or c in '_-') for c in zhi):",
     "if not all(c.isalnum() or c in '_-' for c in zhi):",
     'tests.test_bianjie.SchemasBianjieTest', '用户名重新允许非 ASCII 字符'),
]


def pao_ceshi(mokuai):
    huanjing = dict(os.environ)
    huanjing['PYTHONIOENCODING'] = 'utf-8'
    jieguo = subprocess.run(
        [sys.executable, '-m', 'unittest', mokuai],
        cwd=str(PT), capture_output=True, text=True,
        encoding='utf-8', errors='replace', env=huanjing, timeout=600)
    return jieguo.returncode, (jieguo.stderr or '') + (jieguo.stdout or '')


if __name__ == '__main__':
    hang = ['| 编号 | 注入的缺陷 | 测试模块 | 结果 |',
            '| --- | --- | --- | --- |']
    for bian, wenjian, yuan, xin, ceshi, shuoming in BIANTI:
        lujing = PT / wenjian
        yuanshi = lujing.read_text(encoding='utf-8')
        if yuanshi.count(yuan) < 1:
            hang.append(f'| {bian} | {shuoming} | `{ceshi}` | 跳过（未匹配）|')
            print(bian, 'skip')
            continue
        try:
            lujing.write_text(yuanshi.replace(yuan, xin), encoding='utf-8')
            fanhui, _ = pao_ceshi(ceshi)
        finally:
            lujing.write_text(yuanshi, encoding='utf-8')
        jieguo = ('被抓住（用例失败）' if fanhui != 0
                  else '**存活（用例有盲区）**')
        hang.append(f'| {bian} | {shuoming} | `{ceshi}` | {jieguo} |')
        print(bian, 'killed' if fanhui != 0 else 'SURVIVED')
    print()
    print('\n'.join(hang))

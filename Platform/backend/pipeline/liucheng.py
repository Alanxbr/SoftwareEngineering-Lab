"""数据管道编排：读取 → 清洗 → 脱敏 → 标准化 → 质量报告。"""

from pathlib import Path

import numpy as np

from backend.pipeline.biaozhunhua import (MinMaxBiaozhunhua,
                                          ZScoreBiaozhunhua)
from backend.pipeline.duqu import du_csv, du_json
from backend.pipeline.qingxi import (baogao_qingxi, chuli_yichang, quchong,
                                     tianchong_queshi)
from backend.pipeline.zhiliang import pingfen, zhiliang_baogao


def du_wenjian(lujing, geshi: str = 'csv', biaoqian_lie: str = ''):
    geshi = (geshi or 'csv').lower()
    if geshi == 'csv':
        return du_csv(lujing, biaoqian_lie)
    if geshi == 'json':
        return du_json(lujing, biaoqian_lie or 'label')
    raise ValueError(f'暂不支持的格式：{geshi}')


def yunxing_liucheng(X, y, ziduan: list[str], peizhi: dict | None = None):
    """按配置执行清洗与标准化。

    支持的配置：
      tianchong: junzhi / zhongweishu / zhongshu / changliang / none
      yichang: iqr / 3sigma / none；yichang_celve: jieduan / shanchu
      quchong: True/False
      biaozhunhua: zscore / minmax / none
    """
    peizhi = peizhi or {}
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    X_yuan = X
    jilu = []

    fangshi = peizhi.get('tianchong', 'junzhi')
    if fangshi and fangshi != 'none':
        X, tian = tianchong_queshi(X, fangshi, peizhi.get('changliang', 0.0))
        jilu.append({'buzhou': 'tianchong', 'fangshi': fangshi,
                     'tianchong_zhi': {str(k): round(v, 6) for k, v in tian.items()}})

    yichang = peizhi.get('yichang', 'iqr')
    if yichang and yichang != 'none':
        celve = peizhi.get('yichang_celve', 'jieduan')
        X_xin = chuli_yichang(X, yichang, celve)
        if celve == 'shanchu':
            # 删除行时标签需要同步，用特征是否仍存在无法精确判定，
            # 这里用清洗前后的行数差给出提示，标签在调用方按需重读
            jilu.append({'buzhou': 'yichang', 'fangfa': yichang,
                         'celve': celve, 'shanchu_hang': int(len(X) - len(X_xin))})
            if len(X_xin) != len(y):
                raise ValueError('删除异常值行后标签无法对齐，请先自行对齐标签')
        else:
            jilu.append({'buzhou': 'yichang', 'fangfa': yichang,
                         'celve': celve})
        X = X_xin

    if peizhi.get('quchong'):
        X, y = quchong(X, y)
        jilu.append({'buzhou': 'quchong', 'yangben_shu': int(len(X))})

    biaozhun = peizhi.get('biaozhunhua', 'none')
    bzh = None
    if biaozhun and biaozhun != 'none':
        bzh = {'zscore': ZScoreBiaozhunhua,
               'minmax': MinMaxBiaozhunhua}.get(biaozhun)
        if bzh is None:
            raise ValueError(f'未知的标准化方法：{biaozhun}')
        bzh = bzh()
        X = bzh.fit_transform(X)
        jilu.append({'buzhou': 'biaozhunhua', 'fangfa': biaozhun})

    baogao = zhiliang_baogao(X, y, ziduan)
    return {
        'X': X,
        'y': y,
        'ziduan': ziduan,
        'buzhou': jilu,
        'qingxi': baogao_qingxi(X_yuan, X),
        'zhiliang': baogao,
        'pingfen': pingfen(baogao),
        'biaozhunhua': bzh.baocun() if bzh else None,
    }


def chuli_wenjian(lujing, geshi: str = 'csv', biaoqian_lie: str = '',
                  peizhi: dict | None = None) -> dict:
    X, y, ziduan, hang = du_wenjian(lujing, geshi, biaoqian_lie)
    jieguo = yunxing_liucheng(X, y, ziduan, peizhi)
    jieguo['yuan_gaoshi'] = str(Path(lujing).suffix)
    jieguo['hang_shu'] = len(hang)
    return jieguo

"""数据读取：CSV 与 JSON 转成统一的 (X, y, 字段名) 结构。

与 federated/shuju.jiazai_csv 不同，这里保留字段名和原始行，
供清洗、脱敏和质量报告使用；读取后仍输出模型可用的数值矩阵。
"""

import csv
import json
from pathlib import Path

import numpy as np


class ShujuGeshiCuowu(ValueError):
    """数据文件格式不符合预期。"""


def _zhuan_shuzhi(zhi: str):
    try:
        return float(zhi)
    except (TypeError, ValueError):
        return None


def du_csv(lujing, biaoqian_lie: str = '', you_biaotou: bool = True):
    """读取 CSV，返回 (X, y, ziduan, hang)。

    biaoqian_lie 为空时使用最后一列作为标签。
    """
    lujing = Path(lujing)
    if not lujing.exists():
        raise FileNotFoundError(f'数据文件不存在：{lujing}')
    with lujing.open('r', encoding='utf-8-sig', newline='') as f:
        duqu = csv.reader(f)
        hang = [h for h in duqu if h and any(x.strip() for x in h)]
    if not hang:
        raise ShujuGeshiCuowu('CSV 为空')
    if you_biaotou:
        ziduan = [x.strip() for x in hang[0]]
        hang = hang[1:]
    else:
        ziduan = [f'f{i}' for i in range(len(hang[0]))]
    if not hang:
        raise ShujuGeshiCuowu('CSV 只有表头，没有样本')
    if biaoqian_lie:
        if biaoqian_lie not in ziduan:
            raise ShujuGeshiCuowu(f'找不到标签列：{biaoqian_lie}')
        yinzi = ziduan.index(biaoqian_lie)
    else:
        yinzi = len(ziduan) - 1
    tezheng_ming = [z for i, z in enumerate(ziduan) if i != yinzi]
    X, y, youxiao = [], [], []
    for h in hang:
        if len(h) != len(ziduan):
            continue
        zhuan = [_zhuan_shuzhi(x) for x in h]
        if any(v is None for v in zhuan):
            continue
        biaoqian = 1 if zhuan[yinzi] > 0 else 0
        X.append([v for i, v in enumerate(zhuan) if i != yinzi])
        y.append(biaoqian)
        youxiao.append(h)
    if not X:
        raise ShujuGeshiCuowu('CSV 中没有可用的数值样本')
    return np.asarray(X, dtype=float), np.asarray(y, dtype=int), \
        tezheng_ming, youxiao


def du_json(lujing, biaoqian_lie: str = 'label'):
    """读取 JSON：支持记录数组或 {"ziduan": [...], "shuju": [...]}。"""
    lujing = Path(lujing)
    if not lujing.exists():
        raise FileNotFoundError(f'数据文件不存在：{lujing}')
    try:
        neirong = json.loads(lujing.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as e:
        raise ShujuGeshiCuowu(f'JSON 解析失败：{e}') from e
    if isinstance(neirong, dict):
        ziduan = neirong.get('ziduan') or []
        jilu = neirong.get('shuju') or []
    elif isinstance(neirong, list):
        jilu = neirong
        ziduan = list(jilu[0].keys()) if jilu and isinstance(jilu[0], dict) else []
    else:
        raise ShujuGeshiCuowu('JSON 顶层必须是数组或对象')
    if not jilu or not isinstance(jilu[0], dict):
        raise ShujuGeshiCuowu('JSON 中没有记录对象')
    if not ziduan:
        ziduan = list(jilu[0].keys())
    if biaoqian_lie not in ziduan:
        raise ShujuGeshiCuowu(f'找不到标签列：{biaoqian_lie}')
    tezheng_ming = [z for z in ziduan if z != biaoqian_lie]
    X, y, hang = [], [], []
    for xiang in jilu:
        try:
            tz = [float(xiang[z]) for z in tezheng_ming]
            bq = float(xiang[biaoqian_lie])
        except (KeyError, TypeError, ValueError):
            continue
        X.append(tz)
        y.append(1 if bq > 0 else 0)
        hang.append(xiang)
    if not X:
        raise ShujuGeshiCuowu('JSON 中没有可用的数值样本')
    return np.asarray(X, dtype=float), np.asarray(y, dtype=int), \
        tezheng_ming, hang


def ziduan_leixing(X) -> list[str]:
    """推断每个字段是数值还是类别（这里全部按数值处理，类别列给出提示）。"""
    X = np.asarray(X, dtype=float)
    jieguo = []
    for i in range(X.shape[1]):
        lie = X[:, i]
        zheng_shu = np.all(np.abs(lie - np.round(lie)) < 1e-9)
        jieguo.append('zhengshu' if zheng_shu else 'fudian')
    return jieguo

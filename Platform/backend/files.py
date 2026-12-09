"""数据集文件管理：上传、列表、预览与删除。

文件保存在 data/uploads/<用户编号>/ 下，服务端只保存内容哈希与元信息；
上传用 JSON + base64，避免引入 multipart 依赖。
"""

import base64
import binascii
import hashlib
import uuid
from pathlib import Path

from backend import dao
from backend.config import SHUJU_MULU
from backend.db import YewuCuowu
from backend.deps import CUOWU_QUANXIAN

SHANGCHUAN_MULU = SHUJU_MULU / 'uploads'
ZUIDA_ZIJIE = 5 * 1024 * 1024
HEFA_HOUZHUI = ('.csv', '.json', '.txt')


def _yaoqiu_tigong(yonghu: dict) -> None:
    if yonghu['jiaose'] not in ('tigongfang', 'guanliyuan'):
        raise YewuCuowu(CUOWU_QUANXIAN, '仅数据提供方可上传数据文件', 403)


def _yonghu_mulu(yonghu: dict) -> Path:
    mulu = SHANGCHUAN_MULU / str(yonghu['id'])
    mulu.mkdir(parents=True, exist_ok=True)
    return mulu


def _anquan_lujing(yonghu: dict, wenjian: str) -> Path:
    # 只允许纯文件名，防止 ../ 目录穿越
    if not wenjian or '/' in wenjian or '\\' in wenjian or wenjian in ('.', '..'):
        raise YewuCuowu(4005, '文件名不合法')
    lujing = (_yonghu_mulu(yonghu) / wenjian).resolve()
    if lujing.parent != _yonghu_mulu(yonghu).resolve():
        raise YewuCuowu(4005, '文件名不合法')
    return lujing


def shangchuan(yonghu: dict, shuru, ip: str = '') -> dict:
    _yaoqiu_tigong(yonghu)
    try:
        neirong = base64.b64decode(shuru.neirong, validate=True)
    except (binascii.Error, ValueError):
        raise YewuCuowu(4005, '内容不是合法的 base64')
    if not neirong:
        raise YewuCuowu(4005, '文件内容为空')
    if len(neirong) > ZUIDA_ZIJIE:
        raise YewuCuowu(4005, '文件超过 5 MB 限制')
    houzhui = ('.' + shuru.geshi.lower().lstrip('.')) if shuru.geshi else '.csv'
    if houzhui not in HEFA_HOUZHUI:
        raise YewuCuowu(4005, f'不支持的文件类型：{houzhui}')
    ming = f'{uuid.uuid4().hex}{houzhui}'
    lujing = _yaoqu_lujing(yonghu, ming)
    lujing.write_bytes(neirong)
    zhaiyao = hashlib.sha256(neirong).hexdigest()[:16]
    dao.xie_rizhi(yonghu['id'], '上传数据文件', 'shujuji', None, 'chenggong',
                  f'{ming}，{len(neirong)} 字节，sha256:{zhaiyao}', ip)
    return {'wenjian': ming, 'daxiao': len(neirong),
            'sha256': zhaiyao, 'geshi': houzhui.lstrip('.')}


def _yaoqu_lujing(yonghu: dict, ming: str) -> Path:
    return _yonghu_mulu(yonghu) / ming


def liechu(yonghu: dict) -> list[dict]:
    _yaoqiu_tigong(yonghu)
    mulu = _yonghu_mulu(yonghu)
    jieguo = []
    for p in sorted(mulu.iterdir()):
        if p.is_file() and p.suffix in HEFA_HOUZHUI:
            jieguo.append({'wenjian': p.name, 'daxiao': p.stat().st_size,
                           'geshi': p.suffix.lstrip('.')})
    return jieguo


def shanchu(yonghu: dict, wenjian: str, ip: str = '') -> dict:
    _yaoqiu_tigong(yonghu)
    lujing = _anquan_lujing(yonghu, wenjian)
    if not lujing.exists():
        raise YewuCuowu(4040, '文件不存在', 404)
    lujing.unlink()
    dao.xie_rizhi(yonghu['id'], '删除数据文件', 'shujuji', None, 'chenggong',
                  wenjian, ip)
    return {'shanchu': True}


def yulan(yonghu: dict, wenjian: str, hang: int = 10) -> dict:
    _yaoqiu_tigong(yonghu)
    lujing = _anquan_lujing(yonghu, wenjian)
    if not lujing.exists():
        raise YewuCuowu(4040, '文件不存在', 404)
    hang = max(1, min(int(hang), 100))
    wenben = lujing.read_text(encoding='utf-8-sig', errors='replace')
    suoyou = wenben.splitlines()
    return {'wenjian': wenjian, 'zong_hang': len(suoyou),
            'hang': suoyou[:hang]}

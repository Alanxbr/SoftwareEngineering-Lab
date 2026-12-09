"""平台配置：路径、JWT 密钥和运行参数。"""

import os
import secrets
from pathlib import Path

JIEGEN = Path(__file__).resolve().parents[1]
SHUJU_MULU = Path(os.environ.get('PINGTAI_SHUJU', JIEGEN / 'data'))
BEIFEN_MULU = SHUJU_MULU / 'beifen'
CANSHU_MULU = SHUJU_MULU / 'canshu'
SHUJUKU_LUJING = SHUJU_MULU / 'pingtai.db'
QIANDUAN_MULU = JIEGEN / 'frontend'
MIYAO_LUJING = SHUJU_MULU / 'jwt.key'

TOKEN_XIAOSHI = 12
FEDENG_CHAOSHI = int(os.environ.get('PINGTAI_FEDENG_CHAOSHI', '180'))
BEIFEN_BAOLIU = 7

# 后台调度线程：测试环境通过环境变量关闭，避免自动消费测试队列
ZIDONG_DIAODU = os.environ.get('PINGTAI_ZIDONG_DIAODU', '1') != '0'


def chushihua_mulu() -> None:
    """确保运行目录存在。"""
    for mulu in (SHUJU_MULU, BEIFEN_MULU, CANSHU_MULU):
        mulu.mkdir(parents=True, exist_ok=True)


_MIYAO_HUANCUN: str | None = None


def qu_miyao() -> str:
    """读取或生成 JWT 签名密钥；进程内缓存，避免每个请求都读一次文件。"""
    global _MIYAO_HUANCUN
    if _MIYAO_HUANCUN:
        return _MIYAO_HUANCUN
    chushihua_mulu()
    if MIYAO_LUJING.exists():
        _MIYAO_HUANCUN = MIYAO_LUJING.read_text(encoding='utf-8').strip()
        return _MIYAO_HUANCUN
    miyao = secrets.token_urlsafe(48)
    MIYAO_LUJING.write_text(miyao, encoding='utf-8')
    _MIYAO_HUANCUN = miyao
    return miyao

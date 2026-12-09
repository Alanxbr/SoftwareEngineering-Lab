"""脱敏：掩码、哈希、泛化与 k-匿名检查。

脱敏只在数据提供方本地执行，服务端只接收脱敏后的数据或脱敏规则说明。
"""

import hashlib

import numpy as np


def yanma(zhi, baoliu_qian: int = 3, baoliu_hou: int = 4,
          tihuan: str = '*') -> str:
    """保留首尾若干字符，中间替换为掩码字符。"""
    s = str(zhi)
    if baoliu_qian + baoliu_hou >= len(s):
        return tihuan * len(s)
    zhongjian = len(s) - baoliu_qian - baoliu_hou
    return s[:baoliu_qian] + tihuan * zhongjian + s[-baoliu_hou:]


def yanzheng_hash(zhi, yan: str = '', suanfa: str = 'sha256') -> str:
    """加盐哈希，同一值稳定、不可逆。"""
    h = hashlib.new(suanfa)
    h.update((yan + str(zhi)).encode('utf-8'))
    return h.hexdigest()


def fanhua_shuzhi(zhi: float, zuixiao: float, zuida: float,
                  bin_shu: int = 10) -> str:
    """把连续值泛化为区间标签，例如 [30,40)。"""
    if bin_shu < 1:
        raise ValueError('分箱数必须大于 0')
    if zuida <= zuixiao:
        return f'[{zuixiao:g},{zuida:g}]'
    kuandu = (zuida - zuixiao) / bin_shu
    if zhi < zuixiao:
        return f'(-inf,{zuixiao:g})'
    if zhi >= zuida:
        return f'[{zuida:g},+inf)'
    i = int((zhi - zuixiao) // kuandu)
    di = zuixiao + i * kuandu
    gao = di + kuandu
    return f'[{di:g},{gao:g})'


def fanhua_nianling(nianling: float) -> str:
    """年龄段泛化：18 以下、18-29、30-39 …… 60 以上。"""
    if nianling < 18:
        return '<18'
    if nianling >= 60:
        return '60+'
    di = int(nianling // 10) * 10
    return f'{di}-{di + 9}'


def k_anonymity(ji_lu: list[dict], zhun_biaozhi: list[str],
                k: int = 3) -> dict:
    """按准标识符组合分组，检查每组是否至少 k 条。

    返回每组的键、大小，以及是否整体满足 k-匿名。
    """
    if k < 2:
        raise ValueError('k 必须大于等于 2')
    if not zhun_biaozhi:
        raise ValueError('准标识符不能为空')
    ji_shu = {}
    for hang in ji_lu:
        jian = tuple(str(hang.get(z, '')) for z in zhun_biaozhi)
        ji_shu[jian] = ji_shu.get(jian, 0) + 1
    zu = [{'jian': list(jian), 'shu': shu} for jian, shu in ji_shu.items()]
    buzu = [x for x in zu if x['shu'] < k]
    return {
        'k': k,
        'zhun_biaozhi': zhun_biaozhi,
        'zu_shu': len(zu),
        'manzu': len(buzu) == 0,
        'buzu_zu': buzu[:20],
        'zui_xiao_zu': min((x['shu'] for x in zu), default=0),
    }


def tuomin_lie(ji_lu: list[dict], lie: str, fangfa: str,
               canshu: dict | None = None) -> list[dict]:
    """对指定列批量脱敏，返回新列表（不修改入参）。"""
    canshu = canshu or {}
    jieguo = []
    for hang in ji_lu:
        xin = dict(hang)
        if lie not in xin:
            jieguo.append(xin)
            continue
        zhi = xin[lie]
        if fangfa == 'yanma':
            xin[lie] = yanma(zhi, canshu.get('baoliu_qian', 3),
                             canshu.get('baoliu_hou', 4))
        elif fangfa == 'hash':
            xin[lie] = yanzheng_hash(zhi, canshu.get('yan', ''))
        elif fangfa == 'fanhua':
            xin[lie] = fanhua_shuzhi(float(zhi),
                                     canshu.get('zuixiao', 0),
                                     canshu.get('zuida', 100),
                                     canshu.get('bin_shu', 10))
        elif fangfa == 'nianling':
            xin[lie] = fanhua_nianling(float(zhi))
        else:
            raise ValueError(f'未知的脱敏方法：{fangfa}')
        jieguo.append(xin)
    return jieguo

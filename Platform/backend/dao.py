"""数据访问层：集中存放全部 SQL。"""

import json
from typing import Any

from backend.db import chaxun_duo, chaxun_yi, lianjie, zhixing, zhixing_hang

XIANZAI = "datetime('now', 'localtime')"


def _fenyie(tiaojian: str, canshu: list, biaoming: str,
            paixu: str, ye: int, meiye: int) -> dict:
    """通用分页查询。"""
    ye = max(1, ye)
    meiye = max(1, min(100, meiye))
    zongshu = chaxun_yi(f'SELECT COUNT(*) AS n FROM {biaoming} {tiaojian}', tuple(canshu))
    jilu = chaxun_duo(
        f'SELECT * FROM {biaoming} {tiaojian} ORDER BY {paixu} '
        f'LIMIT ? OFFSET ?',
        tuple(canshu) + (meiye, (ye - 1) * meiye),
    )
    return {
        'items': jilu,
        'total': int(zongshu['n']) if zongshu else 0,
        'page': ye,
        'size': meiye,
    }


# ---------------------------------------------------------------- 用户
def chuangjian_yonghu(yonghuming: str, mima_hash: str, youxiang: str,
                      jiaose: str) -> int:
    return zhixing(
        f'INSERT INTO yonghu (yonghuming, mima_hash, youxiang, jiaose, chuangjian_shijian) '
        f'VALUES (?, ?, ?, ?, {XIANZAI})',
        (yonghuming, mima_hash, youxiang, jiaose),
    )


def yonghu_an_id(yonghu_id: int) -> dict | None:
    return chaxun_yi('SELECT * FROM yonghu WHERE id = ?', (yonghu_id,))


def yonghu_an_ming(yonghuming: str) -> dict | None:
    return chaxun_yi('SELECT * FROM yonghu WHERE yonghuming = ?', (yonghuming,))


def yonghu_liechu(ye: int = 1, meiye: int = 20, guanli: bool = False) -> dict:
    if guanli:
        tiaojian, canshu = '', []
    else:
        tiaojian, canshu = 'WHERE jiaose != ?', ['guanliyuan']
    jieguo = _fenyie(tiaojian, canshu, 'yonghu', 'id DESC', ye, meiye)
    for hang in jieguo['items']:
        hang.pop('mima_hash', None)
    return jieguo


def yonghu_gengxin_zhuangtai(yonghu_id: int, zhuangtai: str) -> None:
    zhixing('UPDATE yonghu SET zhuangtai = ? WHERE id = ?', (zhuangtai, yonghu_id))


def yonghu_tongji() -> dict:
    return chaxun_yi(
        'SELECT COUNT(*) AS zongshu, '
        "SUM(CASE WHEN jiaose = 'tigongfang' THEN 1 ELSE 0 END) AS tigongfang, "
        "SUM(CASE WHEN jiaose = 'shiyongfang' THEN 1 ELSE 0 END) AS shiyongfang, "
        "SUM(CASE WHEN zhuangtai = 'tingyong' THEN 1 ELSE 0 END) AS tingyong "
        'FROM yonghu',
    ) or {}


# ---------------------------------------------------------------- 数据集
def chuangjian_shujuji(tigongfang_id: int, shuju: dict) -> int:
    return zhixing(
        f'INSERT INTO shujuji (tigongfang_id, mingcheng, geshi, daxiao, yangben_shu, '
        f'ziduan, benzhi_lujing, tuomin_guize, zhuangtai, jiaoyan_jielun, chuangjian_shijian) '
        f'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, {XIANZAI})',
        (
            tigongfang_id,
            shuju['mingcheng'],
            shuju['geshi'],
            shuju['daxiao'],
            shuju['yangben_shu'],
            json.dumps(shuju.get('ziduan', []), ensure_ascii=False),
            shuju.get('benzhi_lujing', ''),
            shuju.get('tuomin_guize', ''),
            shuju.get('zhuangtai', 'yijiaoyan'),
            shuju.get('jiaoyan_jielun', ''),
        ),
    )


def shujuji_an_id(shujuji_id: int) -> dict | None:
    hang = chaxun_yi(
        'SELECT s.*, y.yonghuming AS tigongfang_ming '
        'FROM shujuji s JOIN yonghu y ON y.id = s.tigongfang_id WHERE s.id = ?',
        (shujuji_id,),
    )
    if hang:
        _jiedu_ziduan(hang)
    return hang


def shujuji_liechu(yonghu_id: int | None, bao_tingyong: bool,
                   ye: int = 1, meiye: int = 50) -> dict:
    tiaojian, canshu = [], []
    if yonghu_id is not None:
        tiaojian.append('s.tigongfang_id = ?')
        canshu.append(yonghu_id)
    if not bao_tingyong:
        tiaojian.append("s.zhuangtai != 'yitingyong'")
    where = ('WHERE ' + ' AND '.join(tiaojian)) if tiaojian else ''
    zong = chaxun_yi(f'SELECT COUNT(*) AS n FROM shujuji s {where}', tuple(canshu))
    jilu = chaxun_duo(
        'SELECT s.*, y.yonghuming AS tigongfang_ming '
        f'FROM shujuji s JOIN yonghu y ON y.id = s.tigongfang_id {where} '
        'ORDER BY s.id DESC LIMIT ? OFFSET ?',
        tuple(canshu) + (meiye, (max(1, ye) - 1) * meiye),
    )
    for hang in jilu:
        _jiedu_ziduan(hang)
    return {'items': jilu, 'total': int(zong['n']), 'page': ye, 'size': meiye}


def _jiedu_ziduan(hang: dict) -> None:
    try:
        hang['ziduan'] = json.loads(hang.get('ziduan') or '[]')
    except (json.JSONDecodeError, TypeError):
        hang['ziduan'] = []


def shujuji_gengxin_zhuangtai(shujuji_id: int, zhuangtai: str,
                              jielun: str = '') -> None:
    zhixing(
        'UPDATE shujuji SET zhuangtai = ?, jiaoyan_jielun = ? WHERE id = ?',
        (zhuangtai, jielun, shujuji_id),
    )


def shujuji_tongji(yonghu_id: int | None = None) -> dict:
    where, canshu = '', ()
    if yonghu_id is not None:
        where, canshu = 'WHERE tigongfang_id = ?', (yonghu_id,)
    return chaxun_yi(
        f'SELECT COUNT(*) AS zongshu, COALESCE(SUM(yangben_shu), 0) AS yangben_zong, '
        f"SUM(CASE WHEN zhuangtai = 'yijiaoyan' THEN 1 ELSE 0 END) AS keyong "
        f'FROM shujuji {where}', canshu,
    ) or {}


# ---------------------------------------------------------------- 训练任务
def chuangjian_renwu(chuangjianzhe_id: int, renwu: dict,
                     canjia: list[dict]) -> int:
    with lianjie() as lian:
        youbiao = lian.execute(
            f'INSERT INTO xunlian_renwu (chuangjianzhe_id, mingcheng, moxing_leixing, '
            f'lunshu, piliang_daxiao, xuexilv, yinsipi, jiancai_yuzhi, '
            f'yusuan_shangxian, yunxing_moshi, zhuangtai, chuangjian_shijian) '
            f'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, {XIANZAI})',
            (
                chuangjianzhe_id, renwu['mingcheng'], renwu['moxing_leixing'],
                renwu['lunshu'], renwu['piliang_daxiao'], renwu['xuexilv'],
                renwu['yinsipi'], renwu['jiancai_yuzhi'],
                renwu['yusuan_shangxian'], renwu['yunxing_moshi'], 'daichufa',
            ),
        )
        renwu_id = int(youbiao.lastrowid)
        for hang in canjia:
            lian.execute(
                'INSERT INTO renwu_canjiafang '
                '(renwu_id, yonghu_id, shujuji_id, yangben_shu) VALUES (?, ?, ?, ?)',
                (renwu_id, hang['yonghu_id'], hang['shujuji_id'], hang['yangben_shu']),
            )
        return renwu_id


def renwu_an_id(renwu_id: int) -> dict | None:
    return chaxun_yi(
        'SELECT r.*, y.yonghuming AS chuangjianzhe_ming '
        'FROM xunlian_renwu r JOIN yonghu y ON y.id = r.chuangjianzhe_id WHERE r.id = ?',
        (renwu_id,),
    )


def renwu_liechu(yonghu_id: int | None, jiaose: str,
                 zhuangtai: str = '', ye: int = 1, meiye: int = 20) -> dict:
    tiaojian, canshu = [], []
    if jiaose != 'guanliyuan':
        tiaojian.append(
            '(r.chuangjianzhe_id = ? OR EXISTS (SELECT 1 FROM renwu_canjiafang c '
            'WHERE c.renwu_id = r.id AND c.yonghu_id = ?))'
        )
        canshu.extend([yonghu_id, yonghu_id])
    if zhuangtai:
        tiaojian.append('r.zhuangtai = ?')
        canshu.append(zhuangtai)
    where = ('WHERE ' + ' AND '.join(tiaojian)) if tiaojian else ''
    zong = chaxun_yi(f'SELECT COUNT(*) AS n FROM xunlian_renwu r {where}', tuple(canshu))
    jilu = chaxun_duo(
        'SELECT r.*, y.yonghuming AS chuangjianzhe_ming, '
        '(SELECT COUNT(*) FROM renwu_canjiafang c WHERE c.renwu_id = r.id) AS canjia_shu, '
        '(SELECT COALESCE(SUM(c.yangben_shu), 0) FROM renwu_canjiafang c '
        ' WHERE c.renwu_id = r.id) AS yangben_zong '
        f'FROM xunlian_renwu r JOIN yonghu y ON y.id = r.chuangjianzhe_id {where} '
        'ORDER BY r.id DESC LIMIT ? OFFSET ?',
        tuple(canshu) + (meiye, (max(1, ye) - 1) * meiye),
    )
    return {'items': jilu, 'total': int(zong['n']), 'page': ye, 'size': meiye}


def renwu_gengxin_zhuangtai(renwu_id: int, zhuangtai: str,
                            cuowu: str | None = None) -> None:
    if zhuangtai == 'xunlianzhong':
        zhixing(
            f"UPDATE xunlian_renwu SET zhuangtai = ?, qidong_shijian = {XIANZAI}, "
            "cuowu_xiaoxi = '' WHERE id = ?", (zhuangtai, renwu_id),
        )
        return
    if zhuangtai in ('yiwancheng', 'yichang', 'yiquxiao'):
        zhixing(
            f'UPDATE xunlian_renwu SET zhuangtai = ?, jieshu_shijian = {XIANZAI}, '
            'cuowu_xiaoxi = COALESCE(?, cuowu_xiaoxi) WHERE id = ?',
            (zhuangtai, cuowu, renwu_id),
        )
        return
    zhixing('UPDATE xunlian_renwu SET zhuangtai = ? WHERE id = ?', (zhuangtai, renwu_id))


def renwu_tiaojian_zhuangtai(renwu_id: int, yuan: str, xin: str,
                             cuowu: str | None = None) -> bool:
    """仅当任务处于 yuan 状态时迁移到 xin，返回是否迁移成功。

    用于启动、完成和异常终态，避免管理员取消后后台线程覆盖终态。
    """
    if xin in ('yiwancheng', 'yichang', 'yiquxiao'):
        hang = zhixing_hang(
            f'UPDATE xunlian_renwu SET zhuangtai = ?, jieshu_shijian = {XIANZAI}, '
            'cuowu_xiaoxi = COALESCE(?, cuowu_xiaoxi) '
            'WHERE id = ? AND zhuangtai = ?',
            (xin, cuowu, renwu_id, yuan),
        )
    else:
        hang = zhixing_hang(
            'UPDATE xunlian_renwu SET zhuangtai = ? WHERE id = ? AND zhuangtai = ?',
            (xin, renwu_id, yuan),
        )
    return hang > 0


def renwu_gengxin_lunci(renwu_id: int, lunci: int) -> None:
    zhixing('UPDATE xunlian_renwu SET dangqian_lunci = ? WHERE id = ?', (lunci, renwu_id))


def renwu_tongji(yonghu_id: int | None = None, jiaose: str = 'guanliyuan') -> dict:
    tiaojian, canshu = '', ()
    if jiaose != 'guanliyuan':
        tiaojian = ('WHERE (r.chuangjianzhe_id = ? OR EXISTS (SELECT 1 FROM renwu_canjiafang c '
                    'WHERE c.renwu_id = r.id AND c.yonghu_id = ?))')
        canshu = (yonghu_id, yonghu_id)
    return chaxun_yi(
        f'SELECT COUNT(*) AS zongshu, '
        f"SUM(CASE WHEN r.zhuangtai = 'xunlianzhong' THEN 1 ELSE 0 END) AS jinxingzhong, "
        f"SUM(CASE WHEN r.zhuangtai = 'yiwancheng' THEN 1 ELSE 0 END) AS yiwancheng, "
        f"SUM(CASE WHEN r.zhuangtai = 'yichang' THEN 1 ELSE 0 END) AS yichang "
        f'FROM xunlian_renwu r {tiaojian}', canshu,
    ) or {}


# ---------------------------------------------------------------- 参与方
def canjiafang_an_renwu(renwu_id: int) -> list[dict]:
    return chaxun_duo(
        'SELECT c.*, y.yonghuming, y.zhuangtai AS yonghu_zhuangtai, '
        's.mingcheng AS shujuji_ming, s.geshi, '
        's.zhuangtai AS shujuji_zhuangtai '
        'FROM renwu_canjiafang c '
        'JOIN yonghu y ON y.id = c.yonghu_id '
        'JOIN shujuji s ON s.id = c.shujuji_id '
        'WHERE c.renwu_id = ? ORDER BY c.id',
        (renwu_id,),
    )


def canjiafang_shuliang(renwu_id: int) -> int:
    hang = chaxun_yi('SELECT COUNT(*) AS n FROM renwu_canjiafang WHERE renwu_id = ?',
                     (renwu_id,))
    return int(hang['n']) if hang else 0


def canjiafang_gengxin_zhuangtai(renwu_id: int, zhuangtai: str,
                                 yonghu_id: int | None = None) -> None:
    if yonghu_id is None:
        zhixing('UPDATE renwu_canjiafang SET zhuangtai = ? WHERE renwu_id = ?',
                (zhuangtai, renwu_id))
    else:
        zhixing('UPDATE renwu_canjiafang SET zhuangtai = ? WHERE renwu_id = ? AND yonghu_id = ?',
                (zhuangtai, renwu_id, yonghu_id))


def canjiafang_panduan(renwu_id: int, yonghu_id: int) -> dict | None:
    return chaxun_yi(
        'SELECT * FROM renwu_canjiafang WHERE renwu_id = ? AND yonghu_id = ?',
        (renwu_id, yonghu_id),
    )


# ---------------------------------------------------------------- 轮次
def charu_lunci(renwu_id: int, lunci_hao: int, sunshi: float, zhunquelv: float,
                haoshi: float, canshu_wenjian: str, canjia_shu: int) -> int:
    return zhixing(
        f'INSERT INTO lunci_jilu (renwu_id, lunci_hao, sunshi, zhunquelv, haoshi, '
        f'canshu_wenjian, canjia_shu, chuangjian_shijian) '
        f'VALUES (?, ?, ?, ?, ?, ?, ?, {XIANZAI})',
        (renwu_id, lunci_hao, sunshi, zhunquelv, haoshi, canshu_wenjian, canjia_shu),
    )


def lunci_liechu(renwu_id: int) -> list[dict]:
    return chaxun_duo(
        'SELECT * FROM lunci_jilu WHERE renwu_id = ? ORDER BY lunci_hao',
        (renwu_id,),
    )


def lunci_zuixin(renwu_id: int) -> dict | None:
    return chaxun_yi(
        'SELECT * FROM lunci_jilu WHERE renwu_id = ? ORDER BY lunci_hao DESC LIMIT 1',
        (renwu_id,),
    )


# ---------------------------------------------------------------- 隐私预算
def charu_yusuan(renwu_id: int, lunci_hao: int, benlun_eps: float,
                 leiji_eps: float) -> int:
    return zhixing(
        f'INSERT INTO yinsi_yusuan (renwu_id, lunci_hao, benlun_eps, leiji_eps, jilu_shijian) '
        f'VALUES (?, ?, ?, ?, {XIANZAI})',
        (renwu_id, lunci_hao, benlun_eps, leiji_eps),
    )


def yusuan_leiji(renwu_id: int) -> float:
    hang = chaxun_yi(
        'SELECT COALESCE(MAX(leiji_eps), 0) AS n FROM yinsi_yusuan WHERE renwu_id = ?',
        (renwu_id,),
    )
    return float(hang['n']) if hang else 0.0


def yusuan_liechu(renwu_id: int) -> list[dict]:
    return chaxun_duo(
        'SELECT * FROM yinsi_yusuan WHERE renwu_id = ? ORDER BY lunci_hao',
        (renwu_id,),
    )


# ---------------------------------------------------------------- 客户端更新
def baocun_gengxin(renwu_id: int, lunci_hao: int, yonghu_id: int,
                   gengxin: list[float], yangben_shu: int, sunshi: float,
                   zhunquelv: float, haoshi: float) -> None:
    zhixing(
        f'INSERT INTO renwu_gengxin (renwu_id, lunci_hao, yonghu_id, gengxin, '
        f'yangben_shu, sunshi, zhunquelv, haoshi, tijiao_shijian) '
        f'VALUES (?, ?, ?, ?, ?, ?, ?, ?, {XIANZAI}) '
        'ON CONFLICT(renwu_id, lunci_hao, yonghu_id) DO UPDATE SET '
        'gengxin = excluded.gengxin, yangben_shu = excluded.yangben_shu, '
        'sunshi = excluded.sunshi, zhunquelv = excluded.zhunquelv, '
        'haoshi = excluded.haoshi, tijiao_shijian = excluded.tijiao_shijian',
        (renwu_id, lunci_hao, yonghu_id, json.dumps(gengxin),
         yangben_shu, sunshi, zhunquelv, haoshi),
    )


def gengxin_liechu(renwu_id: int, lunci_hao: int) -> list[dict]:
    jilu = chaxun_duo(
        'SELECT g.*, y.yonghuming FROM renwu_gengxin g '
        'JOIN yonghu y ON y.id = g.yonghu_id '
        'WHERE g.renwu_id = ? AND g.lunci_hao = ? ORDER BY g.id',
        (renwu_id, lunci_hao),
    )
    for hang in jilu:
        try:
            hang['gengxin'] = json.loads(hang['gengxin'])
        except (json.JSONDecodeError, TypeError):
            hang['gengxin'] = []
    return jilu


def gengxin_shuliang(renwu_id: int, lunci_hao: int) -> int:
    hang = chaxun_yi(
        'SELECT COUNT(*) AS n FROM renwu_gengxin WHERE renwu_id = ? AND lunci_hao = ?',
        (renwu_id, lunci_hao),
    )
    return int(hang['n']) if hang else 0


def gengxin_shifou_tijiao(renwu_id: int, lunci_hao: int, yonghu_id: int) -> bool:
    hang = chaxun_yi(
        'SELECT 1 AS ok FROM renwu_gengxin WHERE renwu_id = ? AND lunci_hao = ? '
        'AND yonghu_id = ?', (renwu_id, lunci_hao, yonghu_id),
    )
    return hang is not None


# ---------------------------------------------------------------- 日志
def xie_rizhi(caozuozhe_id: int | None, caozuo_leixing: str, duixiang_leixing: str,
              duixiang_id: int | None, jieguo: str, xiangqing: str = '',
              kehu_ip: str = '') -> int:
    return zhixing(
        f'INSERT INTO xitong_rizhi (caozuozhe_id, caozuo_leixing, duixiang_leixing, '
        f'duixiang_id, jieguo, xiangqing, kehu_ip, rizhi_shijian) '
        f'VALUES (?, ?, ?, ?, ?, ?, ?, {XIANZAI})',
        (caozuozhe_id, caozuo_leixing, duixiang_leixing, duixiang_id,
         jieguo, xiangqing[:500], kehu_ip),
    )


def rizhi_liechu(leixing: str = '', jieguo: str = '', yonghuming: str = '',
                 kaishi: str = '', jieshu: str = '', ye: int = 1,
                 meiye: int = 30) -> dict:
    # 前端只传日期（YYYY-MM-DD）时按整天补齐，避免结束日期漏掉当天记录
    if len(kaishi) == 10:
        kaishi += ' 00:00:00'
    if len(jieshu) == 10:
        jieshu += ' 23:59:59'
    tiaojian, canshu = [], []
    if leixing:
        tiaojian.append('z.caozuo_leixing = ?')
        canshu.append(leixing)
    if jieguo:
        tiaojian.append('z.jieguo = ?')
        canshu.append(jieguo)
    if yonghuming:
        tiaojian.append('y.yonghuming LIKE ?')
        canshu.append(f'%{yonghuming}%')
    if kaishi:
        tiaojian.append('z.rizhi_shijian >= ?')
        canshu.append(kaishi)
    if jieshu:
        tiaojian.append('z.rizhi_shijian <= ?')
        canshu.append(jieshu)
    where = ('WHERE ' + ' AND '.join(tiaojian)) if tiaojian else ''
    zong = chaxun_yi(
        f'SELECT COUNT(*) AS n FROM xitong_rizhi z LEFT JOIN yonghu y '
        f'ON y.id = z.caozuozhe_id {where}', tuple(canshu),
    )
    jilu = chaxun_duo(
        'SELECT z.*, y.yonghuming AS caozuozhe_ming FROM xitong_rizhi z '
        f'LEFT JOIN yonghu y ON y.id = z.caozuozhe_id {where} '
        'ORDER BY z.id DESC LIMIT ? OFFSET ?',
        tuple(canshu) + (meiye, (max(1, ye) - 1) * meiye),
    )
    return {'items': jilu, 'total': int(zong['n']), 'page': ye, 'size': meiye}


def rizhi_tongji() -> dict:
    return chaxun_yi(
        "SELECT COUNT(*) AS zongshu, "
        "SUM(CASE WHEN jieguo = 'shibai' THEN 1 ELSE 0 END) AS shibai, "
        "SUM(CASE WHEN date(rizhi_shijian) = date('now', 'localtime') "
        "THEN 1 ELSE 0 END) AS jintian FROM xitong_rizhi"
    ) or {}


def charu_shua_xin(yonghu_id: int, token_hash: str, guoqi: str) -> int:
    return zhixing(
        'INSERT INTO shua_xin_lingpai (yonghu_id, token_hash, guoqi_shijian) '
        'VALUES (?, ?, ?)', (yonghu_id, token_hash, guoqi))


def shua_xin_youxiao(token_hash: str) -> dict | None:
    return chaxun_yi(
        'SELECT s.*, y.yonghuming, y.jiaose, y.zhuangtai '
        'FROM shua_xin_lingpai s JOIN yonghu y ON y.id = s.yonghu_id '
        "WHERE s.token_hash = ? AND s.chexiao = 0 "
        "AND s.guoqi_shijian > datetime('now', 'localtime')",
        (token_hash,))


def chexiao_shua_xin(token_hash: str) -> int:
    return zhixing_hang(
        'UPDATE shua_xin_lingpai SET chexiao = 1 WHERE token_hash = ?',
        (token_hash,))


def chexiao_yonghu_shua_xin(yonghu_id: int) -> int:
    return zhixing_hang(
        'UPDATE shua_xin_lingpai SET chexiao = 1 '
        'WHERE yonghu_id = ? AND chexiao = 0', (yonghu_id,))


def qingli_guoqi_shua_xin() -> int:
    return zhixing_hang(
        "DELETE FROM shua_xin_lingpai "
        "WHERE guoqi_shijian <= datetime('now', 'localtime')")


# ---------------------------------------------------------------- 模板
def moban_chuangjian(yonghu_id: int, mingcheng: str, peizhi: str) -> int:
    return zhixing(
        'INSERT INTO renwu_moban (yonghu_id, mingcheng, peizhi) '
        'VALUES (?, ?, ?)', (yonghu_id, mingcheng, peizhi))


def moban_liechu(yonghu_id: int | None = None) -> list[dict]:
    if yonghu_id is None:
        return chaxun_duo('SELECT * FROM renwu_moban ORDER BY id DESC')
    return chaxun_duo(
        'SELECT * FROM renwu_moban WHERE yonghu_id = ? ORDER BY id DESC',
        (yonghu_id,))


def moban_an_id(moban_id: int) -> dict | None:
    return chaxun_yi('SELECT * FROM renwu_moban WHERE id = ?', (moban_id,))


def moban_shanchu(moban_id: int, yonghu_id: int) -> int:
    return zhixing_hang(
        'DELETE FROM renwu_moban WHERE id = ? AND yonghu_id = ?',
        (moban_id, yonghu_id))


# ---------------------------------------------------------------- 告警
def gaojing_guize_liechu(qiyong: bool | None = None) -> list[dict]:
    if qiyong is None:
        return chaxun_duo('SELECT * FROM gaojing_guize ORDER BY id')
    return chaxun_duo(
        'SELECT * FROM gaojing_guize WHERE qiyong = ? ORDER BY id',
        (1 if qiyong else 0,))


def gaojing_guize_an_id(guize_id: int) -> dict | None:
    return chaxun_yi('SELECT * FROM gaojing_guize WHERE id = ?', (guize_id,))


def gaojing_guize_chuangjian(mingcheng: str, zhibiao: str, bijiao: str,
                             yuzhi: float, jibie: str, qiyong: bool) -> int:
    return zhixing(
        'INSERT INTO gaojing_guize (mingcheng, zhibiao, bijiao, yuzhi, '
        'jibie, qiyong) VALUES (?, ?, ?, ?, ?, ?)',
        (mingcheng, zhibiao, bijiao, yuzhi, jibie, 1 if qiyong else 0))


def gaojing_guize_gengxin(guize_id: int, mingcheng: str, zhibiao: str,
                          bijiao: str, yuzhi: float, jibie: str,
                          qiyong: bool) -> int:
    return zhixing_hang(
        'UPDATE gaojing_guize SET mingcheng = ?, zhibiao = ?, bijiao = ?, '
        'yuzhi = ?, jibie = ?, qiyong = ? WHERE id = ?',
        (mingcheng, zhibiao, bijiao, yuzhi, jibie, 1 if qiyong else 0,
         guize_id))


def gaojing_guize_shanchu(guize_id: int) -> int:
    return zhixing_hang('DELETE FROM gaojing_guize WHERE id = ?', (guize_id,))


def gaojing_jilu_charu(guize_id: int, zhibiao_zhi: float, xiaoxi: str) -> int:
    return zhixing(
        'INSERT INTO gaojing_jilu (guize_id, zhibiao_zhi, xiaoxi) '
        'VALUES (?, ?, ?)', (guize_id, zhibiao_zhi, xiaoxi))


def gaojing_jilu_liechu(guize_id: int | None = None,
                        shuliang: int = 50) -> list[dict]:
    if guize_id is None:
        return chaxun_duo(
            'SELECT j.*, g.mingcheng FROM gaojing_jilu j '
            'JOIN gaojing_guize g ON g.id = j.guize_id '
            'ORDER BY j.id DESC LIMIT ?', (shuliang,))
    return chaxun_duo(
        'SELECT j.*, g.mingcheng FROM gaojing_jilu j '
        'JOIN gaojing_guize g ON g.id = j.guize_id '
        'WHERE j.guize_id = ? ORDER BY j.id DESC LIMIT ?',
        (guize_id, shuliang))


# ---------------------------------------------------------------- 模型版本
def banben_chuangjian(renwu_id: int, lunci_hao: int, mingcheng: str,
                      canshu_wenjian: str, zhunquelv: float, sunshi: float,
                      biaoqian: str) -> int:
    return zhixing(
        'INSERT INTO moxing_banben (renwu_id, lunci_hao, mingcheng, '
        'canshu_wenjian, zhunquelv, sunshi, biaoqian) '
        'VALUES (?, ?, ?, ?, ?, ?, ?)',
        (renwu_id, lunci_hao, mingcheng, canshu_wenjian, zhunquelv, sunshi,
         biaoqian))


def banben_liechu(renwu_id: int | None = None) -> list[dict]:
    if renwu_id is None:
        return chaxun_duo(
            'SELECT b.*, r.mingcheng AS renwu_ming FROM moxing_banben b '
            'JOIN xunlian_renwu r ON r.id = b.renwu_id ORDER BY b.id DESC')
    return chaxun_duo(
        'SELECT b.*, r.mingcheng AS renwu_ming FROM moxing_banben b '
        'JOIN xunlian_renwu r ON r.id = b.renwu_id '
        'WHERE b.renwu_id = ? ORDER BY b.id DESC', (renwu_id,))


def banben_an_id(banben_id: int) -> dict | None:
    return chaxun_yi(
        'SELECT b.*, r.mingcheng AS renwu_ming, r.moxing_leixing '
        'FROM moxing_banben b JOIN xunlian_renwu r ON r.id = b.renwu_id '
        'WHERE b.id = ?', (banben_id,))


def banben_shanchu(banben_id: int) -> int:
    return zhixing_hang('DELETE FROM moxing_banben WHERE id = ?',
                        (banben_id,))


# ---------------------------------------------------------------- 实验
def shiyan_chuangjian(yonghu_id: int, mingcheng: str, canshu: str,
                      zhibiao: str, biaoqian: str) -> int:
    return zhixing(
        'INSERT INTO shiyan (yonghu_id, mingcheng, canshu, zhibiao, biaoqian) '
        'VALUES (?, ?, ?, ?, ?)', (yonghu_id, mingcheng, canshu, zhibiao,
                                   biaoqian))


def shiyan_liechu(yonghu_id: int | None = None) -> list[dict]:
    if yonghu_id is None:
        return chaxun_duo('SELECT * FROM shiyan ORDER BY id DESC')
    return chaxun_duo(
        'SELECT * FROM shiyan WHERE yonghu_id = ? ORDER BY id DESC',
        (yonghu_id,))


def shiyan_an_id(shiyan_id: int) -> dict | None:
    return chaxun_yi('SELECT * FROM shiyan WHERE id = ?', (shiyan_id,))


def shiyan_shanchu(shiyan_id: int, yonghu_id: int) -> int:
    return zhixing_hang(
        'DELETE FROM shiyan WHERE id = ? AND yonghu_id = ?',
        (shiyan_id, yonghu_id))


def tongzhi_charu(yonghu_id: int, biaoti: str, neirong: str = '',
                  leixing: str = 'info') -> int:
    return zhixing(
        'INSERT INTO tongzhi (yonghu_id, biaoti, neirong, leixing) '
        'VALUES (?, ?, ?, ?)', (yonghu_id, biaoti, neirong, leixing))


def tongzhi_liechu(yonghu_id: int, ye: int = 1, meiye: int = 20,
                   zhi_weidu: bool = False) -> dict:
    tiaojian = 'yonghu_id = ?'
    canshu = [yonghu_id]
    if zhi_weidu:
        tiaojian += ' AND yidu = 0'
    zong = chaxun_yi(f'SELECT COUNT(*) AS n FROM tongzhi WHERE {tiaojian}',
                     tuple(canshu))
    jilu = chaxun_duo(
        f'SELECT * FROM tongzhi WHERE {tiaojian} '
        'ORDER BY id DESC LIMIT ? OFFSET ?',
        tuple(canshu) + (meiye, (max(1, ye) - 1) * meiye))
    return {'items': jilu, 'total': int(zong['n']) if zong else 0,
            'page': ye, 'size': meiye}


def tongzhi_weidu_shu(yonghu_id: int) -> int:
    hang = chaxun_yi(
        'SELECT COUNT(*) AS n FROM tongzhi WHERE yonghu_id = ? AND yidu = 0',
        (yonghu_id,))
    return int(hang['n']) if hang else 0


def tongzhi_biaoji_yidu(yonghu_id: int, tongzhi_id: int | None = None) -> int:
    if tongzhi_id is None:
        return zhixing_hang(
            'UPDATE tongzhi SET yidu = 1 WHERE yonghu_id = ? AND yidu = 0',
            (yonghu_id,))
    return zhixing_hang(
        'UPDATE tongzhi SET yidu = 1 WHERE id = ? AND yonghu_id = ?',
        (tongzhi_id, yonghu_id))


def tongzhi_qingli(yonghu_id: int) -> int:
    return zhixing_hang('DELETE FROM tongzhi WHERE yonghu_id = ?',
                        (yonghu_id,))


def duilie_ru(renwu_id: int, youxian: int, qishi_lunci: int,
              zuida_changshi: int = 2, chaoshi_miao: int = 1800) -> None:
    zhixing(
        'INSERT INTO diaodu_duilie (renwu_id, youxian, qishi_lunci, '
        'zuida_changshi, chaoshi_miao, zhuangtai, changshi, cuowu_xiaoxi) '
        "VALUES (?, ?, ?, ?, ?, 'dengdai', 0, '') "
        'ON CONFLICT(renwu_id) DO UPDATE SET youxian = excluded.youxian, '
        'qishi_lunci = excluded.qishi_lunci, '
        'zuida_changshi = excluded.zuida_changshi, '
        'chaoshi_miao = excluded.chaoshi_miao, '
        "zhuangtai = 'dengdai', changshi = 0, cuowu_xiaoxi = '', "
        'qidong_shijian = NULL, jieshu_shijian = NULL',
        (renwu_id, youxian, qishi_lunci, zuida_changshi, chaoshi_miao))


def duilie_qu_dai(shuliang: int = 20) -> list[dict]:
    return chaxun_duo(
        "SELECT * FROM diaodu_duilie WHERE zhuangtai = 'dengdai' "
        'ORDER BY youxian DESC, renwu_id ASC LIMIT ?', (shuliang,))


def duilie_biaoji(renwu_id: int, zhuangtai: str, cuowu: str = '',
                  qishi_lunci: int | None = None) -> None:
    if zhuangtai == 'yunxing':
        if qishi_lunci is None:
            zhixing("UPDATE diaodu_duilie SET zhuangtai = 'yunxing', "
                    f"qidong_shijian = {XIANZAI} WHERE renwu_id = ?",
                    (renwu_id,))
        else:
            zhixing("UPDATE diaodu_duilie SET zhuangtai = 'yunxing', "
                    f"qidong_shijian = {XIANZAI}, qishi_lunci = ? "
                    'WHERE renwu_id = ?', (qishi_lunci, renwu_id))
        return
    if zhuangtai in ('wancheng', 'shibai', 'quxiao'):
        zhixing(
            'UPDATE diaodu_duilie SET zhuangtai = ?, cuowu_xiaoxi = ?, '
            f'jieshu_shijian = {XIANZAI} WHERE renwu_id = ?',
            (zhuangtai, cuowu, renwu_id))
        return
    zhixing('UPDATE diaodu_duilie SET zhuangtai = ? WHERE renwu_id = ?',
            (zhuangtai, renwu_id))


def duilie_chongshi(renwu_id: int, qishi_lunci: int, cuowu: str) -> None:
    zhixing(
        "UPDATE diaodu_duilie SET zhuangtai = 'dengdai', "
        'changshi = changshi + 1, qishi_lunci = ?, cuowu_xiaoxi = ? '
        'WHERE renwu_id = ?', (qishi_lunci, cuowu, renwu_id))


def duilie_liechu(zhuangtai: str = '') -> list[dict]:
    if zhuangtai:
        return chaxun_duo(
            'SELECT d.*, r.mingcheng, r.zhuangtai AS renwu_zhuangtai '
            'FROM diaodu_duilie d JOIN xunlian_renwu r ON r.id = d.renwu_id '
            'WHERE d.zhuangtai = ? ORDER BY d.youxian DESC, d.renwu_id',
            (zhuangtai,))
    return chaxun_duo(
        'SELECT d.*, r.mingcheng, r.zhuangtai AS renwu_zhuangtai '
        'FROM diaodu_duilie d JOIN xunlian_renwu r ON r.id = d.renwu_id '
        'ORDER BY d.youxian DESC, d.renwu_id')


def duilie_an_renwu(renwu_id: int) -> dict | None:
    return chaxun_yi('SELECT * FROM diaodu_duilie WHERE renwu_id = ?',
                     (renwu_id,))


def duilie_shanchu(renwu_id: int) -> None:
    zhixing('DELETE FROM diaodu_duilie WHERE renwu_id = ?', (renwu_id,))


def duilie_tongji() -> dict:
    return chaxun_yi(
        'SELECT COUNT(*) AS zongshu, '
        "SUM(CASE WHEN zhuangtai = 'dengdai' THEN 1 ELSE 0 END) AS dengdai, "
        "SUM(CASE WHEN zhuangtai = 'yunxing' THEN 1 ELSE 0 END) AS yunxing, "
        "SUM(CASE WHEN zhuangtai = 'wancheng' THEN 1 ELSE 0 END) AS wancheng, "
        "SUM(CASE WHEN zhuangtai = 'shibai' THEN 1 ELSE 0 END) AS shibai "
        'FROM diaodu_duilie') or {}


def peizhi_liechu() -> list[dict]:
    return chaxun_duo('SELECT * FROM xitong_peizhi ORDER BY jian')


def peizhi_an_jian(jian: str) -> dict | None:
    return chaxun_yi('SELECT * FROM xitong_peizhi WHERE jian = ?', (jian,))


def peizhi_baocun(jian: str, zhi: str, shuoming: str = '') -> None:
    zhixing(
        f'INSERT INTO xitong_peizhi (jian, zhi, shuoming, gengxin_shijian) '
        f'VALUES (?, ?, ?, {XIANZAI}) '
        'ON CONFLICT(jian) DO UPDATE SET zhi = excluded.zhi, '
        'shuoming = excluded.shuoming, gengxin_shijian = excluded.gengxin_shijian',
        (jian, zhi, shuoming))


def qingli_shibai_renwu() -> int:
    """服务重启时把卡在训练中的任务标记为异常。"""
    with lianjie() as lian:
        youbiao = lian.execute(
            f"UPDATE xunlian_renwu SET zhuangtai = 'yichang', "
            f"cuowu_xiaoxi = '服务重启，任务中断', jieshu_shijian = {XIANZAI} "
            "WHERE zhuangtai = 'xunlianzhong'"
        )
        lian.execute(
            "UPDATE renwu_canjiafang SET zhuangtai = 'diaoxian' "
            "WHERE renwu_id IN (SELECT id FROM xunlian_renwu WHERE zhuangtai = 'yichang')"
        )
        return int(youbiao.rowcount or 0)

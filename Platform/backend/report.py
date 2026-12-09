"""训练报告：把曲线、指标和隐私预算渲染成独立 HTML（内嵌 SVG）。"""

from html import escape

from backend import dao
from backend.db import YewuCuowu
from backend.services import xunlian_fuwu, yinsi_fuwu

KUAN = 760
GAO = 280
BIANJU = 46


def _zuobiao(dian: list[tuple[float, float]], kuan: int, gao: int):
    if not dian:
        return [], []
    xs = [x for x, _ in dian]
    ys = [y for _, y in dian]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    if x_max - x_min < 1e-12:
        x_max = x_min + 1
    if y_max - y_min < 1e-12:
        y_max = y_min + 1
    nei_kuan = kuan - BIANJU * 2
    nei_gao = gao - BIANJU * 2
    bian = []
    for x, y in dian:
        px = BIANJU + (x - x_min) / (x_max - x_min) * nei_kuan
        py = gao - BIANJU - (y - y_min) / (y_max - y_min) * nei_gao
        bian.append((round(px, 2), round(py, 2)))
    return bian, (y_min, y_max)


def zhexian_svg(points: list[tuple[float, float]], biaoti: str,
                yan: str = '#2b6cb0') -> str:
    """生成一条折线图的 SVG。"""
    bian, fanwei = _zuobiao(points, KUAN, GAO)
    if not bian:
        return '<p class="empty">暂无数据</p>'
    dian = ' '.join(f'{x},{y}' for x, y in bian)
    yuan = ''.join(
        f'<circle cx="{x}" cy="{y}" r="3.5" fill="{yan}"/>' for x, y in bian)
    wangge = ''.join(
        f'<line x1="{BIANJU}" y1="{BIANJU + i * (GAO - 2 * BIANJU) / 4}" '
        f'x2="{KUAN - BIANJU}" y2="{BIANJU + i * (GAO - 2 * BIANJU) / 4}" '
        'stroke="#e5e9f2" stroke-width="1"/>' for i in range(5))
    return f'''<svg viewBox="0 0 {KUAN} {GAO}" class="tu" role="img">
  <text x="{BIANJU}" y="22" fill="#1f2d3d" font-size="14" font-weight="600">{escape(biaoti)}</text>
  {wangge}
  <polyline points="{dian}" fill="none" stroke="{yan}" stroke-width="2.2"
            stroke-linejoin="round" stroke-linecap="round"/>
  {yuan}
  <text x="{BIANJU - 8}" y="{BIANJU + 4}" text-anchor="end" fill="#7a8699" font-size="11">{fanwei[1]:.2f}</text>
  <text x="{BIANJU - 8}" y="{GAO - BIANJU}" text-anchor="end" fill="#7a8699" font-size="11">{fanwei[0]:.2f}</text>
</svg>'''


def _biao(hang: list[list[str]], tou: list[str]) -> str:
    tou_html = ''.join(f'<th>{escape(x)}</th>' for x in tou)
    hang_html = ''.join(
        '<tr>' + ''.join(f'<td>{escape(str(x))}</td>' for x in h) + '</tr>'
        for h in hang)
    return f'<table><thead><tr>{tou_html}</tr></thead><tbody>{hang_html}</tbody></table>'


def renwu_baogao(yonghu: dict, renwu_id: int) -> str:
    renwu = xunlian_fuwu._qu_renwu(renwu_id)
    xunlian_fuwu._kejian(yonghu, renwu)
    lunci = dao.lunci_liechu(renwu_id)
    leiji = dao.yusuan_leiji(renwu_id)
    yusuan = yinsi_fuwu.yusuan_zonglan(renwu, leiji)

    sunshi_tu = zhexian_svg(
        [(int(x['lunci_hao']), float(x['sunshi'])) for x in lunci],
        '损失曲线', '#c05621')
    zhunqu_tu = zhexian_svg(
        [(int(x['lunci_hao']), float(x['zhunquelv'])) for x in lunci],
        '准确率曲线', '#2f855a')
    hang = [[x['lunci_hao'], f"{float(x['sunshi']):.4f}",
             f"{float(x['zhunquelv']):.4f}",
             f"{float(x['haoshi']):.3f}s", x['canjia_shu']] for x in lunci]
    biao = _biao(hang, ['轮次', '损失', '准确率', '耗时', '参与方'])

    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>训练报告 - {escape(renwu['mingcheng'])}</title>
<style>
  body {{ font-family: "Microsoft YaHei", sans-serif; color: #1f2d3d;
         max-width: 860px; margin: 32px auto; padding: 0 20px; }}
  h1 {{ font-size: 22px; }} h2 {{ font-size: 16px; margin-top: 26px; }}
  .meta {{ color: #7a8699; font-size: 13px; }}
  .tu {{ width: 100%; height: auto; background: #fff;
        border: 1px solid #e5e9f2; border-radius: 10px; margin: 8px 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border-bottom: 1px solid #e5e9f2; padding: 7px 10px; text-align: left; }}
  th {{ background: #f7f9fc; color: #4b5563; }}
  .ka {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 12px 0; }}
  .k {{ flex: 1; min-width: 160px; background: #f7f9fc; border-radius: 10px;
       padding: 12px 14px; }}
  .k b {{ display: block; font-size: 22px; margin-top: 4px; }}
  .empty {{ color: #7a8699; }}
</style></head><body>
<h1>{escape(renwu['mingcheng'])}</h1>
<div class="meta">任务 #{renwu['id']} · 状态 {escape(renwu['zhuangtai'])} ·
模型 {escape(renwu['moxing_leixing'])} · 创建者 {escape(renwu['chuangjianzhe_ming'])}</div>
<div class="ka">
  <div class="k">轮数<b>{len(lunci)} / {renwu['lunshu']}</b></div>
  <div class="k">累计 ε<b>{leiji:.2f} / {yusuan['shangxian']:g}</b></div>
  <div class="k">剩余预算<b>{yusuan['shengyu']:.2f}</b></div>
</div>
<h2>损失曲线</h2>{sunshi_tu}
<h2>准确率曲线</h2>{zhunqu_tu}
<h2>轮次明细</h2>{biao}
<p class="meta">本报告由平台自动生成，参数与指标来自任务记录。</p>
</body></html>'''

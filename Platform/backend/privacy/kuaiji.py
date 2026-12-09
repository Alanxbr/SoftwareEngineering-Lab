"""Rényi 差分隐私会计。

拉普拉斯机制按 L1 敏感度、高斯机制按 L2 敏感度计算 RDP 曲线；
多轮训练用 RDP 的可组合性相加，最后换算成 (ε, δ)-DP 的 ε。
相比“每轮 ε 直接相加”，RDP 给出的界通常更紧，适合写进隐私报告。
"""

import math

# 常用的 Rényi 阶数
ALPHA_LIEBIAO = [1.01, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 5.0,
                 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0, 32.0, 48.0, 64.0,
                 96.0, 128.0, 192.0, 256.0]


def lap_rdp(alpha: float, mingan_du: float, chidu: float) -> float:
    """拉普拉斯机制的 RDP：敏感度 Δ、噪声尺度 b = Δ/ε。"""
    if alpha <= 1.0:
        raise ValueError('Rényi 阶数 alpha 必须大于 1')
    if chidu <= 0:
        raise ValueError('噪声尺度必须大于 0')
    if mingan_du < 0:
        raise ValueError('敏感度不能为负')
    if mingan_du == 0:
        return 0.0
    z = mingan_du / chidu
    a = alpha
    yi = (a / (2 * a - 1)) * math.exp((a - 1) * z)
    er = ((a - 1) / (2 * a - 1)) * math.exp(-a * z)
    return math.log(yi + er) / (a - 1)


def gaosi_rdp(alpha: float, mingan_du: float, sigma: float) -> float:
    """高斯机制的 RDP：敏感度 Δ（L2）、噪声标准差 σ。"""
    if alpha <= 1.0:
        raise ValueError('Rényi 阶数 alpha 必须大于 1')
    if sigma <= 0:
        raise ValueError('噪声标准差必须大于 0')
    if mingan_du < 0:
        raise ValueError('敏感度不能为负')
    return alpha * (mingan_du ** 2) / (2 * (sigma ** 2))


def zonghe_rdp(lunshu: int, alpha: float, mingan_du: float,
               chidu: float, jizhi: str = 'laplace') -> float:
    """多轮相同机制的 RDP 组合（相加）。"""
    if lunshu < 0:
        raise ValueError('轮数不能为负')
    if jizhi == 'laplace':
        dan = lap_rdp(alpha, mingan_du, chidu)
    elif jizhi == 'gaussian':
        dan = gaosi_rdp(alpha, mingan_du, chidu)
    else:
        raise ValueError(f'未知机制：{jizhi}')
    return lunshu * dan


def rdp_dao_dp(eps_rdp: float, alpha: float, delta: float) -> float:
    """单个 (α, ε_RDP) 点换算成 (ε, δ)-DP 的 ε。"""
    if alpha <= 1.0:
        raise ValueError('Rényi 阶数 alpha 必须大于 1')
    if not 0 < delta < 1:
        raise ValueError('delta 必须在 (0, 1) 之间')
    return eps_rdp + math.log(1.0 / delta) / (alpha - 1)


def zuijia_alpha(lunshu: int, mingan_du: float, chidu: float,
                 delta: float = 1e-5, jizhi: str = 'laplace',
                 alphas: list[float] | None = None) -> dict:
    """在候选 α 上取最小值，返回最紧的 ε 与对应 α。"""
    alphas = alphas or ALPHA_LIEBIAO
    zuiyou = None
    quxian = []
    for a in alphas:
        rdp = zonghe_rdp(lunshu, a, mingan_du, chidu, jizhi)
        dp = rdp_dao_dp(rdp, a, delta)
        xiang = {'alpha': a, 'rdp': rdp, 'dp_eps': dp}
        quxian.append(xiang)
        if zuiyou is None or dp < zuiyou['dp_eps']:
            zuiyou = xiang
    return {'zuiyou': zuiyou, 'quxian': quxian}


def jiancheng_eps(lunshu: int, benlun_eps: float) -> float:
    """最简单的顺序组合界：每轮 ε 直接相加，作为对照。"""
    return lunshu * benlun_eps

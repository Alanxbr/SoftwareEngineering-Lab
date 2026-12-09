"""请求与响应数据模型。"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ZhuceRuku(BaseModel):
    yonghuming: str = Field(min_length=3, max_length=32)
    mima: str = Field(min_length=6, max_length=64)
    youxiang: str = Field(min_length=5, max_length=120)
    jiaose: Literal['tigongfang', 'shiyongfang'] = 'shiyongfang'

    @field_validator('yonghuming')
    @classmethod
    def jiancha_yonghuming(cls, zhi: str) -> str:
        # isalnum() 对中文也返回 True，必须限定 ASCII 才符合接口约定
        if not all(c.isascii() and (c.isalnum() or c in '_-') for c in zhi):
            raise ValueError('用户名只能包含字母、数字、下划线和短横线')
        return zhi

    @field_validator('youxiang')
    @classmethod
    def jiancha_youxiang(cls, zhi: str) -> str:
        if '@' not in zhi or '.' not in zhi.split('@')[-1]:
            raise ValueError('邮箱格式不正确')
        return zhi


class DengluRuku(BaseModel):
    yonghuming: str
    mima: str


class ShujujiRuku(BaseModel):
    mingcheng: str = Field(min_length=2, max_length=64)
    geshi: Literal['csv', 'json', 'parquet', 'npy'] = 'csv'
    daxiao: int = Field(gt=0, le=10 * 1024 * 1024 * 1024)
    yangben_shu: int = Field(gt=0, le=100_000_000)
    ziduan: list[str] = Field(default_factory=list)
    benzhi_lujing: str = Field(default='', max_length=300)
    tuomin_guize: str = Field(default='', max_length=300)

    @field_validator('ziduan')
    @classmethod
    def jiancha_ziduan(cls, zhi: list[str]) -> list[str]:
        jieguo = [x.strip() for x in zhi if x.strip()]
        if len(jieguo) != len(set(jieguo)):
            raise ValueError('字段名不能重复')
        return jieguo


class ShujuZhuangtaiRuku(BaseModel):
    zhuangtai: Literal['yijiaoyan', 'yitingyong']


class ShujuJiaoyanRuku(BaseModel):
    ziduan: list[str] = Field(default_factory=list)
    yangben_shu: int = Field(gt=0)
    geshi: str = 'csv'
    biaozhun_ziduan: list[str] = Field(default_factory=list)


class CanjiafangRuku(BaseModel):
    shujuji_id: int
    yangben_shu: int | None = Field(default=None, gt=0)


class RenwuRuku(BaseModel):
    mingcheng: str = Field(min_length=2, max_length=64)
    moxing_leixing: Literal['mlp_8_16_2'] = 'mlp_8_16_2'
    lunshu: int = Field(ge=1, le=50)
    piliang_daxiao: int = Field(ge=4, le=1024, default=16)
    xuexilv: float = Field(gt=0, le=1, default=0.05)
    yinsipi: float = Field(gt=0, le=10, default=0.5)
    jiancai_yuzhi: float = Field(gt=0, le=100, default=1.0)
    yusuan_shangxian: float = Field(gt=0, le=100, default=5.0)
    yunxing_moshi: Literal['moni', 'zhenshi'] = 'moni'
    # 限制参与方数量，避免一次创建几千个参与方拖垮创建与训练流程
    canjia: list[CanjiafangRuku] = Field(min_length=1, max_length=20)

    @field_validator('canjia')
    @classmethod
    def jiancha_canjia(cls, zhi: list[CanjiafangRuku]) -> list[CanjiafangRuku]:
        if len({x.shujuji_id for x in zhi}) != len(zhi):
            raise ValueError('同一数据集不能重复加入任务')
        return zhi


class GuanliYonghuRuku(BaseModel):
    zhuangtai: Literal['zhengchang', 'tingyong']


class GuanliRenwuRuku(BaseModel):
    zhuangtai: Literal['yiquxiao', 'yichang']
    yuanyin: str = Field(default='管理员操作', max_length=200)


class KehuduanGengxinRuku(BaseModel):
    lunci_hao: int = Field(gt=0, le=1_000_000)
    gengxin: list[float] = Field(min_length=1, max_length=100_000)
    yangben_shu: int = Field(gt=0, le=100_000_000)
    sunshi: float = Field(ge=0, le=1e12, default=0)
    zhunquelv: float = Field(ge=0, le=1, default=0)
    haoshi: float = Field(ge=0, le=1e9, default=0)


class ShuaxinRuku(BaseModel):
    shua_xin: str = Field(min_length=8, max_length=200)


class PeizhiRuku(BaseModel):
    zhi: str = Field(min_length=1, max_length=200)


class MobanCongRenwuRuku(BaseModel):
    renwu_id: int
    mingcheng: str = Field(min_length=1, max_length=64)


class MobanYingyongRuku(BaseModel):
    mingcheng: str | None = Field(default=None, max_length=64)


class GaojingRuku(BaseModel):
    mingcheng: str = Field(min_length=1, max_length=64)
    zhibiao: Literal['yichang_renwu', 'bingfa', 'cuowu_5xx',
                     'dengdai_duilie'] = 'yichang_renwu'
    bijiao: Literal['>', '>=', '<', '<='] = '>'
    yuzhi: float = Field(ge=0)
    jibie: Literal['info', 'warn', 'bad'] = 'warn'
    qiyong: bool = True


class BanbenRuku(BaseModel):
    renwu_id: int
    lunci_hao: int = Field(gt=0, le=1000)
    mingcheng: str = Field(min_length=1, max_length=64)
    biaoqian: str = Field(default='', max_length=200)


class ShiyanRuku(BaseModel):
    mingcheng: str = Field(min_length=1, max_length=64)
    canshu: dict = Field(default_factory=dict)
    zhibiao: dict = Field(default_factory=dict)
    biaoqian: str = Field(default='', max_length=200)


class YuceRuku(BaseModel):
    banben_id: int
    tezheng: list[float] = Field(min_length=1, max_length=1000)


class IdsRuku(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=50)


class WenjianRuku(BaseModel):
    neirong: str = Field(min_length=1, max_length=8_000_000)
    geshi: str = Field(default='csv', max_length=10)


class TongzhiMobanRuku(BaseModel):
    mingcheng: str = Field(min_length=1, max_length=64)
    biaoti: str = Field(min_length=1, max_length=120)
    neirong: str = Field(default='', max_length=500)
    leixing: Literal['info', 'warn', 'bad', 'good'] = 'info'


class PiliangShujuRuku(BaseModel):
    xiang: list[dict] = Field(min_length=1, max_length=50)


class PiliangBanbenRuku(BaseModel):
    xiang: list[dict] = Field(min_length=1, max_length=50)


class GonggaoRuku(BaseModel):
    biaoti: str = Field(min_length=1, max_length=120)
    neirong: str = Field(default='', max_length=2000)
    qiyong: bool = True


class PianhaoRuku(BaseModel):
    zhi: str = Field(min_length=0, max_length=100)


class PaiduiRuku(BaseModel):
    youxian: int = Field(ge=1, le=10, default=5)
    qishi_lunci: int = Field(ge=0, le=1000, default=0)
    zuida_changshi: int = Field(ge=0, le=10, default=2)
    chaoshi_miao: int = Field(ge=60, le=86400, default=1800)


class DaoruRuku(BaseModel):
    neirong: str = Field(min_length=1, max_length=200_000)


class TezhengRuku(BaseModel):
    lujing: str = Field(min_length=1, max_length=500)
    geshi: Literal['csv', 'json'] = 'csv'
    biaoqian_lie: str = Field(default='', max_length=64)
    peizhi: dict = Field(default_factory=dict)


class QiyueRuku(BaseModel):
    lujing: str = Field(min_length=1, max_length=500)
    geshi: Literal['csv', 'json'] = 'csv'
    biaoqian_lie: str = Field(default='', max_length=64)
    qiyue: dict = Field(default_factory=dict)


class ShujuGuandaoRuku(BaseModel):
    """数据管道请求：对提供方本地文件做清洗与质量检查，不上传原始数据。"""

    lujing: str = Field(min_length=1, max_length=500)
    geshi: Literal['csv', 'json'] = 'csv'
    biaoqian_lie: str = Field(default='', max_length=64)
    tianchong: Literal['junzhi', 'zhongweishu', 'zhongshu',
                       'changliang', 'none'] = 'junzhi'
    changliang: float = 0.0
    yichang: Literal['iqr', '3sigma', 'none'] = 'iqr'
    yichang_celve: Literal['jieduan', 'shanchu'] = 'jieduan'
    quchong: bool = False
    biaozhunhua: Literal['zscore', 'minmax', 'none'] = 'none'

"""边界与失败路径：DAO、服务、训练协调器、数据读取、配置与种子。

单元测试除了正常路径，更要覆盖"出错时"的行为：坏数据、非法状态、
并发上限、后台线程失灵。这些分支平时跑不到，一旦触发就是线上事故。
"""

import random
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from pydantic import ValidationError

from backend import config, dao, db, seed, security
from backend.db import YewuCuowu
from backend.federated import shuju as f_shuju, xietiao
from backend.schemas import (CanjiafangRuku, DengluRuku, KehuduanGengxinRuku,
                             RenwuRuku, ShujuJiaoyanRuku, ShujujiRuku, ZhuceRuku)
from backend.services import (guanli_fuwu, kehuduan_fuwu, shuju_fuwu,
                              xunlian_fuwu, yinsi_fuwu, yonghu_fuwu)


def _yonghu(ming):
    return dao.yonghu_an_ming(ming)


def _xin_shujuji(ming, tigong='tigong1', yangben=100):
    return dao.chuangjian_shujuji(_yonghu(tigong)['id'], {
        'mingcheng': f'{ming}_{uuid.uuid4().hex[:6]}', 'geshi': 'csv',
        'daxiao': 1024, 'yangben_shu': yangben,
        'ziduan': ['a', 'b', 'label']})


def _xin_renwu(ming, lunshu=2, shangxian=2.0, moshi='moni'):
    sid = _xin_shujuji('任务数据')
    s = dao.shujuji_an_id(sid)
    return dao.chuangjian_renwu(_yonghu('shiyong1')['id'], {
        'mingcheng': f'{ming}_{uuid.uuid4().hex[:6]}',
        'moxing_leixing': 'mlp_8_16_2', 'lunshu': lunshu,
        'piliang_daxiao': 16, 'xuexilv': 0.05, 'yinsipi': 0.5,
        'jiancai_yuzhi': 1.0, 'yusuan_shangxian': shangxian,
        'yunxing_moshi': moshi},
        [{'yonghu_id': int(s['tigongfang_id']), 'shujuji_id': int(s['id']),
          'yangben_shu': 100}])


def _renwu_shuru(ming, canjia):
    return RenwuRuku(
        mingcheng=ming, moxing_leixing='mlp_8_16_2', lunshu=1,
        piliang_daxiao=16, xuexilv=0.05, yinsipi=0.5, jiancai_yuzhi=1.0,
        yusuan_shangxian=2.0, yunxing_moshi='moni',
        canjia=[CanjiafangRuku(shujuji_id=sid, yangben_shu=ys)
                for sid, ys in canjia])


class DaoBianjieTest(unittest.TestCase):
    def test_yonghu_liechu_feiguanli_guolv(self):
        jieguo = dao.yonghu_liechu(1, 100, guanli=False)
        self.assertTrue(all(x['jiaose'] != 'guanliyuan'
                            for x in jieguo['items']))
        self.assertTrue(all('mima_hash' not in x for x in jieguo['items']))

    def test_shujuji_liechu_an_tigongfang(self):
        t = _yonghu('tigong1')
        jieguo = dao.shujuji_liechu(t['id'], True, 1, 100)
        self.assertTrue(all(x['tigongfang_id'] == t['id']
                            for x in jieguo['items']))

    def test_jiedu_ziduan_huai_json(self):
        sid = _xin_shujuji('坏字段数据集')
        db.zhixing("UPDATE shujuji SET ziduan = 'not-json' WHERE id = ?", (sid,))
        self.assertEqual(dao.shujuji_an_id(sid)['ziduan'], [])

    def test_gengxin_liechu_huai_json(self):
        rid = _xin_renwu('坏更新任务')
        db.zhixing(
            'INSERT INTO renwu_gengxin (renwu_id, lunci_hao, yonghu_id, '
            'gengxin, yangben_shu) VALUES (?, 1, ?, ?, 10)',
            (rid, _yonghu('tigong1')['id'], 'oops'))
        self.assertEqual(dao.gengxin_liechu(rid, 1)[0]['gengxin'], [])

    def test_renwu_liechu_an_zhuangtai(self):
        jieguo = dao.renwu_liechu(None, 'guanliyuan', 'yiwancheng', 1, 100)
        self.assertTrue(all(x['zhuangtai'] == 'yiwancheng'
                            for x in jieguo['items']))

    def test_renwu_gengxin_zhuangtai_sanzhi(self):
        rid = _xin_renwu('状态三支任务')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        self.assertIsNotNone(dao.renwu_an_id(rid)['qidong_shijian'])
        dao.renwu_gengxin_zhuangtai(rid, 'daichufa')
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'daichufa')
        dao.renwu_gengxin_zhuangtai(rid, 'yiwancheng')
        self.assertIsNotNone(dao.renwu_an_id(rid)['jieshu_shijian'])

    def test_renwu_tiaojian_zhuangtai_qianzhi(self):
        rid = _xin_renwu('条件迁移任务')
        self.assertFalse(dao.renwu_tiaojian_zhuangtai(
            rid, 'xunlianzhong', 'yiwancheng'))
        self.assertTrue(dao.renwu_tiaojian_zhuangtai(rid, 'daichufa', 'yiquxiao'))

    def test_canjiafang_shuliang_yu_lunci_zuixin(self):
        rid = _xin_renwu('计数任务')
        self.assertEqual(dao.canjiafang_shuliang(rid), 1)
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, 'a.json', 1)
        dao.charu_lunci(rid, 2, 0.5, 0.7, 0.1, 'b.json', 1)
        self.assertEqual(dao.lunci_zuixin(rid)['lunci_hao'], 2)

    def test_rizhi_riqi_buzheng_yu_guolv(self):
        from datetime import date
        t = _yonghu('tigong1')
        dao.xie_rizhi(t['id'], '边界日志', 'xitong', None, 'shibai',
                      '测试', '5.5.5.5')
        jintian = date.today().isoformat()
        jieguo = dao.rizhi_liechu('边界日志', 'shibai', 'tigong1',
                                  jintian, jintian, 1, 10)
        self.assertGreaterEqual(jieguo['total'], 1)
        self.assertEqual(jieguo['items'][0]['kehu_ip'], '5.5.5.5')

    def test_qingli_shibai_renwu(self):
        rid = _xin_renwu('重启清理任务')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        self.assertGreaterEqual(dao.qingli_shibai_renwu(), 1)
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yichang')
        self.assertEqual(dao.canjiafang_an_renwu(rid)[0]['zhuangtai'], 'diaoxian')


class ShujuFuwuBianjieTest(unittest.TestCase):
    def test_dengji_jiaoyan_bu_tongguo_pao_4005(self):
        with self.assertRaises(YewuCuowu) as e:
            shuju_fuwu.dengji(_yonghu('tigong1'), ShujujiRuku(
                mingcheng='非法字段集' + uuid.uuid4().hex[:4], geshi='csv',
                daxiao=1000, yangben_shu=10, ziduan=['a b']))
        self.assertEqual(e.exception.cuowu_ma, 4005)

    def test_liechu_sanzhong_juese(self):
        admin = _yonghu('admin')
        tg = _yonghu('tigong1')
        sy = _yonghu('shiyong1')
        self.assertIn('items', shuju_fuwu.liechu(admin))
        self.assertTrue(all(x['tigongfang_id'] == tg['id']
                            for x in shuju_fuwu.liechu(tg)['items']))
        gong = shuju_fuwu.liechu(sy)['items']
        self.assertTrue(all('benzhi_lujing' not in x for x in gong))

    def test_qu_bucunzai_yu_tingyong_feisuoyouzhe(self):
        with self.assertRaises(YewuCuowu) as e:
            shuju_fuwu.qu(_yonghu('shiyong1'), 999999)
        self.assertEqual(e.exception.cuowu_ma, 4040)
        sid = _xin_shujuji('停用权限')
        shuju_fuwu.gengxin_zhuangtai(_yonghu('tigong1'), sid, 'yitingyong')
        self.assertIn('benzhi_lujing', shuju_fuwu.qu(_yonghu('admin'), sid))
        with self.assertRaises(YewuCuowu) as e:
            shuju_fuwu.qu(_yonghu('shiyong1'), sid)
        self.assertEqual(e.exception.cuowu_ma, 4030)

    def test_gengxin_zhuangtai_bucunzai(self):
        with self.assertRaises(YewuCuowu) as e:
            shuju_fuwu.gengxin_zhuangtai(_yonghu('tigong1'), 999999, 'yitingyong')
        self.assertEqual(e.exception.cuowu_ma, 4040)

    def test_jiaoyan_biaozhun_ziduan_quan_dou_cunzai(self):
        # 变异/分支覆盖补测：biaozhun_ziduan 非空但全部存在，不应报缺失
        jieguo = shuju_fuwu.jiaoyan(ShujuJiaoyanRuku(
            ziduan=['age', 'label'], yangben_shu=10, geshi='csv',
            biaozhun_ziduan=['age', 'label']))
        self.assertTrue(jieguo['tongguo'])
        self.assertEqual(jieguo['wenti'], [])


class XunlianFuwuBianjieTest(unittest.TestCase):
    def test_xiangqing_wu_lunci(self):
        # 分支覆盖补测：没有任何轮次时详情接口不应访问轮次字段
        rid = _xin_renwu('无轮次详情')
        jieguo = xunlian_fuwu.xiangqing(_yonghu('shiyong1'), rid)
        self.assertEqual(jieguo['lunci'], [])
        self.assertEqual(jieguo['jindu'], 0.0)

    def test_xiangqing_lunci_wu_canshu_wenjian(self):
        # 分支覆盖补测：轮次记录存在但参数文件为空时跳过 basename
        rid = _xin_renwu('轮次无参数字段')
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, '', 1)
        jieguo = xunlian_fuwu.xiangqing(_yonghu('shiyong1'), rid)
        self.assertEqual(jieguo['lunci'][0]['canshu_wenjian'], '')

    def test_chuangjian_ling_canjiafang(self):
        shuru = RenwuRuku.model_construct(
            mingcheng='空参与方', moxing_leixing='mlp_8_16_2', lunshu=1,
            piliang_daxiao=16, xuexilv=0.05, yinsipi=0.5, jiancai_yuzhi=1.0,
            yusuan_shangxian=2.0, yunxing_moshi='moni', canjia=[])
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.chuangjian(_yonghu('shiyong1'), shuru)
        self.assertEqual(e.exception.cuowu_ma, 4003)

    def test_chuangjian_gezhong_jujue(self):
        sy = _yonghu('shiyong1')
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.chuangjian(
                _yonghu('tigong1'),
                _renwu_shuru('角色', [(_xin_shujuji('角色'), None)]))
        self.assertEqual(e.exception.cuowu_ma, 4030)
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.chuangjian(sy, _renwu_shuru('不存在', [(999999, None)]))
        self.assertEqual(e.exception.cuowu_ma, 4003)
        sid = _xin_shujuji('停用建任务')
        shuju_fuwu.gengxin_zhuangtai(_yonghu('tigong1'), sid, 'yitingyong')
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.chuangjian(sy, _renwu_shuru('停用', [(sid, None)]))
        self.assertEqual(e.exception.cuowu_ma, 4003)
        sid2 = _xin_shujuji('样本上限', yangben=100)
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.chuangjian(sy, _renwu_shuru('超样本', [(sid2, 999999)]))
        self.assertEqual(e.exception.cuowu_ma, 4005)

    def test_qidong_shibai_fenzhi(self):
        sy = _yonghu('shiyong1')
        rid = _xin_renwu('启动无参与方')
        db.zhixing('DELETE FROM renwu_canjiafang WHERE renwu_id = ?', (rid,))
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.qidong(sy, rid)
        self.assertEqual(e.exception.cuowu_ma, 4003)

        rid2 = _xin_renwu('启动提供方停用')
        t = _yonghu('tigong1')
        dao.yonghu_gengxin_zhuangtai(t['id'], 'tingyong')
        try:
            with self.assertRaises(YewuCuowu) as e:
                xunlian_fuwu.qidong(sy, rid2)
            self.assertEqual(e.exception.cuowu_ma, 4003)
        finally:
            dao.yonghu_gengxin_zhuangtai(t['id'], 'zhengchang')

        rid3 = _xin_renwu('启动单轮超额')
        db.zhixing('UPDATE xunlian_renwu SET yusuan_shangxian = 0.1 WHERE id = ?',
                   (rid3,))
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.qidong(sy, rid3)
        self.assertEqual(e.exception.cuowu_ma, 4001)

        rid4 = _xin_renwu('启动总预算不足', lunshu=10)
        db.zhixing('UPDATE xunlian_renwu SET yusuan_shangxian = 2.0 WHERE id = ?',
                   (rid4,))
        with self.assertRaises(YewuCuowu) as e:
            xunlian_fuwu.qidong(sy, rid4)
        self.assertEqual(e.exception.cuowu_ma, 4001)

        rid5 = _xin_renwu('启动并发上限')
        with mock.patch('backend.federated.xietiao.bingfa_shu', return_value=3):
            with self.assertRaises(YewuCuowu) as e:
                xunlian_fuwu.qidong(sy, rid5)
        self.assertEqual(e.exception.cuowu_ma, 4005)
        with mock.patch('backend.dao.renwu_tiaojian_zhuangtai',
                        return_value=False):
            with self.assertRaises(YewuCuowu) as e:
                xunlian_fuwu.qidong(sy, rid5)
        self.assertEqual(e.exception.cuowu_ma, 4004)
        with mock.patch('backend.federated.xietiao.qidong', return_value=False):
            with self.assertRaises(YewuCuowu) as e:
                xunlian_fuwu.qidong(sy, rid5)
        self.assertEqual(e.exception.cuowu_ma, 4005)
        self.assertEqual(dao.renwu_an_id(rid5)['zhuangtai'], 'daichufa')


class YonghuFuwuBianjieTest(unittest.TestCase):
    def test_liechu_feiguanliyuan(self):
        with self.assertRaises(YewuCuowu) as e:
            yonghu_fuwu.liechu(_yonghu('tigong1'), 1, 20)
        self.assertEqual(e.exception.cuowu_ma, 4030)
        self.assertIn('items', yonghu_fuwu.liechu(_yonghu('admin'), 1, 20))

    def test_gengxin_zhuangtai_fenzhi(self):
        admin = _yonghu('admin')
        with self.assertRaises(YewuCuowu) as e:
            yonghu_fuwu.gengxin_zhuangtai(_yonghu('tigong1'), 1, 'tingyong')
        self.assertEqual(e.exception.cuowu_ma, 4030)
        with self.assertRaises(YewuCuowu) as e:
            yonghu_fuwu.gengxin_zhuangtai(admin, 999999, 'tingyong')
        self.assertEqual(e.exception.cuowu_ma, 4040)
        with self.assertRaises(YewuCuowu) as e:
            yonghu_fuwu.gengxin_zhuangtai(admin, admin['id'], 'tingyong')
        self.assertEqual(e.exception.cuowu_ma, 4030)

    def test_zhuce_mima_qiangdu_4005(self):
        shuru = ZhuceRuku.model_construct(
            yonghuming='weak_' + uuid.uuid4().hex[:6], mima='1',
            youxiang='a@b.com', jiaose='shiyongfang')
        with self.assertRaises(YewuCuowu) as e:
            yonghu_fuwu.zhuce(shuru)
        self.assertEqual(e.exception.cuowu_ma, 4005)


class KehuduanBianjieTest(unittest.TestCase):
    def test_tijiao_lunci_bianhua_yu_feifa_shuzhi(self):
        rid = _xin_renwu('客户端边界')
        db.zhixing("UPDATE xunlian_renwu SET zhuangtai = 'xunlianzhong', "
                   'dangqian_lunci = 2 WHERE id = ?', (rid,))
        t = _yonghu('tigong1')
        with self.assertRaises(YewuCuowu) as e:
            kehuduan_fuwu.tijiao(t, rid, KehuduanGengxinRuku(
                lunci_hao=1, gengxin=[0.0] * 178, yangben_shu=10))
        self.assertEqual(e.exception.cuowu_ma, 4004)
        with self.assertRaises(YewuCuowu) as e:
            kehuduan_fuwu.tijiao(t, rid, KehuduanGengxinRuku(
                lunci_hao=2, gengxin=[float('nan')] * 178, yangben_shu=10))
        self.assertEqual(e.exception.cuowu_ma, 4005)


class XietiaoFengxianTest(unittest.TestCase):
    """训练协调器的失败路径。同步调用 _yunxing，避免线程带来的不确定性。"""

    def test_yunxing_renwu_bucunzai(self):
        xietiao._yunxing(999999)

    def test_yunxing_meiyou_canjiafang(self):
        rid = _xin_renwu('无参与方训练')
        db.zhixing('DELETE FROM renwu_canjiafang WHERE renwu_id = ?', (rid,))
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        xietiao._yunxing(rid)
        renwu = dao.renwu_an_id(rid)
        self.assertEqual(renwu['zhuangtai'], 'yichang')
        self.assertIn('参与方', renwu['cuowu_xiaoxi'])

    def test_yunxing_zhuangtai_yibian(self):
        rid = _xin_renwu('状态已变训练')
        xietiao._yunxing(rid)
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'daichufa')

    def test_yunxing_quexi_canjiafang_gengxin(self):
        rid = _xin_renwu('缺更新训练', moshi='zhenshi')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        with mock.patch.object(xietiao, 'FEDENG_CHAOSHI', 0.05), \
                mock.patch('backend.federated.xietiao.time.sleep'):
            xietiao._yunxing(rid)
        renwu = dao.renwu_an_id(rid)
        self.assertEqual(renwu['zhuangtai'], 'yichang')
        self.assertIn('缺少参与方更新', renwu['cuowu_xiaoxi'])

    def test_yunxing_yewu_yichang(self):
        rid = _xin_renwu('预算异常训练')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        with mock.patch('backend.services.yinsi_fuwu.jiancha_yusuan',
                        side_effect=YewuCuowu(4001, '预算异常')):
            xietiao._yunxing(rid)
        renwu = dao.renwu_an_id(rid)
        self.assertEqual(renwu['zhuangtai'], 'yichang')
        self.assertIn('预算异常', renwu['cuowu_xiaoxi'])

    def test_yunxing_qita_yichang(self):
        rid = _xin_renwu('运行异常训练')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        with mock.patch.object(xietiao, '_zhixing_benlun',
                               side_effect=RuntimeError('boom')):
            xietiao._yunxing(rid)
        renwu = dao.renwu_an_id(rid)
        self.assertEqual(renwu['zhuangtai'], 'yichang')
        self.assertIn('训练失败', renwu['cuowu_xiaoxi'])

    def test_yunxing_luoku_qiangu_quxiao(self):
        rid = _xin_renwu('落库前取消训练', lunshu=1)
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        zheng = dao.renwu_an_id(rid)
        quxiao = dict(zheng, zhuangtai='yiquxiao')
        with mock.patch('backend.dao.renwu_an_id',
                        side_effect=[zheng, zheng, zheng, quxiao, quxiao]):
            xietiao._yunxing(rid)
        self.assertNotEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yiwancheng')

    def test_wancheng_qian_zhuangtai_bian_bu_fugai(self):
        rid = _xin_renwu('完成前变更训练', lunshu=1)
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        with mock.patch('backend.dao.renwu_tiaojian_zhuangtai',
                        return_value=False):
            xietiao._yunxing(rid)
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'xunlianzhong')

    def test_shibai_bu_fugai_yiwancheng(self):
        xietiao._shibai(999999, '不存在')
        rid = _xin_renwu('已完成不动', lunshu=1)
        dao.renwu_gengxin_zhuangtai(rid, 'yiwancheng')
        xietiao._shibai(rid, '迟到异常')
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yiwancheng')
        rid2 = _xin_renwu('未训练不标记')
        xietiao._shibai(rid2, '迟到异常')
        self.assertEqual(dao.renwu_an_id(rid2)['zhuangtai'], 'daichufa')

    def test_shibai_dui_jieshu_renwu_bu_dong_canjiafang(self):
        # 变异测试发现：只看任务终态无法区分"提前返回"和"靠条件更新兜底"，
        # 这里把条件更新替换为成功，直接断言参与方状态没有被改。
        rid = _xin_renwu('失败不碰参与方', lunshu=1)
        dao.renwu_gengxin_zhuangtai(rid, 'yiwancheng')
        with mock.patch('backend.dao.renwu_tiaojian_zhuangtai',
                        return_value=True):
            xietiao._shibai(rid, '迟到异常')
        self.assertEqual(dao.canjiafang_an_renwu(rid)[0]['zhuangtai'],
                         'daixunlian')

    def test_dangqian_canshu_fenzhi(self):
        rid = _xin_renwu('参数读取任务')
        self.assertEqual(len(xietiao.dangqian_canshu(rid, 1)), 178)
        self.assertEqual(len(xietiao.dangqian_canshu(rid, 2)), 178)
        lujing = xietiao._baocun_canshu(rid, 1, [0.5] * 178)
        dao.charu_lunci(rid, 1, 1.0, 0.5, 0.1, lujing, 1)
        jieguo = xietiao.dangqian_canshu(rid, 2)
        self.assertAlmostEqual(jieguo[0], 0.5)

    def test_baocun_yu_duqu_wangfan(self):
        lujing = xietiao._baocun_canshu(9999, 3, [1.0, 2.0])
        self.assertEqual(xietiao.duqu_canshu(lujing), [1.0, 2.0])

    def test_qidong_bingfa_shangxian(self):
        with mock.patch.object(xietiao, '_YUNXING', {1, 2, 3}):
            self.assertFalse(xietiao.qidong(99))

    def test_zhixing_benlun_zhenshi_dengdai_zhong_quxiao(self):
        rid = _xin_renwu('真实等待变更', moshi='zhenshi')
        renwu = dao.renwu_an_id(rid)
        dao.renwu_gengxin_zhuangtai(rid, 'yiquxiao')
        canjia = dao.canjiafang_an_renwu(rid)
        xietiao._zhixing_benlun(dict(renwu, zhuangtai='xunlianzhong'),
                                1, [0.0] * 178, canjia)
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yiquxiao')

    def test_yunxing_baohu_zhuabhuo_yichang(self):
        rid = _xin_renwu('线程兜底任务')
        dao.renwu_gengxin_zhuangtai(rid, 'xunlianzhong')
        with mock.patch.object(xietiao, '_yunxing',
                               side_effect=RuntimeError('线程炸了')):
            xietiao._yunxing_baohu(rid)
        self.assertEqual(dao.renwu_an_id(rid)['zhuangtai'], 'yichang')


class JiazaiCsvTest(unittest.TestCase):
    def _wenjian(self, neirong):
        wen = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False,
                                          encoding='utf-8')
        wen.write(neirong)
        wen.close()
        return Path(wen.name)

    def test_wenjian_bucunzai(self):
        with self.assertRaises(FileNotFoundError):
            f_shuju.jiazai_csv(r'D:\no\such\data.csv')

    def test_tiaoguo_konghang_feishuzhi_danlie(self):
        lujing = self._wenjian('1,2,3,0\n\nabc,def,1\n9\n4,5,6,1\n')
        try:
            X, y = f_shuju.jiazai_csv(lujing, weidu=4)
        finally:
            lujing.unlink()
        self.assertEqual(X.shape, (2, 4))
        self.assertEqual(y.tolist(), [0, 1])

    def test_tezheng_buduiqi_zidong_qiping(self):
        # 每行特征数不同时也要能读：不足补零，超出截断
        lujing = self._wenjian('1,2,3,0\n4,5,6,7,8,1\n')
        try:
            X, y = f_shuju.jiazai_csv(lujing, weidu=4)
        finally:
            lujing.unlink()
        self.assertEqual(X.shape, (2, 4))
        self.assertEqual(y.tolist(), [0, 1])

    def test_tezheng_padding(self):
        lujing = self._wenjian('1,2,3,0\n')
        try:
            X, _ = f_shuju.jiazai_csv(lujing, weidu=6)
        finally:
            lujing.unlink()
        self.assertEqual(X.shape, (1, 6))
        self.assertEqual(X[0, 3:].tolist(), [0.0, 0.0, 0.0])

    def test_meiyou_youxiao_yangben(self):
        lujing = self._wenjian('a\nb\n')
        try:
            with self.assertRaises(ValueError):
                f_shuju.jiazai_csv(lujing)
        finally:
            lujing.unlink()


class YinsiBianjieTest(unittest.TestCase):
    def test_jiagong_xian_jiancai_zai_jiazao(self):
        jieguo = yinsi_fuwu.jiagong([10.0, 0.0], 0.5, 1.0, random.Random(7))
        self.assertEqual(len(jieguo), 2)
        self.assertNotEqual(jieguo[0], 10.0)

    def test_jiazao_yinsipi_feizheng(self):
        with self.assertRaises(YewuCuowu) as e:
            yinsi_fuwu.jiazao([0.0], 0.0, 1.0)
        self.assertEqual(e.exception.cuowu_ma, 4005)

    def test_ke_xunlian_lunshu_feizheng(self):
        with self.assertRaises(YewuCuowu) as e:
            yinsi_fuwu.ke_xunlian_lunshu(5.0, 0.0)
        self.assertEqual(e.exception.cuowu_ma, 4005)

    def test_jiancha_yusuan_qiahao_yongwan_yunxu(self):
        # 变异测试发现：预算恰好等于上限时是否放行没有用例覆盖
        self.assertAlmostEqual(
            yinsi_fuwu.jiancha_yusuan(1.5, 0.5, 2.0), 2.0)


class BeifenQingliTest(unittest.TestCase):
    def test_beifen_baoliu_qingli_jiu_wenjian(self):
        from datetime import datetime as ShiJian
        shijian = iter([ShiJian(2030, 1, 1, 0, 0, i) for i in range(1, 6)])

        class _JiaShiJian:
            @staticmethod
            def now():
                return next(shijian)

        admin = _yonghu('admin')
        with mock.patch('backend.services.guanli_fuwu.datetime', _JiaShiJian):
            guanli_fuwu.beifen(admin)
            guanli_fuwu.beifen(admin)
            with mock.patch.object(guanli_fuwu, 'BEIFEN_BAOLIU', 1):
                guanli_fuwu.beifen(admin)
        shengyu = list(guanli_fuwu.BEIFEN_MULU.glob('pingtai_2030*.db'))
        self.assertEqual(len(shengyu), 1)


class SeedBanbenTest(unittest.TestCase):
    def test_beifen_jiu_ku(self):
        lujing = seed._beifen_jiu_ku()
        self.assertTrue(lujing.exists())
        self.assertGreater(lujing.stat().st_size, 0)

    def test_qingkong_zhixing_qingli(self):
        lianjia = mock.MagicMock()
        with mock.patch('backend.seed.db.lianjie') as lianjie_mock:
            lianjie_mock.return_value.__enter__.return_value = lianjia
            seed._qingkong()
        self.assertEqual(lianjia.execute.call_count, 9)
        self.assertTrue(lianjia.execute.call_args_list[0][0][0]
                        .startswith('DELETE FROM'))

    def test_chushihua_shuju_jiu_banben_chongjian(self):
        with mock.patch('backend.seed.db.qu_banben', return_value=1), \
                mock.patch('backend.seed.dao.yonghu_an_ming',
                           return_value={'id': 1}), \
                mock.patch('backend.seed._beifen_jiu_ku') as bf, \
                mock.patch('backend.seed._qingkong') as qk, \
                mock.patch('backend.seed._xieru_yanshi') as xr, \
                mock.patch('backend.seed.db.she_banben') as sb:
            seed.chushihua_shuju()
        bf.assert_called_once()
        qk.assert_called_once()
        xr.assert_called_once()
        sb.assert_called_once_with(seed.YANSHI_BANBEN)

    def test_chushihua_shuju_yibanben_tiaoguo(self):
        from backend import db as db_mokuai
        yuan = db_mokuai.qu_banben()
        try:
            seed.chushihua_shuju()
            self.assertEqual(db_mokuai.qu_banben(), yuan)
        finally:
            db_mokuai.she_banben(yuan)


class SchemasBianjieTest(unittest.TestCase):
    def test_yonghuming_feifa_zifu(self):
        # isalnum() 对中文返回 True，曾经让中文用户名绕过校验
        for ming in ('bad name', '有中文'):
            with self.assertRaises(ValidationError):
                ZhuceRuku(yonghuming=ming, mima='123456', youxiang='a@b.com')

    def test_ziduan_chongfu(self):
        with self.assertRaises(ValidationError):
            ShujujiRuku(mingcheng='x', geshi='csv', daxiao=1, yangben_shu=1,
                        ziduan=['a', 'a'])

    def test_canjia_shujuji_chongfu(self):
        with self.assertRaises(ValidationError):
            RenwuRuku(mingcheng='x', lunshu=1, canjia=[
                CanjiafangRuku(shujuji_id=1), CanjiafangRuku(shujuji_id=1)])


class PeizhiAnquanTest(unittest.TestCase):
    def test_qu_miyao_du_wenjian_fenzhi(self):
        yuan = config._MIYAO_HUANCUN
        try:
            config._MIYAO_HUANCUN = None
            diyi = config.qu_miyao()
            config._MIYAO_HUANCUN = None
            dier = config.qu_miyao()
            self.assertEqual(diyi, dier)
        finally:
            config._MIYAO_HUANCUN = yuan

    def test_qu_miyao_shengcheng_xin_miyao(self):
        with tempfile.TemporaryDirectory() as mulu:
            lujing = Path(mulu) / 'jwt.key'
            with mock.patch.object(config, 'MIYAO_LUJING', lujing), \
                    mock.patch.object(config, '_MIYAO_HUANCUN', None):
                miyao = config.qu_miyao()
                self.assertTrue(lujing.exists())
                self.assertEqual(lujing.read_text(encoding='utf-8'), miyao)

    def test_yanzheng_mima_huai_hash(self):
        self.assertFalse(security.yanzheng_mima('123456', 'not-a-hash'))

    def test_jiancha_mima_qiangdu(self):
        self.assertIsNotNone(security.jiancha_mima_qiangdu('12345'))
        self.assertIsNotNone(security.jiancha_mima_qiangdu('a' * 65))
        self.assertIsNotNone(security.jiancha_mima_qiangdu(' 123456'))
        self.assertIsNone(security.jiancha_mima_qiangdu('123456'))


if __name__ == '__main__':
    unittest.main()

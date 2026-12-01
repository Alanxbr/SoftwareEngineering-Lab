"""训练协调器：加权聚合的校验分支与参数读取。"""

import json
import os
import tempfile
import unittest

from backend.federated import xietiao

WEIDU = 178


class JuheTest(unittest.TestCase):
    def test_an_yangben_shu_jiaquan(self):
        cans = [0.0] * WEIDU
        geng = [
            {'yonghu_id': 1, 'gengxin': [0.1] * WEIDU},
            {'yonghu_id': 2, 'gengxin': [0.3] * WEIDU},
        ]
        canjia = [
            {'yonghu_id': 1, 'yangben_shu': 100},
            {'yonghu_id': 2, 'yangben_shu': 300},
        ]
        jieguo = xietiao._juhe(cans, geng, canjia)
        self.assertAlmostEqual(jieguo[0], (0.1 * 100 + 0.3 * 300) / 400, places=9)

    def test_weidu_buhe_pao_cuowu(self):
        with self.assertRaises(ValueError):
            xietiao._juhe([0.0] * WEIDU,
                          [{'yonghu_id': 1, 'gengxin': [0.0] * 10}],
                          [{'yonghu_id': 1, 'yangben_shu': 1}])

    def test_yangben_shu_wuxiao_pao_cuowu(self):
        # 更新来自不在参与方列表里的用户，总样本数为 0
        with self.assertRaises(ValueError):
            xietiao._juhe([0.0] * WEIDU,
                          [{'yonghu_id': 9, 'gengxin': [0.0] * WEIDU}],
                          [{'yonghu_id': 1, 'yangben_shu': 1}])

    def test_feifa_shuzhi_pao_cuowu(self):
        with self.assertRaises(ValueError):
            xietiao._juhe([0.0] * WEIDU,
                          [{'yonghu_id': 1, 'gengxin': [float('nan')] * WEIDU}],
                          [{'yonghu_id': 1, 'yangben_shu': 1}])


class CanshuTest(unittest.TestCase):
    def test_chushi_canshu_suirenwu_wending(self):
        a = xietiao.chushi_canshu(1)
        b = xietiao.chushi_canshu(1)
        c = xietiao.chushi_canshu(2)
        self.assertEqual(len(a), WEIDU)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_duqu_canshu_wenjian_bucunzai(self):
        self.assertEqual(xietiao.duqu_canshu(r'D:\no\such\canshu.json'), [])

    def test_duqu_canshu_zhengchang(self):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False,
                                         encoding='utf-8') as wenjian:
            json.dump({'canshu': [1.5, 2.5]}, wenjian)
            lujing = wenjian.name
        try:
            self.assertEqual(xietiao.duqu_canshu(lujing), [1.5, 2.5])
        finally:
            os.unlink(lujing)

    def test_duqu_canshu_geshi_cuowu(self):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False,
                                         encoding='utf-8') as wenjian:
            wenjian.write('not json')
            lujing = wenjian.name
        try:
            self.assertEqual(xietiao.duqu_canshu(lujing), [])
        finally:
            os.unlink(lujing)


if __name__ == '__main__':
    unittest.main()

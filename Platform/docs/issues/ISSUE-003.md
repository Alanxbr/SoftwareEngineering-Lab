# ISSUE-003 真实模式与模拟模式的加噪尺度不一致，样本数可被客户端伪造

| 项目 | 内容 |
| --- | --- |
| 状态 | 已修复（1dc3f2c） |
| 类型 | 缺陷 |
| 发现阶段 | 代码复查 |
| 影响范围 | 参与方中心 / 联邦训练 |
| 优先级 | 高 |

## 现象

同一个训练任务，模拟模式（`yunxing_moshi=moni`）与真实联邦模式（`zhenshi`）的模型更新噪声差距很大：

- 模拟模式由 `moni_xunlian` 调用 `yinsi_fuwu.jiagong_gaowei`，逐维噪声尺度为 `b = C / (ε·√d)`；
- 真实模式由 `kehuduan_fuwu.tijiao` 调用 `yinsi_fuwu.jiagong`，逐维噪声尺度为 `b = C / ε`。

模型参数维度 `d = 178`，真实模式的噪声尺度约为模拟模式的 `√178 ≈ 13.3` 倍。用真实模式跑训练时，几轮之内更新就会被噪声完全淹没，损失和准确率基本不变化。

另外，`tijiao` 直接把客户端提交的 `yangben_shu` 写入 `renwu_gengxin`，客户端可以自报任意样本数。

## 原因分析

两处代码在历史演进中分别实现了“高维均摊”和“逐维标准”两种加噪方式，但没有统一。`jiagong_gaowei` 的注释已经说明高维参数上的工程折中，真实模式却仍在用旧接口。

样本数方面，聚合权重虽然取的是 `renwu_canjiafang` 里服务端登记的值，但轮次记录中的样本数来自客户端，会污染审计数据。

## 修复方案

1. `kehuduan_fuwu.tijiao` 改用 `jiagong_gaowei`，与模拟模式使用同一噪声尺度。
2. 样本数改为读取 `renwu_canjiafang.yangben_shu`，忽略客户端自报值。

```python
gengxin = yinsi_fuwu.jiagong_gaowei(
    shuru.gengxin, float(renwu['yinsipi']), float(renwu['jiancai_yuzhi']),
)
yangben_shu = int(canjia['yangben_shu'])
```

## 回归验证

增强单元测试 `test_04_shuangfang_tijiao_hou_wan_cheng`：

- 客户端故意提交 `yangben_shu=1`，断言入库值为服务端登记的 12000 / 8600；
- 断言入库更新的 L2 范数小于 10（若误用逐维加噪，178 维噪声范数会达到 30 以上）。

91 个单元测试与 15 个集成测试全部通过。

## 同步修复的其他问题

| 问题 | 修复 |
| --- | --- |
| `qu_miyao()` 每个请求读一次密钥文件 | 增加进程内缓存 |
| `xietiao.dangqian_canshu` 两个分支完全相同 | 合并为 `<=` 判断 |
| 并发注册同名用户触发唯一约束，返回 500 | 捕获 `IntegrityError`，返回 4006 |
| `shuju.chaiFen` 命名不符合全小写拼音风格 | 重命名为 `chafen`，同步测试 |
| 前端 `localStorage` 内容损坏时页面白屏 | 增加 `anquan_jiexi` 安全解析 |
| 备份下载 401 时不退出登录 | 与 `qingqiu` 行为对齐 |
| 创建任务时参与方数量无上限 | `canjia` 增加 `max_length=20` |

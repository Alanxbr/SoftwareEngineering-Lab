/* 扩展页面：模型对比、隐私报表、数据集详情、配置中心、用户导入、调度面板、帮助中心 */

const MOXING_SHUOMING = {
  mlp_8_16_2: { canshu: 178, tedian: '两层全连接，课程默认模型' },
  mlp_8_32_16_2: { canshu: 610, tedian: '三层全连接，容量更大' },
  luoji_huigui: { canshu: 18, tedian: '线性基线，收敛快' },
  cnn_1d: { canshu: 28, tedian: '一维卷积，提取局部特征' },
  juece_shu: { canshu: 0, tedian: 'CART 决策树，仅本地建模' },
};

const MoxingDuibiShiTu = {
  data() {
    return {
      moxing: [], renwu: [], xuanA: '', xuanB: '',
      jieguoA: null, jieguoB: null, jiazai: true, duibiZhong: false,
    };
  },
  computed: {
    wanchengRenwu() {
      return this.renwu.filter((x) => x.zhuangtai === 'yiwancheng');
    },
  },
  async mounted() {
    this.jiazai = true;
    try {
      this.moxing = await Pingtai.qingqiu('GET', '/shuju/moxing');
      const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
      this.renwu = bao.items || [];
      if (this.wanchengRenwu.length >= 2) {
        this.xuanA = String(this.wanchengRenwu[0].id);
        this.xuanB = String(this.wanchengRenwu[1].id);
      } else if (this.wanchengRenwu.length === 1) {
        this.xuanA = String(this.wanchengRenwu[0].id);
      }
    } catch (e) {
      Pingtai.tishi(e.message, 'bad');
    } finally {
      this.jiazai = false;
    }
  },
  methods: {
    moxingXinxi(zhi) { return MOXING_SHUOMING[zhi] || { canshu: '—', tedian: '—' }; },
    duibi() {
      if (!this.xuanA || !this.xuanB) {
        Pingtai.tishi('请选择两个已完成任务', 'warn');
        return;
      }
      this.duibiZhong = true;
      Promise.all([
        Pingtai.qingqiu('GET', '/xunlian/' + this.xuanA + '/quxian'),
        Pingtai.qingqiu('GET', '/xunlian/' + this.xuanB + '/quxian'),
      ]).then(([a, b]) => {
        this.jieguoA = a; this.jieguoB = b;
      }).catch((e) => Pingtai.tishi(e.message, 'bad'))
        .finally(() => { this.duibiZhong = false; });
    },
    mojie(tu) {
      return tu && tu.rounds && tu.rounds.length
        ? tu.rounds[tu.rounds.length - 1] : null;
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>可选模型</h3>
        <div class="fu">模型注册表由 /shuju/moxing 返回，新增模型无需改前端</div>
      </div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>模型</th><th>说明</th><th>参数维度</th><th>联邦聚合</th><th>特点</th></tr></thead>
          <tbody>
            <tr v-for="m in moxing" :key="m.zhi">
              <td class="mono">{{ m.zhi }}</td>
              <td>{{ m.mingcheng }}</td>
              <td class="tabular">{{ moxingXinxi(m.zhi).canshu }}</td>
              <td>
                <span class="zhuangtai" :class="m.ke_julei ? 'good' : 'mute'">
                  <span class="dian"></span>{{ m.ke_julei ? '支持' : '仅本地' }}
                </span>
              </td>
              <td class="wenben-ruo">{{ moxingXinxi(m.zhi).tedian }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>任务结果对比</h3>
        <div class="fu">选择两个已完成任务，对比最后一轮的损失与准确率</div>
      </div>
    </div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan">
          <label>任务 A</label>
          <select class="xuanze" v-model="xuanA">
            <option value="">请选择</option>
            <option v-for="r in wanchengRenwu" :key="r.id" :value="String(r.id)">
              #{{ r.id }} {{ r.mingcheng }}
            </option>
          </select>
        </div>
        <div class="ziduan">
          <label>任务 B</label>
          <select class="xuanze" v-model="xuanB">
            <option value="">请选择</option>
            <option v-for="r in wanchengRenwu" :key="r.id" :value="String(r.id)">
              #{{ r.id }} {{ r.mingcheng }}
            </option>
          </select>
        </div>
      </div>
      <div class="an-zu">
        <button class="an zhuyi" :disabled="duibiZhong" @click="duibi">
          {{ duibiZhong ? '对比中…' : '开始对比' }}
        </button>
      </div>
      <div v-if="jieguoA && jieguoB" class="zhibiao-ge">
        <div class="zhibiao-ka">
          <div class="fu">任务 A · 最后一轮</div>
          <div class="zhi">{{ mojie(jieguoA) ? Pingtai.bili_zhi(mojie(jieguoA).zhunquelv, 2) : '—' }}</div>
          <div class="fu">损失 {{ mojie(jieguoA) ? mojie(jieguoA).sunshi.toFixed(4) : '—' }}</div>
        </div>
        <div class="zhibiao-ka">
          <div class="fu">任务 B · 最后一轮</div>
          <div class="zhi">{{ mojie(jieguoB) ? Pingtai.bili_zhi(mojie(jieguoB).zhunquelv, 2) : '—' }}</div>
          <div class="fu">损失 {{ mojie(jieguoB) ? mojie(jieguoB).sunshi.toFixed(4) : '—' }}</div>
        </div>
        <div class="zhibiao-ka">
          <div class="fu">最优轮次</div>
          <div class="zhi">{{ jieguoA.zuiyou ? jieguoA.zuiyou.lunci : '—' }} / {{ jieguoB.zuiyou ? jieguoB.zuiyou.lunci : '—' }}</div>
          <div class="fu">A / B</div>
        </div>
      </div>
      <div v-if="jieguoA && jieguoB" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>任务</th><th>轮次</th><th>损失</th><th>准确率</th></tr></thead>
          <tbody>
            <tr v-for="x in jieguoA.rounds" :key="'a' + x.lunci">
              <td>A</td><td class="tabular">{{ x.lunci }}</td>
              <td class="tabular">{{ Number(x.sunshi).toFixed(4) }}</td>
              <td class="tabular">{{ Pingtai.bili_zhi(x.zhunquelv, 2) }}</td>
            </tr>
            <tr v-for="x in jieguoB.rounds" :key="'b' + x.lunci">
              <td>B</td><td class="tabular">{{ x.lunci }}</td>
              <td class="tabular">{{ Number(x.sunshi).toFixed(4) }}</td>
              <td class="tabular">{{ Pingtai.bili_zhi(x.zhunquelv, 2) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const YinsiBaobiaoShiTu = {
  data() {
    return {
      renwu: [], xuan: '', baogao: null, jiazai: true, chaxunZhong: false,
    };
  },
  computed: {
    yiyou() { return this.renwu.filter((x) => x.lunshu > 0); },
    quxianQian() {
      if (!this.baogao) return [];
      return this.baogao.quxian.filter((x) => x.alpha <= 16).slice(0, 10);
    },
  },
  async mounted() {
    this.jiazai = true;
    try {
      const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
      this.renwu = bao.items || [];
      if (this.yiyou.length) {
        this.xuan = String(this.yiyou[0].id);
        this.chaxun();
      }
    } catch (e) {
      Pingtai.tishi(e.message, 'bad');
    } finally {
      this.jiazai = false;
    }
  },
  methods: {
    chaxun() {
      if (!this.xuan) return;
      this.chaxunZhong = true;
      Pingtai.qingqiu('GET', '/xunlian/' + this.xuan + '/yinsi/kuaiji')
        .then((b) => { this.baogao = b; })
        .catch((e) => Pingtai.tishi(e.message, 'bad'))
        .finally(() => { this.chaxunZhong = false; });
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>隐私会计（RDP）</h3>
        <div class="fu">顺序组合是每轮 ε 直接相加；RDP 给出更紧的 (ε, δ)-DP 上界</div>
      </div>
    </div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan">
          <label>训练任务</label>
          <select class="xuanze" v-model="xuan" @change="chaxun">
            <option value="">请选择任务</option>
            <option v-for="r in yiyou" :key="r.id" :value="String(r.id)">
              #{{ r.id }} {{ r.mingcheng }}（{{ r.lunshu }} 轮）
            </option>
          </select>
        </div>
      </div>
      <div v-if="jiazai || chaxunZhong"><zhengzai-jiazai /></div>
      <div v-else-if="baogao" class="zhibiao-ge">
        <div class="zhibiao-ka">
          <div class="fu">每轮 ε</div>
          <div class="zhi">{{ baogao.meilun_eps }}</div>
          <div class="fu">裁剪阈值 {{ baogao.jiancai_yuzhi }}</div>
        </div>
        <div class="zhibiao-ka">
          <div class="fu">顺序组合 ε</div>
          <div class="zhi">{{ baogao.jiancheng_eps }}</div>
          <div class="fu">{{ baogao.lunshu }} 轮直接相加</div>
        </div>
        <div class="zhibiao-ka">
          <div class="fu">RDP 上界 ε</div>
          <div class="zhi">{{ baogao.rdp_eps }}</div>
          <div class="fu">δ = {{ baogao.delta }}，α = {{ baogao.zuiyou_alpha }}</div>
        </div>
        <div class="zhibiao-ka">
          <div class="fu">已用预算</div>
          <div class="zhi">{{ baogao.leiji_eps }}</div>
          <div class="fu">按每轮记账</div>
        </div>
      </div>
      <div v-if="baogao" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>Rényi 阶数 α</th><th>RDP ε</th><th>折算 (ε, δ)-DP</th></tr></thead>
          <tbody>
            <tr v-for="x in quxianQian" :key="x.alpha">
              <td class="tabular">{{ x.alpha }}</td>
              <td class="tabular">{{ x.rdp }}</td>
              <td class="tabular">{{ x.dp_eps }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="baogao" class="jian-tishi">{{ baogao.shuoming }}</div>
    </div>
  </section>`,
};

const ShujuXiangqingShiTu = {
  data() {
    return { shuju: null, jiazai: true };
  },
  computed: {
    id() {
      const bufen = Pingtai.qu_canshu_lujing(Pingtai.zhuangtai.luxian);
      return bufen[1] || '';
    },
    ziduan() {
      return (this.shuju && Array.isArray(this.shuju.ziduan)) ? this.shuju.ziduan : [];
    },
  },
  watch: {
    id() { this.jiazai_shuju(); },
  },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      if (!this.id) return;
      this.jiazai = true;
      try {
        this.shuju = await Pingtai.qingqiu('GET', '/shuju/' + this.id);
      } catch (e) {
        Pingtai.tishi(e.message, 'bad');
      } finally {
        this.jiazai = false;
      }
    },
    fanhui() { Pingtai.tiaozhuan('/datasets'); },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>数据集详情</h3>
        <div class="fu">只展示元信息；原始数据始终保留在提供方本地</div>
      </div>
      <div class="an-zu">
        <button class="an" @click="fanhui">返回列表</button>
      </div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else-if="shuju">
        <div class="xinxi-ge">
          <div class="xinxi-xiang"><div class="jian">名称</div><div class="zhi">{{ shuju.mingcheng }}</div></div>
          <div class="xinxi-xiang"><div class="jian">提供方</div><div class="zhi">{{ shuju.tigongfang_ming }}</div></div>
          <div class="xinxi-xiang"><div class="jian">格式</div><div class="zhi">{{ Pingtai.GESHI_MING[shuju.geshi] || shuju.geshi }}</div></div>
          <div class="xinxi-xiang"><div class="jian">样本数</div><div class="zhi tabular">{{ Pingtai.shuliang(shuju.yangben_shu) }}</div></div>
          <div class="xinxi-xiang"><div class="jian">大小</div><div class="zhi">{{ Pingtai.geshihua_daxiao(shuju.daxiao) }}</div></div>
          <div class="xinxi-xiang">
            <div class="jian">状态</div>
            <div class="zhi"><zhuangtai-biao :zhi="shuju.zhuangtai" leixing="shujuji" /></div>
          </div>
        </div>
        <div class="fenge"></div>
        <h4>字段清单（{{ ziduan.length }}）</h4>
        <div class="ziduan-zu">
          <span class="ziduan-pian" v-for="z in ziduan" :key="z">{{ z }}</span>
        </div>
        <div v-if="shuju.jiaoyan_jielun" class="jian-tishi">{{ shuju.jiaoyan_jielun }}</div>
      </div>
      <kong-zhuang v-else miaoshu="数据集不存在或无权查看" />
    </div>
  </section>`,
};

const XitongPeizhiShiTu = {
  data() {
    return { peizhi: [], bianji: {}, jiazai: true, baocunZhong: '' };
  },
  async mounted() {
    this.jiazai = true;
    try {
      this.peizhi = await Pingtai.qingqiu('GET', '/xitong/peizhi');
      this.peizhi.forEach((x) => { this.bianji[x.jian] = x.zhi; });
    } catch (e) {
      Pingtai.tishi(e.message, 'bad');
    } finally {
      this.jiazai = false;
    }
  },
  methods: {
    baocun(x) {
      this.baocunZhong = x.jian;
      Pingtai.qingqiu('PATCH', '/xitong/peizhi/' + x.jian,
        { zhi: String(this.bianji[x.jian]) })
        .then((b) => {
          x.zhi = b.zhi;
          Pingtai.tishi('配置已更新', 'good');
        })
        .catch((e) => Pingtai.tishi(e.message, 'bad'))
        .finally(() => { this.baocunZhong = ''; });
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>系统配置</h3>
        <div class="fu">仅管理员可修改；配置保存在 xitong_peizhi 表</div>
      </div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>配置项</th><th>说明</th><th>当前值</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="x in peizhi" :key="x.jian">
              <td class="mono">{{ x.jian }}</td>
              <td class="wenben-ruo">{{ x.shuoming }}</td>
              <td><input class="shuru xiao" v-model="bianji[x.jian]"></td>
              <td>
                <button class="an xiao" :disabled="baocunZhong === x.jian" @click="baocun(x)">
                  {{ baocunZhong === x.jian ? '保存中…' : '保存' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const YonghuDaoruShiTu = {
  data() {
    return { neirong: '', jieguo: null, jiazai: false, daochuZhong: false };
  },
  methods: {
    daochu() {
      this.daochuZhong = true;
      Pingtai.qingqiu('GET', '/guanli/yonghu/daochu')
        .then((b) => {
          const blob = new Blob([b.neirong], { type: 'text/csv;charset=utf-8' });
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = b.wenjian;
          a.click();
          URL.revokeObjectURL(url);
          Pingtai.tishi('已导出 ' + b.shu + ' 个用户', 'good');
        })
        .catch((e) => Pingtai.tishi(e.message, 'bad'))
        .finally(() => { this.daochuZhong = false; });
    },
    daoru() {
      if (!this.neirong.trim()) {
        Pingtai.tishi('请先粘贴 CSV 内容', 'warn');
        return;
      }
      this.jiazai = true;
      this.jieguo = null;
      Pingtai.qingqiu('POST', '/guanli/yonghu/daoru', { neirong: this.neirong })
        .then((b) => {
          this.jieguo = b;
          Pingtai.tishi('导入完成：成功 ' + b.chenggong + ' 行', b.shibai.length ? 'warn' : 'good');
        })
        .catch((e) => Pingtai.tishi(e.message, 'bad'))
        .finally(() => { this.jiazai = false; });
    },
    tianli() {
      this.neirong = 'yonghuming,mima,youxiang,jiaose\n' +
        'newuser1,abc12345,new1@example.com,shiyongfang\n' +
        'newuser2,abc12345,new2@example.com,tigongfang\n';
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>用户导入导出</h3>
        <div class="fu">CSV 列顺序：用户名, 密码, 邮箱, 角色（tigongfang / shiyongfang）</div>
      </div>
      <div class="an-zu">
        <button class="an" :disabled="daochuZhong" @click="daochu">
          {{ daochuZhong ? '导出中…' : '导出 CSV' }}
        </button>
      </div>
    </div>
    <div class="kapian-shen">
      <div class="ziduan">
        <label>粘贴 CSV 内容 <span class="xing">*</span></label>
        <textarea class="shuru daoru-qu" rows="8" v-model="neirong"
                  placeholder="yonghuming,mima,youxiang,jiaose"></textarea>
      </div>
      <div class="an-zu">
        <button class="an zhuyi" :disabled="jiazai" @click="daoru">
          {{ jiazai ? '导入中…' : '开始导入' }}
        </button>
        <button class="an" @click="tianli">填入示例</button>
      </div>
      <div v-if="jieguo" class="fenge"></div>
      <div v-if="jieguo" class="zhibiao-ge">
        <div class="zhibiao-ka"><div class="fu">总行数</div><div class="zhi">{{ jieguo.zongshu }}</div></div>
        <div class="zhibiao-ka"><div class="fu">成功</div><div class="zhi">{{ jieguo.chenggong }}</div></div>
        <div class="zhibiao-ka"><div class="fu">失败</div><div class="zhi">{{ jieguo.shibai.length }}</div></div>
      </div>
      <div v-if="jieguo && jieguo.shibai.length" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>行号</th><th>失败原因</th></tr></thead>
          <tbody>
            <tr v-for="x in jieguo.shibai" :key="x.hang">
              <td class="tabular">{{ x.hang }}</td><td>{{ x.yuanyin }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const TiaoduMianbanShiTu = {
  data() {
    return { zhibiao: {}, yuanshi: '', jiazai: true, shuaxinShijian: '' };
  },
  computed: {
    zhuangtaiHang() {
      const jieguo = [];
      ['daichufa', 'xunlianzhong', 'yiwancheng', 'yichang', 'yiquxiao'].forEach((zt) => {
        const jian = 'pingtai_renwu_zhuangtai{zhuangtai="' + zt + '"}';
        if (this.zhibiao[jian] !== undefined) {
          jieguo.push({ zt, zhi: this.zhibiao[jian], ming: Pingtai.qu_zhuangtai('renwu', zt).t });
        }
      });
      return jieguo;
    },
  },
  async mounted() { this.shuaxin(); },
  methods: {
    async shuaxin() {
      this.jiazai = true;
      try {
        const xiangying = await fetch('/xitong/metrics');
        this.yuanshi = await xiangying.text();
        const biao = {};
        this.yuanshi.split('\n').forEach((h) => {
          const s = h.trim();
          if (!s || s.startsWith('#')) return;
          const i = s.lastIndexOf(' ');
          if (i > 0) biao[s.slice(0, i)] = Number(s.slice(i + 1));
        });
        this.zhibiao = biao;
        this.shuaxinShijian = new Date().toLocaleTimeString('zh-CN');
      } catch (e) {
        Pingtai.tishi('读取指标失败：' + e.message, 'bad');
      } finally {
        this.jiazai = false;
      }
    },
    zhi(jian) { return this.zhibiao[jian] === undefined ? '—' : this.zhibiao[jian]; },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div>
        <h3>调度与运行指标</h3>
        <div class="fu">数据来自 /xitong/metrics（Prometheus 文本格式）</div>
      </div>
      <div class="an-zu">
        <span class="wenben-ruo" v-if="shuaxinShijian">更新于 {{ shuaxinShijian }}</span>
        <button class="an" @click="shuaxin">刷新</button>
      </div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else>
        <div class="zhibiao-ge">
          <div class="zhibiao-ka"><div class="fu">并发训练</div><div class="zhi">{{ zhi('pingtai_xunlian_bingfa') }}</div><div class="fu">当前线程数</div></div>
          <div class="zhibiao-ka"><div class="fu">请求总数</div><div class="zhi">{{ zhi('pingtai_qingqiu_zongshu') }}</div><div class="fu">5xx {{ zhi('pingtai_cuowu_zongshu') }}</div></div>
          <div class="zhibiao-ka"><div class="fu">运行时长</div><div class="zhi">{{ Math.round(zhi('pingtai_yunxing_miao')) }}s</div><div class="fu">进程启动至今</div></div>
          <div class="zhibiao-ka"><div class="fu">样本总量</div><div class="zhi">{{ Pingtai.shuliang(zhi('pingtai_yangben_zongshu')) }}</div><div class="fu">全部数据集</div></div>
        </div>
        <div class="fenge"></div>
        <div class="biaoge-kuang">
          <table class="biaoge">
            <thead><tr><th>任务状态</th><th>数量</th></tr></thead>
            <tbody>
              <tr v-for="x in zhuangtaiHang" :key="x.zt">
                <td>{{ x.ming }}</td><td class="tabular">{{ x.zhi }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <details class="zhankai-zhuti">
          <summary>原始指标文本</summary>
          <pre class="mono yuanshi-zhibiao">{{ yuanshi }}</pre>
        </details>
      </div>
    </div>
  </section>`,
};

const BangzhuShiTu = {
  data() {
    return {
      wenda: [
        { wen: '平台的核心目标是什么？', da: '让多个数据持有方在不共享原始数据的前提下联合训练模型：参与方只上传裁剪并加噪后的模型更新，服务端按样本数加权聚合，全程记录隐私预算。' },
        { wen: '模拟模式和真实模式有什么区别？', da: '模拟模式由服务端模拟器按参与方数据分布生成更新，适合演示；真实模式由参与方客户端领取全局参数、本地训练并提交更新，服务端统一裁剪加噪。' },
        { wen: '隐私预算怎么理解？', da: '每轮训练消耗固定 ε，累计消耗接近预算上限时任务会被拒绝启动。RDP 会计页面给出比“每轮相加”更紧的上界。' },
        { wen: '为什么数据集只能登记元数据？', da: '原始数据不出域是平台的第一条约束。登记只保存名称、字段、样本数等元信息，真实文件留在提供方本地。' },
        { wen: '命令行客户端怎么用？', da: '在 Platform 目录执行 python -m cli.pingtai login --user admin --password admin123，然后使用 datasets / tasks / client / privacy 等子命令。' },
      ],
      kuaijie: [
        ['登录', '输入演示账号或注册新账号'],
        ['工作台', '查看统计、最近任务与平台健康状态'],
        ['数据集', '登记元数据、做格式预检、停用或恢复'],
        ['训练任务', '创建任务、启动训练、查看曲线与预算'],
        ['参与方中心', '领取全局参数、提交本地更新'],
        ['模型对比', '对比不同模型或不同任务的训练结果'],
        ['隐私报表', '查看 RDP 会计给出的 (ε, δ)-DP 上界'],
        ['系统配置', '管理员调整并发上限、备份保留份数等'],
      ],
    };
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>常见问题</h3><div class="fu">课程演示环境的使用说明</div></div></div>
    <div class="kapian-shen">
      <div class="wenda" v-for="(x, i) in wenda" :key="i">
        <div class="wen">{{ x.wen }}</div>
        <div class="da">{{ x.da }}</div>
      </div>
    </div>
  </section>
  <section class="kapian">
    <div class="kapian-tou"><div><h3>页面导航</h3><div class="fu">侧边栏按角色显示，未登录只能访问登录页</div></div></div>
    <div class="kapian-shen">
      <div class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>页面</th><th>用途</th></tr></thead>
          <tbody>
            <tr v-for="(x, i) in kuaijie" :key="i"><td>{{ x[0] }}</td><td class="wenben-ruo">{{ x[1] }}</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>`,
};

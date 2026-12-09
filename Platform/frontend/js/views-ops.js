/* 运维与协作页面：通知、模型评估、数据契约、任务模板、告警、模型版本、实验跟踪、审计 */

const TongzhiShiTu = {
  data() { return { lie: [], weidu: 0, zhiweidu: false, jiazai: true }; },
  computed: {
    weiyou() { return this.lie.filter((x) => !x.yidu); },
  },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try {
        const [lie, wd] = await Promise.all([
          Pingtai.qingqiu('GET', '/tongzhi?zhi_weidu=' + this.zhiweidu),
          Pingtai.qingqiu('GET', '/tongzhi/weidu'),
        ]);
        this.lie = lie.items || [];
        this.weidu = wd.weidu;
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    leixing_tu(lx) { return { good: '✅', warn: '⚠️', bad: '⛔' }[lx] || 'ℹ️'; },
    async du(t) {
      try {
        await Pingtai.qingqiu('PATCH', '/tongzhi/' + t.id + '/du');
        t.yidu = 1; this.weidu = Math.max(0, this.weidu - 1);
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async quanbu() {
      try {
        const r = await Pingtai.qingqiu('POST', '/tongzhi/quanbu_du');
        this.lie.forEach((x) => { x.yidu = 1; });
        this.weidu = r.weidu;
        Pingtai.tishi('全部标记为已读', 'good');
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async qingkong() {
      if (!confirm('清空全部通知？')) return;
      try {
        await Pingtai.qingqiu('DELETE', '/tongzhi');
        this.lie = []; this.weidu = 0;
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>通知中心</h3><div class="fu">训练完成与异常会自动推送；未读 {{ weidu }} 条</div></div>
      <div class="an-zu">
        <label class="fuxuan"><input type="checkbox" v-model="zhiweidu" @change="jiazai_shuju"> 只看未读</label>
        <button class="an xiao" @click="quanbu">全部已读</button>
        <button class="an xiao" @click="qingkong">清空</button>
      </div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <kong-zhuang v-else-if="!lie.length" miaoshu="暂无通知" />
      <div v-else class="tongzhi-lie">
        <div v-for="t in lie" :key="t.id" class="tongzhi-xiang" :class="{ yidu: t.yidu }">
          <span class="tubiao">{{ leixing_tu(t.leixing) }}</span>
          <div class="shen">
            <div class="tou"><b>{{ t.biaoti }}</b><span class="wenben-ruo">{{ t.chuangjian_shijian }}</span></div>
            <div class="wenben-ruo">{{ t.neirong }}</div>
          </div>
          <button v-if="!t.yidu" class="an xiao" @click="du(t)">已读</button>
        </div>
      </div>
    </div>
  </section>`,
};

const PingguShiTu = {
  data() {
    return { renwu: [], xuan: '', zonglan: null, mingxi: null, lunci: 0, jiazai: false };
  },
  async mounted() {
    try {
      const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
      this.renwu = (bao.items || []).filter((x) => x.zhuangtai === 'yiwancheng');
      if (this.renwu.length) { this.xuan = String(this.renwu[0].id); this.chaxun(); }
    } catch (e) { Pingtai.tishi(e.message, 'bad'); }
  },
  methods: {
    async chaxun() {
      this.jiazai = true; this.zonglan = null; this.mingxi = null;
      try {
        this.zonglan = await Pingtai.qingqiu(
          'GET', '/xunlian/' + this.xuan + '/pinggu/zonglan');
        const kexuan = (this.zonglan.lunci || []).filter((x) => x.kexuan);
        if (kexuan.length) {
          this.lunci = kexuan[kexuan.length - 1].lunci;
          await this.kan(this.lunci);
        } else {
          this.mingxi = null;
          this.lunci = 0;
          Pingtai.tishi('该任务的参数文件缺失，无法离线评估', 'warn');
        }
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async kan(lunci) {
      this.lunci = lunci;
      try {
        this.mingxi = await Pingtai.qingqiu(
          'GET', '/xunlian/' + this.xuan + '/pinggu?lunci=' + lunci);
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    bili(z) { return Pingtai.bili_zhi(z, 2); },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>模型评估</h3><div class="fu">在固定评估集上回放每轮全局参数，计算混淆矩阵、P/R/F1 与 AUC</div></div>
    </div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan">
          <label>已完成任务</label>
          <select class="xuanze" v-model="xuan" @change="chaxun">
            <option value="">请选择</option>
            <option v-for="r in renwu" :key="r.id" :value="String(r.id)">#{{ r.id }} {{ r.mingcheng }}</option>
          </select>
        </div>
      </div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else-if="zonglan">
        <div class="biaoge-kuang">
          <table class="biaoge">
            <thead><tr><th>轮次</th><th>准确率</th><th>精确率</th><th>召回率</th><th>F1</th><th>AUC</th></tr></thead>
            <tbody>
              <tr v-for="x in zonglan.lunci" :key="x.lunci" class="ke-dian" @click="kan(x.lunci)">
                <td>{{ x.lunci }}</td>
                <td v-if="x.kexuan" class="tabular">{{ bili(x.zhunquelv) }}</td>
                <td v-if="x.kexuan" class="tabular">{{ bili(x.jingque_lv) }}</td>
                <td v-if="x.kexuan" class="tabular">{{ bili(x.zhaohui_lv) }}</td>
                <td v-if="x.kexuan" class="tabular">{{ bili(x.f1) }}</td>
                <td v-if="x.kexuan" class="tabular">{{ bili(x.auc) }}</td>
                <td v-if="!x.kexuan" colspan="5" class="wenben-ruo">参数文件缺失</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="mingxi" class="fenge"></div>
        <div v-if="mingxi" class="zhibiao-ge">
          <div class="zhibiao-ka"><div class="fu">第 {{ mingxi.lunci }} 轮准确率</div><div class="zhi">{{ bili(mingxi.zhunquelv) }}</div><div class="fu">评估 {{ mingxi.pinggu_yangben }} 条</div></div>
          <div class="zhibiao-ka"><div class="fu">F1</div><div class="zhi">{{ bili(mingxi.f1) }}</div><div class="fu">AUC {{ bili(mingxi.auc) }}</div></div>
          <div class="zhibiao-ka"><div class="fu">混淆矩阵</div>
            <div class="mono juzhen">
              <div>真负 {{ mingxi.hunxiao_juzhen[0][0] }}</div>
              <div>假正 {{ mingxi.hunxiao_juzhen[0][1] }}</div>
              <div>假负 {{ mingxi.hunxiao_juzhen[1][0] }}</div>
              <div>真正 {{ mingxi.hunxiao_juzhen[1][1] }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>`,
};

const QiyueShiTu = {
  data() {
    return {
      lujing: '', geshi: 'csv', neirong: '{\n  "age": {"leixing": "number", "zuixiao": 0, "zuida": 120, "feikong": true}\n}',
      jieguo: null, jiazai: false,
    };
  },
  methods: {
    async jiancha() {
      let qiyue;
      try { qiyue = JSON.parse(this.neirong); }
      catch (e) { Pingtai.tishi('契约 JSON 格式错误', 'bad'); return; }
      this.jiazai = true; this.jieguo = null;
      try {
        this.jieguo = await Pingtai.qingqiu('POST', '/shuju/qiyue', {
          lujing: this.lujing, geshi: this.geshi, qiyue,
        });
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>数据契约</h3><div class="fu">按字段类型、范围、非空、枚举与唯一性校验本地数据</div></div></div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan"><label>本地文件路径</label><input class="shuru" v-model="lujing" placeholder="D:/data/xx.csv"></div>
        <div class="ziduan"><label>格式</label>
          <select class="xuanze" v-model="geshi"><option value="csv">CSV</option><option value="json">JSON</option></select>
        </div>
      </div>
      <div class="ziduan"><label>契约（JSON）</label>
        <textarea class="shuru daoru-qu" rows="10" v-model="neirong"></textarea>
      </div>
      <div class="an-zu"><button class="an zhuyi" :disabled="jiazai" @click="jiancha">{{ jiazai ? '校验中…' : '开始校验' }}</button></div>
      <div v-if="jieguo" class="fenge"></div>
      <div v-if="jieguo" class="zhibiao-ge">
        <div class="zhibiao-ka"><div class="fu">通过率</div><div class="zhi">{{ Pingtai.bili_zhi(jieguo.tongguo_lv, 2) }}</div><div class="fu">{{ jieguo.hang_shu }} 行 × {{ jieguo.ziduan_shu }} 字段</div></div>
        <div class="zhibiao-ka"><div class="fu">违规</div><div class="zhi">{{ jieguo.weigui_shu }}</div><div class="fu">项</div></div>
      </div>
      <div v-if="jieguo && jieguo.weigui.length" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>行</th><th>字段</th><th>值</th><th>问题</th></tr></thead>
          <tbody><tr v-for="(w, i) in jieguo.weigui" :key="i"><td>{{ w.hang }}</td><td class="mono">{{ w.ziduan }}</td><td>{{ w.zhi }}</td><td>{{ w.wenti }}</td></tr></tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const MobanShiTu = {
  data() { return { lie: [], renwu: [], xuan: '', mingcheng: '', jiazai: true }; },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try {
        this.lie = await Pingtai.qingqiu('GET', '/moban');
        const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
        this.renwu = bao.items || [];
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async baocun() {
      if (!this.xuan || !this.mingcheng.trim()) { Pingtai.tishi('请选择任务并填写名称', 'warn'); return; }
      try {
        await Pingtai.qingqiu('POST', '/moban', { renwu_id: Number(this.xuan), mingcheng: this.mingcheng });
        this.mingcheng = '';
        Pingtai.tishi('模板已保存', 'good');
        this.jiazai_shuju();
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async yingyong(m) {
      try {
        const r = await Pingtai.qingqiu('POST', '/moban/' + m.id + '/yingyong', {});
        Pingtai.tishi('已创建任务 #' + r.id, 'good');
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async shanchu(m) {
      if (!confirm('删除模板「' + m.mingcheng + '」？')) return;
      try { await Pingtai.qingqiu('DELETE', '/moban/' + m.id); this.jiazai_shuju(); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>任务模板</h3><div class="fu">把任务配置保存为模板，下次一键复用</div></div></div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan"><label>来源任务</label>
          <select class="xuanze" v-model="xuan"><option value="">请选择</option><option v-for="r in renwu" :key="r.id" :value="String(r.id)">#{{ r.id }} {{ r.mingcheng }}</option></select>
        </div>
        <div class="ziduan"><label>模板名称</label><input class="shuru" v-model="mingcheng" placeholder="例如：标准两方训练"></div>
      </div>
      <div class="an-zu"><button class="an zhuyi" @click="baocun">保存为模板</button></div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>名称</th><th>轮数</th><th>模型</th><th>参与方</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="m in lie" :key="m.id">
              <td>{{ m.mingcheng }}</td>
              <td class="tabular">{{ m.peizhi.lunshu }}</td>
              <td class="mono">{{ m.peizhi.moxing_leixing }}</td>
              <td class="tabular">{{ (m.peizhi.canjia || []).length }}</td>
              <td class="an-zu"><button class="an xiao" @click="yingyong(m)">应用</button><button class="an xiao" @click="shanchu(m)">删除</button></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const GaojingShiTu = {
  data() {
    return {
      lie: [], jilu: [], xingshi: { mingcheng: '', zhibiao: 'yichang_renwu', bijiao: '>', yuzhi: 0, jibie: 'warn' },
      jiazai: true,
    };
  },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try {
        this.lie = await Pingtai.qingqiu('GET', '/gaojing');
        this.jilu = await Pingtai.qingqiu('GET', '/gaojing/jilu?shuliang=20');
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async chuangjian() {
      try {
        await Pingtai.qingqiu('POST', '/gaojing', this.xingshi);
        this.xingshi.mingcheng = '';
        Pingtai.tishi('规则已创建', 'good');
        this.jiazai_shuju();
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async shanchu(g) {
      if (!confirm('删除规则「' + g.mingcheng + '」？')) return;
      try { await Pingtai.qingqiu('DELETE', '/gaojing/' + g.id); this.jiazai_shuju(); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async pinggu() {
      try {
        const r = await Pingtai.qingqiu('POST', '/gaojing/pinggu');
        Pingtai.tishi('评估完成，触发 ' + r.shu + ' 条', r.shu ? 'warn' : 'good');
        this.jiazai_shuju();
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>告警规则</h3><div class="fu">对异常任务数、并发、5xx、排队数设置阈值</div></div>
      <div class="an-zu"><button class="an" @click="pinggu">立即评估</button></div>
    </div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan"><label>名称</label><input class="shuru" v-model="xingshi.mingcheng"></div>
        <div class="ziduan"><label>指标</label>
          <select class="xuanze" v-model="xingshi.zhibiao">
            <option value="yichang_renwu">异常任务数</option><option value="bingfa">并发训练数</option>
            <option value="cuowu_5xx">5xx 响应数</option><option value="dengdai_duilie">排队任务数</option>
          </select>
        </div>
        <div class="ziduan"><label>比较</label>
          <select class="xuanze" v-model="xingshi.bijiao"><option>&gt;</option><option>&gt;=</option><option>&lt;</option><option>&lt;=</option></select>
        </div>
        <div class="ziduan"><label>阈值</label><input class="shuru" type="number" v-model.number="xingshi.yuzhi"></div>
        <div class="ziduan"><label>级别</label>
          <select class="xuanze" v-model="xingshi.jibie"><option value="info">提示</option><option value="warn">警告</option><option value="bad">严重</option></select>
        </div>
      </div>
      <div class="an-zu"><button class="an zhuyi" @click="chuangjian">创建规则</button></div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>名称</th><th>条件</th><th>级别</th><th>操作</th></tr></thead>
          <tbody><tr v-for="g in lie" :key="g.id"><td>{{ g.mingcheng }}</td><td class="mono">{{ g.zhibiao }} {{ g.bijiao }} {{ g.yuzhi }}</td><td>{{ g.jibie }}</td><td><button class="an xiao" @click="shanchu(g)">删除</button></td></tr></tbody>
        </table>
      </div>
      <div class="fenge"></div>
      <h4>最近触发</h4>
      <div class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>时间</th><th>规则</th><th>说明</th></tr></thead>
          <tbody><tr v-for="j in jilu" :key="j.id"><td>{{ j.chuangjian_shijian }}</td><td>{{ j.mingcheng }}</td><td>{{ j.xiaoxi }}</td></tr></tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const BanbenShiTu = {
  data() {
    return { lie: [], renwu: [], xuan: '', lunci: 1, mingcheng: '', biaoqian: '', xuanzhong: [], duibi: null, jiazai: true };
  },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try {
        this.lie = await Pingtai.qingqiu('GET', '/moxing/banben');
        const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
        this.renwu = bao.items || [];
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async zhuce() {
      if (!this.xuan || !this.mingcheng.trim()) { Pingtai.tishi('请选择任务并填写名称', 'warn'); return; }
      try {
        await Pingtai.qingqiu('POST', '/moxing/banben', {
          renwu_id: Number(this.xuan), lunci_hao: Number(this.lunci),
          mingcheng: this.mingcheng, biaoqian: this.biaoqian,
        });
        this.mingcheng = ''; this.biaoqian = '';
        Pingtai.tishi('版本已登记', 'good');
        this.jiazai_shuju();
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async duibi_xuan() {
      try {
        this.duibi = await Pingtai.qingqiu('POST', '/moxing/banben/duibi', { ids: this.xuanzhong });
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async shanchu(b) {
      if (!confirm('删除版本「' + b.mingcheng + '」？')) return;
      try { await Pingtai.qingqiu('DELETE', '/moxing/banben/' + b.id); this.jiazai_shuju(); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>模型版本</h3><div class="fu">把某一轮的全局参数登记为版本，便于对比与复现</div></div></div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan"><label>任务</label>
          <select class="xuanze" v-model="xuan"><option value="">请选择</option><option v-for="r in renwu" :key="r.id" :value="String(r.id)">#{{ r.id }} {{ r.mingcheng }}</option></select>
        </div>
        <div class="ziduan"><label>轮次</label><input class="shuru" type="number" v-model.number="lunci" min="1"></div>
        <div class="ziduan"><label>版本名</label><input class="shuru" v-model="mingcheng" placeholder="例如：v1.0"></div>
        <div class="ziduan"><label>标签</label><input class="shuru" v-model="biaoqian" placeholder="可选"></div>
      </div>
      <div class="an-zu"><button class="an zhuyi" @click="zhuce">登记版本</button><button class="an" :disabled="xuanzhong.length < 2" @click="duibi_xuan">对比所选</button></div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>选</th><th>版本</th><th>任务</th><th>轮次</th><th>准确率</th><th>损失</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="b in lie" :key="b.id">
              <td><input type="checkbox" :value="b.id" v-model="xuanzhong"></td>
              <td>{{ b.mingcheng }}</td><td class="wenben-ruo">{{ b.renwu_ming }}</td>
              <td class="tabular">{{ b.lunci_hao }}</td>
              <td class="tabular">{{ Pingtai.bili_zhi(b.zhunquelv, 2) }}</td>
              <td class="tabular">{{ Number(b.sunshi).toFixed(4) }}</td>
              <td><button class="an xiao" @click="shanchu(b)">删除</button></td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="duibi" class="fenge"></div>
      <div v-if="duibi" class="jian-tishi">最优版本：{{ duibi.zuiyou.mingcheng }}，准确率 {{ Pingtai.bili_zhi(duibi.zuiyou.zhunquelv, 2) }}</div>
    </div>
  </section>`,
};

const ShiyanShiTu = {
  data() {
    return {
      lie: [], xingshi: { mingcheng: '', canshu: '{"lr": 0.05}', zhibiao: '{"acc": 0.9}', biaoqian: '' },
      xuanzhong: [], duibi: null, jiazai: true,
    };
  },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try { this.lie = await Pingtai.qingqiu('GET', '/shiyan'); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async chuangjian() {
      let canshu, zhibiao;
      try { canshu = JSON.parse(this.xingshi.canshu); zhibiao = JSON.parse(this.xingshi.zhibiao); }
      catch (e) { Pingtai.tishi('参数或指标不是合法 JSON', 'bad'); return; }
      try {
        await Pingtai.qingqiu('POST', '/shiyan', {
          mingcheng: this.xingshi.mingcheng, canshu, zhibiao, biaoqian: this.xingshi.biaoqian,
        });
        this.xingshi.mingcheng = '';
        Pingtai.tishi('实验已记录', 'good');
        this.jiazai_shuju();
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async duibi_xuan() {
      try { this.duibi = await Pingtai.qingqiu('POST', '/shiyan/duibi', { ids: this.xuanzhong }); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async shanchu(s) {
      if (!confirm('删除实验「' + s.mingcheng + '」？')) return;
      try { await Pingtai.qingqiu('DELETE', '/shiyan/' + s.id); this.jiazai_shuju(); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>实验跟踪</h3><div class="fu">记录参数、指标与标签，横向对比不同配置</div></div></div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan"><label>实验名</label><input class="shuru" v-model="xingshi.mingcheng"></div>
        <div class="ziduan"><label>参数 JSON</label><input class="shuru mono" v-model="xingshi.canshu"></div>
        <div class="ziduan"><label>指标 JSON</label><input class="shuru mono" v-model="xingshi.zhibiao"></div>
        <div class="ziduan"><label>标签</label><input class="shuru" v-model="xingshi.biaoqian"></div>
      </div>
      <div class="an-zu"><button class="an zhuyi" @click="chuangjian">记录实验</button><button class="an" :disabled="xuanzhong.length < 1" @click="duibi_xuan">对比所选</button></div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>选</th><th>实验</th><th>参数</th><th>指标</th><th>标签</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="s in lie" :key="s.id">
              <td><input type="checkbox" :value="s.id" v-model="xuanzhong"></td>
              <td>{{ s.mingcheng }}</td>
              <td class="mono wenben-ruo">{{ JSON.stringify(s.canshu) }}</td>
              <td class="mono wenben-ruo">{{ JSON.stringify(s.zhibiao) }}</td>
              <td>{{ s.biaoqian }}</td>
              <td><button class="an xiao" @click="shanchu(s)">删除</button></td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="duibi" class="fenge"></div>
      <div v-if="duibi" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>实验</th><th v-for="k in duibi.canshu_jian" :key="'c' + k">参数 {{ k }}</th><th v-for="k in duibi.zhibiao_jian" :key="'z' + k">指标 {{ k }}</th></tr></thead>
          <tbody>
            <tr v-for="(s, i) in duibi.shiyan" :key="s.id">
              <td>{{ s.mingcheng }}</td>
              <td v-for="k in duibi.canshu_jian" :key="'c' + k">{{ duibi.canshu[i][k] }}</td>
              <td v-for="k in duibi.zhibiao_jian" :key="'z' + k">{{ duibi.zhibiao[i][k] }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const ShenjiShiTu = {
  data() { return { tongji: null, jiazai: true, daochuZhong: false }; },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try { this.tongji = await Pingtai.qingqiu('GET', '/guanli/audit/tongji'); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async daochu() {
      this.daochuZhong = true;
      try {
        const r = await Pingtai.qingqiu('GET', '/guanli/audit/daochu');
        const blob = new Blob([r.neirong], { type: 'text/csv;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = r.wenjian; a.click();
        URL.revokeObjectURL(url);
        Pingtai.tishi('已导出 ' + r.shu + ' 条', 'good');
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.daochuZhong = false; }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>审计日志</h3><div class="fu">按操作类型、结果和日期汇总，最多导出 5000 条</div></div>
      <div class="an-zu"><button class="an" :disabled="daochuZhong" @click="daochu">{{ daochuZhong ? '导出中…' : '导出 CSV' }}</button></div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else-if="tongji">
        <div class="zhibiao-ge">
          <div class="zhibiao-ka"><div class="fu">操作类型</div><div class="zhi">{{ tongji.leixing.length }}</div><div class="fu">种</div></div>
          <div class="zhibiao-ka"><div class="fu">结果分布</div><div class="zhi">{{ tongji.jieguo.length }}</div><div class="fu">类</div></div>
          <div class="zhibiao-ka"><div class="fu">近 7 天记录</div><div class="zhi">{{ tongji.meiri.reduce((a, b) => a + b.shu, 0) }}</div><div class="fu">条</div></div>
        </div>
        <div class="fenge"></div>
        <div class="biaoge-kuang">
          <table class="biaoge">
            <thead><tr><th>日期</th><th>记录数</th></tr></thead>
            <tbody><tr v-for="x in tongji.meiri" :key="x.riqi"><td>{{ x.riqi }}</td><td class="tabular">{{ x.shu }}</td></tr></tbody>
          </table>
        </div>
        <div class="fenge"></div>
        <div class="biaoge-kuang">
          <table class="biaoge">
            <thead><tr><th>操作类型</th><th>次数</th></tr></thead>
            <tbody><tr v-for="x in tongji.leixing" :key="x.ming"><td>{{ x.ming }}</td><td class="tabular">{{ x.shu }}</td></tr></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>`,
};

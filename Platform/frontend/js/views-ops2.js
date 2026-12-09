/* 推理、训练报告、任务对比与系统诊断 */

const TuiliShiTu = {
  data() {
    return {
      banben: [], xuan: '', tezheng: [0, 0, 0, 0, 0, 0, 0, 0],
      jieguo: null, jiazai: false,
    };
  },
  async mounted() {
    try {
      this.banben = await Pingtai.qingqiu('GET', '/moxing/banben');
      if (this.banben.length) this.xuan = String(this.banben[0].id);
    } catch (e) { Pingtai.tishi(e.message, 'bad'); }
  },
  methods: {
    async yuce() {
      if (!this.xuan) { Pingtai.tishi('请选择模型版本', 'warn'); return; }
      this.jiazai = true; this.jieguo = null;
      try {
        this.jieguo = await Pingtai.qingqiu('POST', '/moxing/yuce', {
          banben_id: Number(this.xuan),
          tezheng: this.tezheng.map((x) => Number(x)),
        });
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>模型推理</h3><div class="fu">选择已登记的版本，输入 8 维特征做一次预测</div></div></div>
    <div class="kapian-shen">
      <div class="ziduan"><label>模型版本</label>
        <select class="xuanze" v-model="xuan"><option value="">请选择</option>
          <option v-for="b in banben" :key="b.id" :value="String(b.id)">#{{ b.id }} {{ b.mingcheng }}（{{ b.renwu_ming }} 第 {{ b.lunci_hao }} 轮）</option>
        </select>
      </div>
      <div class="tezheng-shu">
        <div class="ziduan" v-for="(v, i) in tezheng" :key="i">
          <label>特征 {{ i + 1 }}</label>
          <input class="shuru" type="number" step="0.1" v-model.number="tezheng[i]">
        </div>
      </div>
      <div class="an-zu"><button class="an zhuyi" :disabled="jiazai" @click="yuce">{{ jiazai ? '预测中…' : '预测' }}</button></div>
      <div v-if="jieguo" class="fenge"></div>
      <div v-if="jieguo" class="zhibiao-ge">
        <div class="zhibiao-ka"><div class="fu">预测类别</div><div class="zhi">{{ jieguo.leibie }}</div><div class="fu">0 / 1</div></div>
        <div class="zhibiao-ka"><div class="fu">类别 0 概率</div><div class="zhi">{{ Pingtai.bili_zhi(jieguo.gailv[0], 2) }}</div></div>
        <div class="zhibiao-ka"><div class="fu">类别 1 概率</div><div class="zhi">{{ Pingtai.bili_zhi(jieguo.gailv[1], 2) }}</div></div>
      </div>
    </div>
  </section>`,
};

const BaogaoShiTu = {
  data() { return { renwu: [], xuan: '', neirong: '', jiazai: false }; },
  async mounted() {
    try {
      const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
      this.renwu = bao.items || [];
      if (this.renwu.length) { this.xuan = String(this.renwu[0].id); this.kan(); }
    } catch (e) { Pingtai.tishi(e.message, 'bad'); }
  },
  methods: {
    async kan() {
      if (!this.xuan) return;
      this.jiazai = true; this.neirong = '';
      try {
        const xiangying = await fetch('/xunlian/' + this.xuan + '/baogao', {
          headers: { Authorization: 'Bearer ' + Pingtai.zhuangtai.token },
        });
        const wen = await xiangying.text();
        if (!xiangying.ok) throw new Error('报告生成失败');
        const doc = new DOMParser().parseFromString(wen, 'text/html');
        const yangshi = Array.from(doc.querySelectorAll('style'))
          .map((x) => x.textContent).join('\\n');
        this.neirong = '<style>' + yangshi + '</style>' + doc.body.innerHTML;
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    dakai() {
      if (!this.xuan) return;
      window.open('/xunlian/' + this.xuan + '/baogao', '_blank');
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>训练报告</h3><div class="fu">含损失/准确率曲线与轮次明细的独立 HTML 报告</div></div>
      <div class="an-zu"><button class="an" @click="dakai">新窗口打开</button></div>
    </div>
    <div class="kapian-shen">
      <div class="ziduan"><label>任务</label>
        <select class="xuanze" v-model="xuan" @change="kan"><option value="">请选择</option>
          <option v-for="r in renwu" :key="r.id" :value="String(r.id)">#{{ r.id }} {{ r.mingcheng }}</option>
        </select>
      </div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else-if="neirong" class="baogao-kuang" v-html="neirong"></div>
      <kong-zhuang v-else miaoshu="选择任务生成报告" />
    </div>
  </section>`,
};

const RenwuDuibiShiTu = {
  data() { return { renwu: [], xuanzhong: [], jieguo: null, jiazai: true }; },
  async mounted() {
    try {
      const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
      this.renwu = bao.items || [];
    } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    finally { this.jiazai = false; }
  },
  methods: {
    async duibi() {
      if (this.xuanzhong.length < 2) { Pingtai.tishi('至少选择两个任务', 'warn'); return; }
      try {
        this.jieguo = await Pingtai.qingqiu(
          'GET', '/xunlian/duibi?ids=' + this.xuanzhong.join(','));
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>任务对比</h3><div class="fu">选择多个任务，对比最终指标与逐轮曲线</div></div>
      <div class="an-zu"><button class="an zhuyi" @click="duibi">开始对比</button></div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>选</th><th>任务</th><th>状态</th><th>轮数</th></tr></thead>
          <tbody><tr v-for="r in renwu" :key="r.id">
            <td><input type="checkbox" :value="r.id" v-model="xuanzhong"></td>
            <td>#{{ r.id }} {{ r.mingcheng }}</td>
            <td>{{ Pingtai.qu_zhuangtai('renwu', r.zhuangtai).t }}</td>
            <td class="tabular">{{ r.lunshu }}</td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="jieguo" class="fenge"></div>
      <div v-if="jieguo" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>任务</th><th>状态</th><th>轮数</th><th>最终准确率</th><th>最终损失</th></tr></thead>
          <tbody><tr v-for="r in jieguo.renwu" :key="r.id">
            <td>#{{ r.id }} {{ r.mingcheng }}</td>
            <td>{{ Pingtai.qu_zhuangtai('renwu', r.zhuangtai).t }}</td>
            <td class="tabular">{{ r.lunshu }}</td>
            <td class="tabular">{{ Pingtai.bili_zhi(r.zhunquelv, 2) }}</td>
            <td class="tabular">{{ Number(r.sunshi).toFixed(4) }}</td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="jieguo" class="jian-tishi">最优任务：{{ jieguo.zuiyou.mingcheng }}（{{ Pingtai.bili_zhi(jieguo.zuiyou.zhunquelv, 2) }}）</div>
    </div>
  </section>`,
};

const ZijianShiTu = {
  data() { return { jieguo: null, jiazai: true }; },
  async mounted() { this.shaxin(); },
  methods: {
    async shaxin() {
      this.jiazai = true;
      try { this.jieguo = await Pingtai.qingqiu('GET', '/xitong/zijian'); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    zhuangtai_tu(z) { return { ok: 'good', warn: 'warn', error: 'bad', info: 'info' }[z] || 'mute'; },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>系统诊断</h3><div class="fu">检查数据库、目录、密钥、任务与并发状态</div></div>
      <div class="an-zu"><button class="an" @click="shaxin">重新检查</button></div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else-if="jieguo">
        <div class="jian-tishi">总体状态：<span class="zhuangtai" :class="zhuangtai_tu(jieguo.zhuangtai)"><span class="dian"></span>{{ jieguo.zhuangtai }}</span></div>
        <div class="biaoge-kuang">
          <table class="biaoge">
            <thead><tr><th>检查项</th><th>状态</th><th>说明</th><th>建议</th></tr></thead>
            <tbody><tr v-for="x in jieguo.xiang" :key="x.ming">
              <td>{{ x.ming }}</td>
              <td><zhuangtai-biao :zhi="x.zhuangtai" leixing="renwu" /></td>
              <td class="wenben-ruo">{{ x.xiangqing }}</td>
              <td class="wenben-ruo">{{ x.jianyi }}</td>
            </tr></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>`,
};

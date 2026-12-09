/* 数据文件上传、批量操作与通知模板 */

const ShangchuanShiTu = {
  data() { return { lie: [], jiazai: true, yulan: null, shangchuanZhong: false }; },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try { this.lie = await Pingtai.qingqiu('GET', '/wenjian'); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    xuanze(e) {
      const wen = e.target.files[0];
      if (!wen) return;
      if (wen.size > 5 * 1024 * 1024) { Pingtai.tishi('文件超过 5 MB', 'bad'); return; }
      const du = new FileReader();
      du.onload = async () => {
        const base64 = String(du.result).split(',')[1] || '';
        const geshi = (wen.name.split('.').pop() || 'csv').toLowerCase();
        this.shangchuanZhong = true;
        try {
          await Pingtai.qingqiu('POST', '/wenjian', { neirong: base64, geshi });
          Pingtai.tishi('上传成功', 'good');
          this.jiazai_shuju();
        } catch (err) { Pingtai.tishi(err.message, 'bad'); }
        finally { this.shangchuanZhong = false; e.target.value = ''; }
      };
      du.readAsDataURL(wen);
    },
    async kan(x) {
      try { this.yulan = await Pingtai.qingqiu('GET', '/wenjian/' + x.wenjian + '/yulan?hang=20'); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async shanchu(x) {
      if (!confirm('删除文件「' + x.wenjian + '」？')) return;
      try { await Pingtai.qingqiu('DELETE', '/wenjian/' + x.wenjian); this.jiazai_shuju(); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>数据文件</h3><div class="fu">上传 CSV/JSON 后在本地执行管道、特征工程与契约校验</div></div>
      <div class="an-zu">
        <label class="an zhuyi" style="cursor:pointer">
          {{ shangchuanZhong ? '上传中…' : '选择文件上传' }}
          <input type="file" accept=".csv,.json,.txt" style="display:none" @change="xuanze">
        </label>
      </div>
    </div>
    <div class="kapian-shen">
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <kong-zhuang v-else-if="!lie.length" miaoshu="还没有上传文件" />
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>文件</th><th>格式</th><th>大小</th><th>操作</th></tr></thead>
          <tbody><tr v-for="x in lie" :key="x.wenjian">
            <td class="mono">{{ x.wenjian }}</td>
            <td>{{ x.geshi }}</td>
            <td class="tabular">{{ Pingtai.geshihua_daxiao(x.daxiao) }}</td>
            <td class="an-zu"><button class="an xiao" @click="kan(x)">预览</button><button class="an xiao" @click="shanchu(x)">删除</button></td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="yulan" class="fenge"></div>
      <div v-if="yulan">
        <div class="fu">预览：{{ yulan.wenjian }}（共 {{ yulan.zong_hang }} 行）</div>
        <pre class="mono yuanshi-zhibiao">{{ yulan.hang.join('\\n') }}</pre>
      </div>
    </div>
  </section>`,
};

const PiliangShiTu = {
  data() {
    return {
      renwu: [], xuanzhong: [], shujuNeirong: '', jieguo: null, jiazai: false,
      jieguoLeixing: '',
    };
  },
  async mounted() {
    try {
      const bao = await Pingtai.qingqiu('GET', '/xunlian?ye=1&meiye=50');
      this.renwu = bao.items || [];
    } catch (e) { Pingtai.tishi(e.message, 'bad'); }
  },
  methods: {
    async piliang_pinggu() {
      if (!this.xuanzhong.length) { Pingtai.tishi('请选择任务', 'warn'); return; }
      this.jiazai = true; this.jieguo = null; this.jieguoLeixing = 'pinggu';
      try {
        this.jieguo = await Pingtai.qingqiu('POST', '/piliang/pinggu',
          { ids: this.xuanzhong });
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async piliang_shuju() {
      let xiang;
      try { xiang = JSON.parse(this.shujuNeirong); }
      catch (e) { Pingtai.tishi('数据集列表不是合法 JSON', 'bad'); return; }
      if (!Array.isArray(xiang)) { Pingtai.tishi('需要数组', 'bad'); return; }
      this.jiazai = true; this.jieguo = null; this.jieguoLeixing = 'shuju';
      try {
        this.jieguo = await Pingtai.qingqiu('POST', '/piliang/shuju', { xiang });
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou">
      <div><h3>批量操作</h3><div class="fu">批量登记数据集与批量离线评估</div></div>
    </div>
    <div class="kapian-shen">
      <h4>批量登记数据集</h4>
      <div class="ziduan"><label>数据集数组（JSON）</label>
        <textarea class="shuru daoru-qu" rows="6" v-model="shujuNeirong"
          placeholder='[{"mingcheng":"数据集A","geshi":"csv","daxiao":1024,"yangben_shu":100,"ziduan":["a","label"]}]'></textarea>
      </div>
      <div class="an-zu"><button class="an zhuyi" :disabled="jiazai" @click="piliang_shuju">批量登记</button></div>
      <div class="fenge"></div>
      <h4>批量评估</h4>
      <div class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>选</th><th>任务</th><th>状态</th></tr></thead>
          <tbody><tr v-for="r in renwu" :key="r.id">
            <td><input type="checkbox" :value="r.id" v-model="xuanzhong"></td>
            <td>#{{ r.id }} {{ r.mingcheng }}</td>
            <td>{{ Pingtai.qu_zhuangtai('renwu', r.zhuangtai).t }}</td>
          </tr></tbody>
        </table>
      </div>
      <div class="an-zu"><button class="an" :disabled="jiazai" @click="piliang_pinggu">批量评估</button></div>
      <div v-if="jieguo" class="fenge"></div>
      <div v-if="jieguo && jieguoLeixing === 'shuju'" class="jian-tishi">
        共 {{ jieguo.zongshu }} 项，成功 {{ jieguo.chenggong }}，失败 {{ jieguo.shibai.length }}
      </div>
      <div v-if="jieguo && jieguoLeixing === 'pinggu'" class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>任务</th><th>轮次</th><th>准确率</th><th>F1</th><th>AUC</th></tr></thead>
          <tbody><tr v-for="x in jieguo.jieguo" :key="x.renwu_id">
            <td>#{{ x.renwu_id }}</td><td>{{ x.lunci }}</td>
            <td class="tabular">{{ Pingtai.bili_zhi(x.zhunquelv, 2) }}</td>
            <td class="tabular">{{ Pingtai.bili_zhi(x.f1, 2) }}</td>
            <td class="tabular">{{ Pingtai.bili_zhi(x.auc, 2) }}</td>
          </tr></tbody>
        </table>
      </div>
    </div>
  </section>`,
};

const TongzhiMobanShiTu = {
  data() {
    return {
      lie: [], xingshi: { mingcheng: '', biaoti: '', neirong: '', leixing: 'info' },
      yulan: null, yulanBianliang: '{"renwu":"演示","lunshu":3,"eps":1.5,"yuanyin":"测试"}',
      jiazai: true,
    };
  },
  async mounted() { this.jiazai_shuju(); },
  methods: {
    async jiazai_shuju() {
      this.jiazai = true;
      try { this.lie = await Pingtai.qingqiu('GET', '/tongzhi/moban'); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
      finally { this.jiazai = false; }
    },
    async chuangjian() {
      try {
        await Pingtai.qingqiu('POST', '/tongzhi/moban', this.xingshi);
        this.xingshi.mingcheng = ''; this.xingshi.biaoti = '';
        Pingtai.tishi('模板已创建', 'good');
        this.jiazai_shuju();
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async yulan_x(t) {
      let bianliang;
      try { bianliang = JSON.parse(this.yulanBianliang); }
      catch (e) { Pingtai.tishi('变量不是合法 JSON', 'bad'); return; }
      try {
        this.yulan = await Pingtai.qingqiu(
          'POST', '/tongzhi/moban/' + t.id + '/yulan', bianliang);
      } catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
    async shanchu(t) {
      if (!confirm('删除模板「' + t.mingcheng + '」？')) return;
      try { await Pingtai.qingqiu('DELETE', '/tongzhi/moban/' + t.id); this.jiazai_shuju(); }
      catch (e) { Pingtai.tishi(e.message, 'bad'); }
    },
  },
  template: `
  <section class="kapian">
    <div class="kapian-tou"><div><h3>通知模板</h3><div class="fu">用 {变量} 占位，预览时替换</div></div></div>
    <div class="kapian-shen">
      <div class="biaodan">
        <div class="ziduan"><label>名称</label><input class="shuru" v-model="xingshi.mingcheng"></div>
        <div class="ziduan"><label>标题模板</label><input class="shuru" v-model="xingshi.biaoti" placeholder="任务 {renwu} 完成"></div>
        <div class="ziduan"><label>正文模板</label><input class="shuru" v-model="xingshi.neirong"></div>
        <div class="ziduan"><label>类型</label>
          <select class="xuanze" v-model="xingshi.leixing"><option value="info">提示</option><option value="good">成功</option><option value="warn">警告</option><option value="bad">严重</option></select>
        </div>
      </div>
      <div class="an-zu"><button class="an zhuyi" @click="chuangjian">创建模板</button></div>
      <div class="ziduan"><label>预览变量（JSON）</label><input class="shuru mono" v-model="yulanBianliang"></div>
      <div v-if="jiazai"><zhengzai-jiazai /></div>
      <div v-else class="biaoge-kuang">
        <table class="biaoge">
          <thead><tr><th>名称</th><th>标题</th><th>类型</th><th>操作</th></tr></thead>
          <tbody><tr v-for="t in lie" :key="t.id">
            <td>{{ t.mingcheng }}</td><td class="mono">{{ t.biaoti }}</td><td>{{ t.leixing }}</td>
            <td class="an-zu"><button class="an xiao" @click="yulan_x(t)">预览</button><button class="an xiao" @click="shanchu(t)">删除</button></td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="yulan" class="jian-tishi">预览：<b>{{ yulan.biaoti }}</b> — {{ yulan.neirong }}</div>
    </div>
  </section>`,
};

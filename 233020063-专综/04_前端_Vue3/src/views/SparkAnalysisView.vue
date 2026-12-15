<template>
  <div class="view-pad spark-view">
    <div class="sec-head">
      <h3 class="sec-title"><span v-html="ICONS.spark"></span> PySpark 深度分析</h3>
      <p class="sec-sub">
        全部指标由 Spark SQL / Spark MLlib 离线计算产出（analysis_job.py），
        在线服务仅作只读查询 — {{ city }}
      </p>
    </div>

    <!-- 模型评估概览 -->
    <section class="eval-grid">
      <PanelCard title="价格回归模型" subtitle="Spark MLlib LinearRegression" icon="spark" accent="#38bdf8" badge="MLlib">
        <div class="eval" v-if="model">
          <div class="eval__metrics">
            <div class="metric"><span class="metric__k">R²</span><span class="metric__v">{{ fmt(model.r2, 4) }}</span></div>
            <div class="metric"><span class="metric__k">RMSE</span><span class="metric__v">{{ fmt(model.rmse) }}</span></div>
            <div class="metric"><span class="metric__k">MAE</span><span class="metric__v">{{ fmt(model.mae) }}</span></div>
          </div>
          <div class="eval__meta">
            <span>训练集 {{ fmt(model.trainCnt) }} 条</span>
            <span>测试集 {{ fmt(model.testCnt) }} 条</span>
            <span>{{ model.featureCnt }} 个特征</span>
          </div>
          <p class="eval__note">{{ model.algorithm }} · 特征经 StandardScaler 标准化，8:2 划分训练/测试</p>
        </div>
        <div v-else class="empty">暂无模型评估数据</div>
      </PanelCard>

      <PanelCard title="特征影响权重" subtitle="标准化回归系数（绝对值降序）" icon="chart" accent="#a78bfa">
        <div class="bars" v-if="weights.length">
          <div class="bar" v-for="w in weights" :key="w.feature">
            <span class="bar__k">{{ featureName(w.feature) }}</span>
            <span class="bar__track">
              <i :style="{ width: barWidth(w.coefficient) + '%', background: w.coefficient >= 0 ? '#38bdf8' : '#f87171' }"></i>
            </span>
            <span class="bar__v mono" :class="{ neg: w.coefficient < 0 }">{{ fmt(w.coefficient, 2) }}</span>
          </div>
        </div>
        <div v-else class="empty">暂无特征权重</div>
      </PanelCard>
    </section>

    <!-- 相关性与聚类 -->
    <section class="eval-grid">
      <PanelCard title="Pearson 相关性" subtitle="各特征与单价的相关系数（全量 + 本城市）" icon="chart" accent="#34d399">
        <div class="bars" v-if="corr.length">
          <div class="bar" v-for="(c, i) in corrTop" :key="i">
            <span class="bar__k">{{ featureName(c.feature) }}<i class="tag" v-if="c.city === 'ALL'">全量</i></span>
            <span class="bar__track bar__track--dual">
              <i :style="corrStyle(c.pearsonR)"></i>
            </span>
            <span class="bar__v mono" :class="{ neg: c.pearsonR < 0 }">{{ fmt(c.pearsonR, 3) }}</span>
          </div>
          <p class="hint">共 {{ corr.length }} 条，按 |r| 展示前 10；n={{ corr[0] ? corr[0].sampleCnt : 0 }}</p>
        </div>
        <div v-else class="empty">暂无相关性数据</div>
      </PanelCard>

      <PanelCard title="KMeans 价格分群" subtitle="面积 / 单价 / 总价标准化后聚类 k=3" icon="spark" accent="#fbbf24" badge="MLlib">
        <div class="clusters" v-if="clusters.length">
          <div class="cluster" v-for="c in clusters" :key="c.clusterId">
            <div class="cluster__hd">
              <span class="cluster__dot"></span>
              <strong>{{ c.clusterLabel }}</strong>
              <em>{{ fmt(c.cnt) }} 套</em>
            </div>
            <div class="cluster__row"><span>均价</span><b class="mono">{{ fmt(c.avgUnitPrice) }} 元/㎡</b></div>
            <div class="cluster__row"><span>平均面积</span><b class="mono">{{ fmt(c.avgArea) }} ㎡</b></div>
            <div class="cluster__row"><span>平均总价</span><b class="mono">{{ fmt(c.avgTotalPrice) }} 万</b></div>
          </div>
        </div>
        <div v-else class="empty">暂无分群数据</div>
      </PanelCard>
    </section>

    <!-- 离散度 / 异常 -->
    <section class="eval-grid">
      <PanelCard title="区域单价离散度" subtitle="标准差 · 变异系数 CV · 四分位数" icon="pin" accent="#fb923c">
        <div class="table-wrap" v-if="disp.length">
          <table class="tbl">
            <thead><tr><th>行政区</th><th>样本</th><th>均价</th><th>标准差</th><th>CV</th><th>P25</th><th>中位数</th><th>P75</th></tr></thead>
            <tbody>
              <tr v-for="d in disp.slice(0, 10)" :key="d.district">
                <td>{{ d.district }}</td><td class="mono">{{ d.listingCnt }}</td>
                <td class="mono">{{ fmt(d.avgUnitPrice) }}</td><td class="mono">{{ fmt(d.stdUnitPrice) }}</td>
                <td class="mono">{{ fmt(d.cv, 3) }}</td><td class="mono">{{ fmt(d.p25) }}</td>
                <td class="mono">{{ fmt(d.p50) }}</td><td class="mono">{{ fmt(d.p75) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="empty">该城市暂无离散度数据</div>
      </PanelCard>

      <PanelCard title="价格异常检测" subtitle="IQR 1.5 倍四分位距" icon="chart" accent="#f87171">
        <div class="outlier" v-if="outlier">
          <div class="outlier__big">{{ fmt(outlier.outlierCnt) }}<i>套</i></div>
          <p class="outlier__sub">共 {{ fmt(outlier.totalCnt) }} 套房源，异常占比 <b>{{ (outlier.outlierRatio * 100).toFixed(2) }}%</b></p>
          <div class="outlier__bound">
            <span>合理区间</span>
            <b class="mono">{{ fmt(outlier.lowerBound) }} ~ {{ fmt(outlier.upperBound) }} 元/㎡</b>
          </div>
          <p class="hint">清洗阶段已按业务规则过滤极端值，此处为统计意义上的离群识别</p>
        </div>
        <div v-else class="empty">该城市暂无异常检测数据</div>
      </PanelCard>
    </section>

    <!-- 时序预测 -->
    <section>
      <PanelCard title="未来 3 个月均价预测" subtitle="Spark MLlib 线性回归拟合月度均价" icon="spark" accent="#fbbf24" badge="MLlib">
        <div class="predict" v-if="predict.length">
          <div class="pchip" v-for="(p, i) in predict" :key="i">
            <span class="pchip__m">{{ p.month }}</span>
            <span class="pchip__v mono">{{ fmt(p.predictedUnitPrice) }}<i>元/㎡</i></span>
          </div>
          <p class="hint">模型：{{ predict[0].modelName || 'Spark MLlib LinearRegression' }} · 按城市月度均价序列拟合</p>
        </div>
        <div v-else class="empty">该城市暂无预测数据（月度样本不足）</div>
      </PanelCard>
    </section>

    <p class="pipeline-note">
      计算链路：原始 JSONL → <b>clean_job.py</b>(Spark SQL 清洗) → <b>agg_job.py</b>(Spark SQL 聚合) →
      <b>analysis_job.py</b>(Spark MLlib 建模) → MySQL stat_* → Spring Boot API → 本页
    </p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api.js'
import { ICONS } from '../icons.js'
import PanelCard from '../components/PanelCard.vue'

const props = defineProps({ city: String })
const model = ref(null)
const weights = ref([])
const corr = ref([])
const clusters = ref([])
const disp = ref([])
const outlier = ref(null)
const predict = ref([])
const loading = ref(true)

const fmt = (n, d = 0) => n == null ? '—' : Number(n).toLocaleString('zh-CN',
  { minimumFractionDigits: d, maximumFractionDigits: d })

const LABELS = {
  area: '面积', room_cnt: '室数', hall_cnt: '厅数', floor_code: '楼层',
  total_price: '总价', district_idx: '行政区编码', unit_price: '单价'
}
const featureName = k => LABELS[k] || k

const maxAbsW = computed(() => Math.max(...weights.value.map(w => Math.abs(w.coefficient)), 1))
const barWidth = c => Math.max(6, Math.abs(c) / maxAbsW.value * 100)
const corrTop = computed(() => corr.value.slice(0, 10))
const corrStyle = r => {
  const w = Math.min(Math.abs(r) * 100, 100)
  return { width: Math.max(3, w) + '%', background: r >= 0 ? '#34d399' : '#f87171' }
}

async function load() {
  loading.value = true
  try {
    const d = await api.analysisOverview(props.city)
    model.value = (d.modelEval || [])[0] || null
    weights.value = d.featureWeights || []
    corr.value = d.correlations || []
    clusters.value = d.clusters || []
    disp.value = d.dispersion || []
    outlier.value = (d.outliers || [])[0] || null
    predict.value = d.predict || []
  } catch (e) {
    console.error('[spark-analysis] 加载失败', e)
    model.value = null; weights.value = []; corr.value = []; clusters.value = []
    disp.value = []; outlier.value = null; predict.value = []
  } finally { loading.value = false }
}
onMounted(load)
watch(() => props.city, load)
</script>

<style scoped>
.view-pad { padding: 4px 2px 8px; }
.sec-head { margin: 2px 2px 20px; }
.sec-title { margin: 0; font-size: 17px; font-weight: 700; color: var(--text-0);
  display: inline-flex; align-items: center; gap: 8px; }
.sec-title :deep(svg) { width: 18px; height: 18px; color: var(--accent); }
.sec-sub { margin: 4px 0 0; font-size: 12.5px; color: var(--text-2); }
.eval-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }
section > :deep(.panel) { height: 100%; }
.empty { color: var(--text-2); font-size: 13px; padding: 26px 0; text-align: center; }
.hint { margin: 12px 0 0; font-size: 11px; color: var(--text-2); line-height: 1.6; }
.mono { font-variant-numeric: tabular-nums; }

.eval__metrics { display: flex; gap: 12px; }
.metric { flex: 1; padding: 14px 16px; border-radius: 12px;
  background: linear-gradient(135deg, rgba(56,189,248,.16), rgba(56,189,248,.04));
  border: 1px solid color-mix(in srgb, #38bdf8 30%, transparent); }
.metric__k { display: block; font-size: 11px; color: var(--text-2); letter-spacing: .6px; }
.metric__v { display: block; margin-top: 6px; font-size: 21px; font-weight: 750; color: #7dd3fc; font-variant-numeric: tabular-nums; }
.eval__meta { display: flex; gap: 16px; flex-wrap: wrap; margin-top: 14px; font-size: 12px; color: var(--text-1); }
.eval__note { margin: 10px 0 0; font-size: 11px; color: var(--text-2); }

.bars { display: flex; flex-direction: column; gap: 10px; }
.bar { display: grid; grid-template-columns: 104px 1fr 66px; align-items: center; gap: 10px; font-size: 12px; }
.bar__k { color: var(--text-1); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bar__k .tag { font-style: normal; font-size: 9.5px; margin-left: 4px; padding: 1px 5px; border-radius: 5px;
  background: rgba(56,189,248,.15); color: #7dd3fc; }
.bar__track { height: 8px; border-radius: 6px; background: rgba(148,163,184,.14); overflow: hidden; }
.bar__track i { display: block; height: 100%; border-radius: 6px; transition: width .4s; }
.bar__v { text-align: right; color: #7dd3fc; }
.bar__v.neg { color: #f87171; }

.clusters { display: flex; flex-direction: column; gap: 12px; }
.cluster { padding: 12px 14px; border-radius: 12px; background: rgba(251,191,36,.06);
  border: 1px solid color-mix(in srgb, #fbbf24 24%, transparent); }
.cluster__hd { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 13px; color: var(--text-0); }
.cluster__dot { width: 8px; height: 8px; border-radius: 50%; background: #fbbf24; }
.cluster__hd em { margin-left: auto; font-style: normal; font-size: 11.5px; color: var(--text-2); }
.cluster__row { display: flex; justify-content: space-between; font-size: 11.5px; color: var(--text-2); padding: 2px 0; }
.cluster__row b { color: var(--text-1); font-weight: 600; }

.table-wrap { overflow-x: auto; }
.tbl { width: 100%; border-collapse: collapse; font-size: 11.5px; }
.tbl th { text-align: left; color: var(--text-2); font-weight: 600; padding: 7px 6px; border-bottom: 1px solid var(--panel-border); white-space: nowrap; }
.tbl td { padding: 7px 6px; color: var(--text-1); border-bottom: 1px solid rgba(148,163,184,.08); white-space: nowrap; }
.tbl tbody tr:hover { background: rgba(56,189,248,.06); }

.outlier__big { font-size: 38px; font-weight: 780; color: #fca5a5; line-height: 1.1; font-variant-numeric: tabular-nums; }
.outlier__big i { font-style: normal; font-size: 14px; margin-left: 6px; color: var(--text-2); }
.outlier__sub { margin: 8px 0 14px; font-size: 12.5px; color: var(--text-1); }
.outlier__sub b { color: #fca5a5; }
.outlier__bound { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px;
  background: rgba(248,113,113,.08); border: 1px solid rgba(248,113,113,.2); font-size: 12px; }
.outlier__bound span { color: var(--text-2); }
.outlier__bound b { color: var(--text-1); }

.predict { display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-start; }
.pchip { flex: 1 1 22%; min-width: 130px; padding: 14px 16px; border-radius: 12px;
  background: linear-gradient(135deg, rgba(251,191,36,.16), rgba(251,191,36,.04));
  border: 1px solid color-mix(in srgb, #fbbf24 30%, transparent); display: flex; flex-direction: column; gap: 6px; }
.pchip__m { font-size: 12px; color: var(--text-2); }
.pchip__v { font-size: 20px; font-weight: 750; color: #fcd34d; }
.pchip__v i { font-style: normal; font-size: 11px; margin-left: 3px; opacity: .8; }
.predict .hint { flex: 1 1 100%; }

.pipeline-note { margin: 22px 2px 0; padding: 12px 16px; border-radius: 12px; font-size: 11.5px;
  color: var(--text-2); background: rgba(56,189,248,.05); border: 1px dashed rgba(56,189,248,.25); line-height: 1.8; }
.pipeline-note b { color: #7dd3fc; font-weight: 600; }
@media (max-width: 980px) { .eval-grid { grid-template-columns: 1fr; } }
</style>

<template>
  <div class="view-pad analytics">
    <div class="sec-head">
      <h3 class="sec-title"><span v-html="ICONS.chart"></span> 数据洞察分析</h3>
      <p class="sec-sub">基于 {{ city }} 全量真实房源的多维统计与价格预测</p>
    </div>
    <section class="an-grid">
      <LayoutPie :city="city" />
      <AreaBar :city="city" />
      <TrendChart :city="city" />
      <PanelCard title="未来 3 个月均价预测" subtitle="Spark 回归预测" icon="spark" accent="#fbbf24">
        <div class="predict">
          <div v-if="loading" class="predict__loading">预测计算中…</div>
          <template v-else-if="predict.length">
            <div class="predict__row">
              <div class="pchip" v-for="(p,i) in predict" :key="i">
                <span class="pchip__m">{{ p.month }}</span>
                <span class="pchip__v mono">{{ fmt(p.predictedUnitPrice) }}<i>元/㎡</i></span>
              </div>
            </div>
            <PredictMiniChart :predict="predict" />
          </template>
          <div v-else class="predict__empty">暂无预测数据</div>
        </div>
      </PanelCard>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { api } from '../api.js'
import { ICONS } from '../icons.js'
import PanelCard from '../components/PanelCard.vue'
import LayoutPie from '../components/LayoutPie.vue'
import AreaBar from '../components/AreaBar.vue'
import TrendChart from '../components/TrendChart.vue'
import PredictMiniChart from '../components/PredictMiniChart.vue'

const props = defineProps({ city: String })
const predict = ref([])
const loading = ref(true)
const fmt = n => (n == null ? '—' : Number(n).toLocaleString())

async function load() {
  loading.value = true
  try { predict.value = await api.predictPrice(props.city) }
  catch (e) { console.error(e); predict.value = [] }
  finally { loading.value = false }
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
.an-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.predict { padding: 6px 4px; }
.predict__row { display: flex; gap: 12px; flex-wrap: wrap; }
.pchip { flex: 1 1 30%; min-width: 120px; padding: 14px 16px; border-radius: 12px;
  background: linear-gradient(135deg, rgba(251,191,36,.16), rgba(251,191,36,.04));
  border: 1px solid color-mix(in srgb, #fbbf24 30%, transparent); display: flex; flex-direction: column; gap: 6px;
  box-shadow: 0 0 18px -10px rgba(251,191,36,.45); }
.pchip__m { font-size: 12px; color: var(--text-2); }
.pchip__v { font-size: 20px; font-weight: 750; color: #fcd34d; }
.pchip__v i { font-style: normal; font-size: 11px; margin-left: 3px; opacity: .8; }
.predict__loading, .predict__empty { color: var(--text-2); font-size: 13px; padding: 18px 0; text-align: center; }
@media (max-width: 980px) { .an-grid { grid-template-columns: 1fr; } }
</style>

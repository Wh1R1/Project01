<template>
  <div class="view-pad overview">
    <!-- KPI 指标卡：统一底色 + 主色图标 + 高亮数值 + 玻璃拟态 -->
    <section class="kpis">
      <div class="kpi" v-for="k in kpiList" :key="k.label">
        <span class="kpi__icon" v-html="ICONS[k.icon]"></span>
        <div class="kpi__meta">
          <span class="kpi__label">{{ k.label }}</span>
          <div class="kpi__valueRow">
            <span class="kpi__value mono">{{ k.value }}</span>
            <span v-if="k.unit" class="kpi__unit">{{ k.unit }}</span>
          </div>
          <div class="kpi__foot">
            <span v-if="k.sub" class="kpi__sub">{{ k.sub }}</span>
            <span v-if="k.trend" class="kpi__trend" :class="k.trendDir">
              <span class="kpi__arrow">{{ k.trendDir === 'up' ? '▲' : '▼' }}</span>{{ k.trend }}
            </span>
          </div>
        </div>
      </div>
    </section>

    <!-- 图表双栏：区域均价 + 价格走势（组件自带卡片，避免双层嵌套） -->
    <section class="ov-grid-2">
      <RegionAvgChart :city="city" />
      <TrendChart :city="city" />
    </section>

    <!-- 真实房源图片条（精选） -->
    <section class="strip">
      <FeaturedGallery :city="city" />
    </section>

    <!-- 图表双栏：户型分布 + 热门小区 -->
    <section class="ov-grid-2">
      <LayoutPie :city="city" />
      <CommunityBar :city="city" />
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed } from 'vue'
import { api } from '../api.js'
import { ICONS } from '../icons.js'
import RegionAvgChart from '../components/RegionAvgChart.vue'
import TrendChart from '../components/TrendChart.vue'
import FeaturedGallery from '../components/FeaturedGallery.vue'
import LayoutPie from '../components/LayoutPie.vue'
import CommunityBar from '../components/CommunityBar.vue'

const props = defineProps({ city: String })
const kpis = ref({ total: null, avg: null, topName: null, topPrice: null, layoutCount: null, trend: null, trendDir: null, popularLayout: null })
const fmt = n => (n == null ? '—' : Number(n).toLocaleString())

const kpiList = computed(() => [
  { label: '房源总数', value: fmt(kpis.value.total), unit: '套', icon: 'database' },
  { label: '全市均价', value: fmt(kpis.value.avg), unit: '元/㎡', icon: 'tag', trend: kpis.value.trend, trendDir: kpis.value.trendDir },
  { label: '最高均价区域', value: kpis.value.topName || '—', sub: kpis.value.topPrice ? fmt(kpis.value.topPrice) + ' 元/㎡' : '', icon: 'pin' },
  { label: '最受欢迎户型', value: kpis.value.popularLayout?.layout || '—',
    sub: kpis.value.popularLayout ? `在售 ${fmt(kpis.value.popularLayout.listingCnt)} 套` : '', icon: 'heart' },
  { label: '在售户型', value: fmt(kpis.value.layoutCount), unit: '种', icon: 'grid' }
])

async function load() {
  try {
    const [page, regions, layout, trendRows, popular] = await Promise.all([
      api.houses({ city: props.city, page: 0, size: 1 }),
      api.regionAvgPrice(props.city),
      api.layoutDistribution(props.city),
      api.monthlyTrend(props.city, 2),
      api.popularLayout(props.city).catch(() => null)
    ])
    const valid = (regions || []).filter(r => r.avgUnitPrice)
    const avg = valid.length ? Math.round(valid.reduce((s, r) => s + r.avgUnitPrice, 0) / valid.length) : null
    const top = [...valid].sort((a, b) => b.avgUnitPrice - a.avgUnitPrice)[0]

    // 全市均价环比涨跌幅（最近两月）
    let trend = null, trendDir = null
    const tr = (trendRows || []).filter(r => r.avgUnitPrice).map(r => r.avgUnitPrice)
    if (tr.length >= 2) {
      const prev = tr[tr.length - 2], last = tr[tr.length - 1]
      if (prev) {
        const pct = ((last - prev) / prev) * 100
        trendDir = pct >= 0 ? 'up' : 'down'
        trend = Math.abs(pct).toFixed(1) + '%'
      }
    }

    kpis.value = {
      total: page.totalElements,
      avg,
      topName: top ? top.district : null,
      topPrice: top ? top.avgUnitPrice : null,
      layoutCount: (layout?.layoutDist || []).length,
      trend, trendDir,
      popularLayout: popular || null
    }
  } catch (e) { console.error('Overview KPI 加载失败', e) }
}
onMounted(load)
watch(() => props.city, load)
</script>

<style scoped>
.view-pad { padding: 4px 2px 8px; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: var(--gap-section); }
.kpi { position: relative; display: flex; align-items: center; gap: 16px; padding: 20px 22px; border-radius: var(--radius);
  overflow: hidden;
  /* 玻璃拟态：低透白填充 + 极细白色内描边 + 微弱主色外发光 */
  background: var(--glass-fill);
  border: 1px solid var(--glass-stroke);
  box-shadow: var(--glass-glow);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  transition: transform .28s, border-color .28s, box-shadow .28s; }
.kpi:hover { transform: translateY(-4px); border-color: var(--panel-border-strong);
  box-shadow: 0 20px 44px -18px rgba(2,6,23,.85), 0 0 26px -12px rgba(56,189,248,.35); }
.kpi__icon { width: 46px; height: 46px; flex: 0 0 auto; border-radius: 13px; display: grid; place-items: center;
  color: var(--accent); background: color-mix(in srgb, var(--accent) 14%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 28%, transparent); }
.kpi__icon :deep(svg) { width: 23px; height: 23px; }
.kpi__meta { display: flex; flex-direction: column; gap: 4px; min-width: 0; flex: 1; }
.kpi__label { font-size: 12.5px; color: var(--text-2); letter-spacing: .5px; }
.kpi__valueRow { display: flex; align-items: baseline; gap: 5px; }
.kpi__value { font-size: 27px; font-weight: 780; color: var(--text-0); line-height: 1.05; letter-spacing: .3px;
  text-shadow: 0 0 16px rgba(56,189,248,.18); }
.kpi__unit { font-size: 12px; color: var(--text-2); font-weight: 500; }
.kpi__foot { display: flex; align-items: center; gap: 8px; min-height: 16px; flex-wrap: wrap; }
.kpi__sub { font-size: 12px; color: var(--text-2); }
.kpi__trend { display: inline-flex; align-items: center; gap: 3px; font-size: 12px; font-weight: 650; font-variant-numeric: tabular-nums; }
.kpi__trend.up { color: #f87171; }
.kpi__trend.down { color: #4ade80; }
.kpi__arrow { font-size: 9px; line-height: 1; }
.ov-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: var(--gap-section); }
.strip { margin-bottom: var(--gap-section); }
@media (max-width: 980px) {
  .kpis { grid-template-columns: repeat(2, 1fr); }
  .ov-grid-2 { grid-template-columns: 1fr; }
}
</style>

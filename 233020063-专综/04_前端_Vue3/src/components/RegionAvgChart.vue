<template>
  <PanelCard title="各区域二手房均价" subtitle="单位：元/㎡ · 价高色暖，Top3 高价区域高亮"
    icon="bars" accent="#38bdf8" :loading="loading" :error="error">
    <div ref="el" class="chart"></div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api.js'
import PanelCard from './PanelCard.vue'
import { TEXT_PRIMARY, baseGrid, tooltip, categoryAxis, valueAxis, heatBar } from '../chartTheme.js'

const props = defineProps({ city: String })
const el = ref(null)
let chart = null
const loading = ref(true)
const error = ref(false)

async function render() {
  loading.value = true
  error.value = false
  try {
    const rows = await api.regionAvgPrice(props.city)
    const sorted = [...rows].sort((a, b) => a.avgUnitPrice - b.avgUnitPrice)
    const n = sorted.length
    const districts = sorted.map(r => r.district)
    const prices = sorted.map(r => r.avgUnitPrice)
    const min = Math.min(...prices)
    const max = Math.max(...prices)
    const span = (max - min) || 1
    // Top3 高价区域（升序后末尾 3 个）强对比高亮
    const data = sorted.map((r, i) => {
      const t = (r.avgUnitPrice - min) / span
      const isTop = i >= n - 3
      return {
        value: r.avgUnitPrice,
        itemStyle: {
          color: heatBar(t),
          borderRadius: [0, 6, 6, 0],
          shadowBlur: isTop ? 16 : 0,
          shadowColor: isTop ? 'rgba(244,63,94,.55)' : 'transparent'
        }
      }
    })
    chart.setOption({
      tooltip: { ...tooltip(true), valueFormatter: v => (v == null ? '' : Number(v).toLocaleString() + ' 元/㎡') },
      grid: { ...baseGrid, right: 66 },
      xAxis: valueAxis('元/㎡'),
      yAxis: categoryAxis(districts, {
        axisLabel: { color: TEXT_PRIMARY, fontSize: 12 }
      }),
      series: [{
        type: 'bar', data, barWidth: '58%',
        // 末端悬浮式气泡标签（留白 + 圆角胶囊）
        label: {
          show: true, position: 'right', distance: 10, color: TEXT_PRIMARY, fontSize: 11, fontWeight: 600,
          backgroundColor: 'rgba(15,23,42,.72)', borderRadius: 8, padding: [3, 8],
          borderColor: 'rgba(148,163,184,.25)', borderWidth: 1,
          formatter: p => Number(p.value).toLocaleString()
        },
        labelLayout: { hideOverlap: true },
        emphasis: { itemStyle: { shadowBlur: 18, shadowColor: 'rgba(56,189,248,.5)' } },
        animationDelay: i => i * 45
      }]
    }, { notMerge: true })
  } catch (e) { error.value = true; console.error(e) }
  finally { loading.value = false }
}

onMounted(() => { chart = echarts.init(el.value); render(); window.addEventListener('resize', resize) })
onBeforeUnmount(() => { window.removeEventListener('resize', resize); chart && chart.dispose() })
function resize() { chart && chart.resize() }
watch(() => props.city, render)
</script>

<style scoped>
.chart { height: 360px; }
</style>

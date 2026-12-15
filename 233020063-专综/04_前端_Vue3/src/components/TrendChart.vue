<template>
  <PanelCard title="月度均价走势与预测" subtitle="实线为历史，金色虚线为预测（含置信区间）"
    icon="trend" accent="#818cf8" :loading="loading" :error="error">
    <div ref="el" class="chart"></div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api.js'
import PanelCard from './PanelCard.vue'
import { grad, TEXT_PRIMARY, baseGrid, tooltip, categoryAxis, valueAxis } from '../chartTheme.js'

const props = defineProps({ city: String })
const el = ref(null)
let chart = null
const loading = ref(true)
const error = ref(false)
const BAND = 0.03  // 置信区间 ±3%

async function render() {
  loading.value = true
  error.value = false
  try {
    const [rows, preds] = await Promise.all([
      api.monthlyTrend(props.city, 12),
      api.predictPrice(props.city)
    ])
    const months = rows.map(r => r.month)
    const prices = rows.map(r => r.avgUnitPrice)
    const predMonths = preds.map(p => p.month)
    const predPrices = preds.map(p => p.predictedUnitPrice)
    const allMonths = [...months, ...predMonths]
    const actual = [...prices, ...predMonths.map(() => null)]
    const predict = [...months.map(() => null), ...predPrices]

    // 置信区间色带：以最后一个实际点为锚，向预测区间展开
    const junction = months.length - 1
    const lastActual = prices[junction]
    const lower = allMonths.map(() => null)
    const upper = allMonths.map(() => null)
    if (lastActual != null) {
      lower[junction] = lastActual
      upper[junction] = lastActual * (1 + BAND)
      predPrices.forEach((p, i) => {
        const idx = months.length + i
        lower[idx] = p * (1 - BAND)
        upper[idx] = p * (1 + BAND)
      })
    }
    const bandTop = allMonths.map((_, i) => (lower[i] == null || upper[i] == null ? null : upper[i] - lower[i]))

    chart.setOption({
      tooltip: { ...tooltip(true), valueFormatter: v => (v == null ? '' : Number(v).toLocaleString() + ' 元/㎡') },
      legend: { data: ['实际均价', '预测均价'], top: 0, right: 0, icon: 'roundRect', itemWidth: 14, itemHeight: 8, textStyle: { color: '#94a3b8' } },
      grid: { ...baseGrid, top: 44 },
      xAxis: categoryAxis(allMonths, {
        axisLabel: {
          color: TEXT_PRIMARY, fontSize: 11, hideOverlap: true,
          formatter: (v, i) => {
            const m = Number(v.slice(-2))
            return (m === 3 || m === 6 || m === 9 || m === 12 || i === 0 || i === allMonths.length - 1) ? v : ''
          }
        }
      }),
      yAxis: valueAxis('元/㎡'),
      series: [
        // 置信区间（不进图例、不进提示）
        { name: '置信下', type: 'line', data: lower, stack: 'conf', symbol: 'none', lineStyle: { opacity: 0 }, areaStyle: { opacity: 0 }, silent: true, tooltip: { show: false }, z: 1 },
        { name: '置信上', type: 'line', data: bandTop, stack: 'conf', symbol: 'none', lineStyle: { opacity: 0 },
          areaStyle: { color: 'rgba(251,191,36,0.12)' }, silent: true, tooltip: { show: false }, z: 1 },
        // 历史实际
        { name: '实际均价', type: 'line', data: actual, smooth: true, connectNulls: false,
          symbol: 'circle', symbolSize: 5, showSymbol: true,
          lineStyle: { width: 3, color: '#38bdf8' },
          itemStyle: { color: '#38bdf8', borderColor: '#0b1222', borderWidth: 2 },
          areaStyle: { color: grad('#38bdf8', 'rgba(56,189,248,0)', true) },
          emphasis: { focus: 'series', scale: 2.2 },
          animationDuration: 900, z: 3 },
        // 预测（暖金 + 微弱发光）
        { name: '预测均价', type: 'line', data: predict, smooth: true, connectNulls: false,
          symbol: 'circle', symbolSize: 5,
          lineStyle: { width: 3, type: 'dashed', color: '#fbbf24', shadowBlur: 10, shadowColor: 'rgba(251,191,36,.6)' },
          itemStyle: { color: '#fbbf24', borderColor: '#0b1222', borderWidth: 2 },
          emphasis: { focus: 'series', scale: 2.2 },
          z: 4 }
      ]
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
.chart { height: 300px; }
</style>

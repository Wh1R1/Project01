<template>
  <div ref="el" class="mini-chart"></div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { grad, TEXT_PRIMARY, categoryAxis, valueAxis, tooltip } from '../chartTheme.js'

const props = defineProps({ predict: { type: Array, default: () => [] } })
const el = ref(null)
let chart = null
const fmt = n => (n == null ? '—' : Number(n).toLocaleString())

function render() {
  if (!el.value || !props.predict.length) return
  if (!chart) chart = echarts.init(el.value)
  const months = props.predict.map(p => p.month)
  const prices = props.predict.map(p => p.predictedUnitPrice)
  const changes = prices.map((v, i) => i === 0 ? 0 : ((v - prices[i - 1]) / prices[i - 1]) * 100)
  chart.setOption({
    tooltip: {
      ...tooltip(true),
      formatter: p => {
        const i = p[0].dataIndex
        const chg = i === 0 ? '—' : (changes[i] > 0 ? '+' : '') + changes[i].toFixed(2) + '%'
        return `${months[i]}<br/>预测均价：<b>${fmt(prices[i])}</b> 元/㎡<br/>环比：${chg}`
      }
    },
    grid: { left: 12, right: 12, top: 52, bottom: 22 },
    xAxis: categoryAxis(months, { axisLabel: { color: TEXT_PRIMARY, fontSize: 11 } }),
    yAxis: { ...valueAxis(''), show: false, splitLine: { show: false } },
    series: [
      {
        type: 'line', data: prices, smooth: true, symbol: 'circle', symbolSize: 8,
        lineStyle: { width: 3, color: '#fbbf24', shadowBlur: 12, shadowColor: 'rgba(251,191,36,.55)' },
        itemStyle: { color: '#fbbf24', borderColor: '#0b1222', borderWidth: 2 },
        areaStyle: { color: grad('#fbbf24', '#f59e0b', true) },
        label: {
          show: true, position: 'top', distance: 12, color: '#fcd34d', fontSize: 11, fontWeight: 700,
          backgroundColor: 'rgba(15,23,42,.72)', borderRadius: 6, padding: [3, 7],
          borderColor: 'rgba(251,191,36,.35)', borderWidth: 1,
          formatter: p => fmt(p.value)
        }
      },
      {
        type: 'bar', data: changes, barWidth: '34%',
        itemStyle: {
          borderRadius: [4, 4, 0, 0],
          color: p => p.value >= 0
            ? new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(251,191,36,.7)' }, { offset: 1, color: 'rgba(251,191,36,.12)' }])
            : new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(74,222,128,.7)' }, { offset: 1, color: 'rgba(74,222,128,.12)' }])
        },
        label: {
          show: true, position: 'top', distance: 6, color: '#e2e8f0', fontSize: 10, fontWeight: 600,
          backgroundColor: 'rgba(15,23,42,.72)', borderRadius: 6, padding: [2, 6],
          borderColor: 'rgba(148,163,184,.25)', borderWidth: 1,
          formatter: p => (p.value > 0 ? '+' : '') + p.value.toFixed(1) + '%'
        }
      }
    ]
  }, { notMerge: true })
  requestAnimationFrame(() => chart && chart.resize())
}

onMounted(async () => {
  await nextTick()
  render()
  window.addEventListener('resize', resize)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  chart && chart.dispose()
})
function resize() { chart && chart.resize() }
watch(() => props.predict, async () => { await nextTick(); render() }, { deep: true })
</script>

<style scoped>
.mini-chart { width: 100%; height: 150px; border-radius: 10px; background: rgba(2,6,23,.28); }
</style>

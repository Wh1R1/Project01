<template>
  <PanelCard title="面积分段分布" subtitle="各面积段挂牌量与均价"
    icon="grid" accent="#2dd4bf" :loading="loading" :error="error">
    <div ref="el" class="chart"></div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api.js'
import PanelCard from './PanelCard.vue'
import { grad, baseGrid, tooltip, categoryAxis, valueAxis } from '../chartTheme.js'

const props = defineProps({ city: String, district: String })
const el = ref(null)
let chart = null
const loading = ref(true)
const error = ref(false)
const ORDER = ['<60㎡', '60-90㎡', '90-120㎡', '120-144㎡', '144-200㎡', '>200㎡']

async function render() {
  loading.value = true
  error.value = false
  try {
    const data = await api.layoutDistribution(props.city, props.district)
    const buckets = data.areaBucket || []
    const map = Object.fromEntries(buckets.map(b => [b.areaBucket, b]))
    const xs = ORDER.filter(x => map[x])
    const cnt = xs.map(x => map[x].cnt)
    const price = xs.map(x => map[x].avgUnitPrice)
    chart.setOption({
      tooltip: { ...tooltip(true) },
      legend: { data: ['套数', '均价(元/㎡)'], top: 0, right: 0, icon: 'roundRect', itemWidth: 14, itemHeight: 8, textStyle: { color: '#94a3b8' } },
      grid: { ...baseGrid, top: 44, right: 52 },
      xAxis: categoryAxis(xs),
      yAxis: [
        valueAxis('套数'),
        { ...valueAxis('均价', { position: 'right', splitLine: { show: false } }) }
      ],
      series: [
        { name: '套数', type: 'bar', data: cnt, barWidth: '46%', itemStyle: { borderRadius: [6, 6, 0, 0], color: grad('#38bdf8', '#818cf8', false) } },
        { name: '均价(元/㎡)', type: 'line', yAxisIndex: 1, data: price, smooth: true,
          showSymbol: false, symbol: 'circle', symbolSize: 9,
          lineStyle: { width: 3, color: '#f59e0b' },
          itemStyle: { color: '#f59e0b', borderColor: '#0b1222', borderWidth: 2 },
          emphasis: { scale: true, label: { show: true, color: '#fbbf24', fontSize: 11, formatter: p => Number(p.value).toLocaleString() } }
        }
      ]
    }, { notMerge: true })
  } catch (e) { error.value = true; console.error(e) }
  finally { loading.value = false }
}

onMounted(() => { chart = echarts.init(el.value); render(); window.addEventListener('resize', resize) })
onBeforeUnmount(() => { window.removeEventListener('resize', resize); chart && chart.dispose() })
function resize() { chart && chart.resize() }
watch(() => [props.city, props.district], render)
</script>

<style scoped>
.chart { height: 340px; }
</style>

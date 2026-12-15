<template>
  <PanelCard title="面积分段分布" subtitle="各面积段挂牌量玫瑰图（半径=套数，色温=均价）"
    icon="grid" accent="#2dd4bf" :loading="loading" :error="error">
    <div ref="el" class="chart"></div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api.js'
import PanelCard from './PanelCard.vue'
import { heat, TEXT_PRIMARY, tooltip } from '../chartTheme.js'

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
    const data = await api.layoutDistribution(props.city, props.district || null)
    const buckets = data.areaBucket || []
    const map = Object.fromEntries(buckets.map(b => [b.areaBucket, b]))
    const xs = ORDER.filter(x => map[x])
    const cnt = xs.map(x => map[x].cnt)
    const price = xs.map(x => map[x].avgUnitPrice)
    const min = Math.min(...price), max = Math.max(...price)
    const span = (max - min) || 1

    const seriesData = xs.map((x, i) => ({
      name: x,
      value: cnt[i],
      price: price[i],
      itemStyle: {
        color: heat((price[i] - min) / span),
        shadowBlur: 10,
        shadowColor: 'rgba(0,0,0,.35)'
      }
    }))

    chart.setOption({
      tooltip: {
        ...tooltip(true),
        formatter: p => {
          return `${p.name}<br/>挂牌量：<b>${p.value}</b> 套<br/>均价：<b>${Number(p.data.price).toLocaleString()}</b> 元/㎡`
        }
      },
      polar: { radius: ['24%', '72%'] },
      angleAxis: {
        type: 'category',
        data: xs,
        startAngle: 75,
        axisLine: { lineStyle: { color: 'rgba(148,163,184,.20)' } },
        axisTick: { show: false },
        axisLabel: { color: TEXT_PRIMARY, fontSize: 11, interval: 0 }
      },
      radiusAxis: {
        min: 0,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { show: false },
        splitLine: { lineStyle: { color: 'rgba(148,163,184,.08)' } }
      },
      series: [{
        type: 'bar',
        data: seriesData,
        coordinateSystem: 'polar',
        roseType: 'radius',
        barWidth: '66%',
        itemStyle: { borderRadius: 6 },
        emphasis: { itemStyle: { shadowBlur: 20, shadowColor: 'rgba(56,189,248,.5)' } },
        animationDuration: 900,
        animationDelay: i => i * 60
      }]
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
.chart { height: 320px; }
</style>

<template>
  <PanelCard title="户型分布" subtitle="不同户型挂牌占比"
    icon="pie" accent="#c084fc" :loading="loading" :error="error">
    <div ref="el" class="chart"></div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api.js'
import PanelCard from './PanelCard.vue'
import { PALETTE, TEXT_PRIMARY, TEXT_SECONDARY, tooltip } from '../chartTheme.js'

const props = defineProps({ city: String, district: String })
const el = ref(null)
let chart = null
const loading = ref(true)
const error = ref(false)

async function render() {
  loading.value = true
  error.value = false
  try {
    const data = await api.layoutDistribution(props.city, props.district)
    const layout = data.layoutDist || []
    const total = layout.reduce((s, r) => s + r.cnt, 0)
    chart.setOption({
      color: PALETTE,
      tooltip: { ...tooltip(false), formatter: '{b}<br/>{c} 套 ({d}%)' },
      legend: { type: 'scroll', bottom: 0, left: 'center', textStyle: { color: TEXT_SECONDARY, fontSize: 11 }, itemWidth: 10, itemHeight: 10, itemGap: 12 },
      graphic: [
        { type: 'text', left: 'center', top: '38%', style: { text: Number(total).toLocaleString(), fill: TEXT_PRIMARY, fontSize: 22, fontWeight: 700, textAlign: 'center' } },
        { type: 'text', left: 'center', top: '52%', style: { text: '在售套数', fill: TEXT_SECONDARY, fontSize: 12, textAlign: 'center' } }
      ],
      series: [{
        type: 'pie', radius: ['52%', '74%'], center: ['50%', '46%'], avoidLabelOverlap: true,
        itemStyle: { borderColor: '#0b1222', borderWidth: 2, borderRadius: 6 },
        label: { show: true, color: TEXT_SECONDARY, fontSize: 11, formatter: '{b}\n{c}' },
        labelLine: { length: 10, length2: 8, lineStyle: { color: 'rgba(148,163,184,.4)' } },
        data: layout.map(r => ({ name: r.layout, value: r.cnt }))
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
.chart { height: 300px; }
</style>

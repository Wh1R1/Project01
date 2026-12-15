<template>
  <PanelCard title="热门小区挂牌量" subtitle="量价气泡图 · 气泡越大挂牌越多 · 越暖表示均价越高"
    icon="building" accent="#f472b6" :loading="loading" :error="error">
    <div class="chart-wrap">
      <div ref="el" class="chart"></div>
      <!-- 鼠标悬停气泡时展示的小区图片 -->
      <transition name="pop">
        <div v-show="pop.show" class="com-pop" :style="popStyle">
          <img v-if="pop.img" :src="pop.img" alt="" referrerpolicy="no-referrer" @error="onImgErr" />
          <div v-else class="com-pop__empty">暂无图片</div>
          <div class="com-pop__cap">{{ pop.name }} · 挂牌 {{ pop.cnt }} 套</div>
        </div>
      </transition>
    </div>
  </PanelCard>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'
import { api, isRealImage } from '../api.js'
import PanelCard from './PanelCard.vue'
import { TEXT_PRIMARY, TEXT_SECONDARY, baseGrid, tooltip, categoryAxis, valueAxis, heat } from '../chartTheme.js'

const props = defineProps({ city: String, district: String })
const el = ref(null)
let chart = null
const loading = ref(true)
const error = ref(false)
const imgMap = {}
const names = []
const cnt = []
const price = []

const pop = reactive({ show: false, img: '', name: '', cnt: 0, x: 0, y: 0 })
const popStyle = ref({})

function updatePopStyle() {
  const w = 220, h = 170
  let x = pop.x + 18, y = pop.y + 18
  if (x + w > (el.value ? el.value.clientWidth : 9999)) x = pop.x - w - 18
  if (y + h > (el.value ? el.value.clientHeight : 9999)) y = pop.y - h - 18
  popStyle.value = { left: Math.max(4, x) + 'px', top: Math.max(4, y) + 'px' }
}

function sizeByCount(c) {
  // 1 套时直径约 16，2 套 22，3 套 26，4+ 套按 sqrt 增长
  return Math.sqrt(Math.max(1, c)) * 12 + 6
}

async function render() {
  loading.value = true
  error.value = false
  try {
    const rows = await api.communityTop10(props.city, props.district)
    // 按挂牌量降序，取前 10
    const sorted = [...rows].sort((a, b) => b.listingCnt - a.listingCnt).slice(0, 10)
    names.length = 0; cnt.length = 0; price.length = 0
    for (const k in imgMap) delete imgMap[k]

    const prices = sorted.map(r => r.avgUnitPrice)
    const minP = Math.min(...prices, 0), maxP = Math.max(...prices, 1)
    const spanP = (maxP - minP) || 1

    const data = sorted.map((r, i) => {
      names.push(r.community); cnt.push(r.listingCnt); price.push(r.avgUnitPrice)
      imgMap[r.community] = isRealImage(r.imageUrl) ? r.imageUrl : ''
      const t = (r.avgUnitPrice - minP) / spanP
      return {
        value: [r.avgUnitPrice, i, r.listingCnt],
        itemStyle: {
          color: heat(t),
          shadowBlur: 12,
          shadowColor: heat(t)
        },
        label: {
          show: i < 3,
          position: 'right',
          formatter: `{a|${r.listingCnt}套}\n{b|${Number(r.avgUnitPrice).toLocaleString()}}`,
          rich: {
            a: { color: '#f1f5f9', fontSize: 12, fontWeight: 700, padding: [0, 0, 2, 0] },
            b: { color: TEXT_SECONDARY, fontSize: 10 }
          }
        }
      }
    })

    chart.setOption({
      tooltip: {
        ...tooltip(false),
        formatter: p => {
          const i = p.dataIndex
          return `<b>${names[i]}</b><br/>挂牌量：${cnt[i]} 套<br/>均价：${Number(price[i]).toLocaleString()} 元/㎡`
        }
      },
      grid: { ...baseGrid, left: 110, right: 80, top: 16, bottom: 20 },
      xAxis: valueAxis('均价（元/㎡）'),
      yAxis: categoryAxis(names, {
        axisLabel: { color: TEXT_PRIMARY, fontSize: 11 },
        inverse: true // 挂牌量多的排在上方
      }),
      series: [{
        type: 'scatter',
        data,
        symbolSize: p => sizeByCount(p[2]),
        emphasis: {
          scale: true,
          itemStyle: { borderColor: '#fff', borderWidth: 2, shadowBlur: 20, shadowColor: 'rgba(56,189,248,.7)' }
        },
        labelLayout: { hideOverlap: true }
      }]
    }, { notMerge: true })
  } catch (e) { error.value = true; console.error(e) }
  finally { loading.value = false }
}

function onImgErr(e) { e.target.style.display = 'none' }

onMounted(() => {
  chart = echarts.init(el.value)
  chart.on('mouseover', p => {
    const c = p.name || names[p.dataIndex]
    if (!c) return
    pop.img = imgMap[c] || ''
    pop.name = c
    pop.cnt = cnt[p.dataIndex] || 0
    pop.show = true
  })
  chart.on('mouseout', () => { pop.show = false })
  chart.getZr().on('mousemove', e => {
    if (!pop.show) return
    pop.x = e.offsetX; pop.y = e.offsetY
    updatePopStyle()
  })
  render()
  window.addEventListener('resize', resize)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  chart && chart.dispose()
})
function resize() { chart && chart.resize() }
watch(() => [props.city, props.district], render)
</script>

<style scoped>
.chart-wrap { position: relative; }
.chart { height: 360px; }
.com-pop {
  position: absolute; z-index: 20; width: 220px;
  background: rgba(15, 23, 42, 0.96);
  border: 1px solid rgba(148, 163, 184, 0.35);
  border-radius: 12px; padding: 8px;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
  pointer-events: none;
}
.com-pop img { width: 100%; height: 132px; object-fit: cover; border-radius: 8px; display: block; }
.com-pop__empty {
  width: 100%; height: 132px; border-radius: 8px; display: flex;
  align-items: center; justify-content: center; color: #94a3b8; font-size: 12px;
  background: rgba(148, 163, 184, 0.12);
}
.com-pop__cap {
  margin-top: 6px; font-size: 12px; color: #e2e8f0;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.pop-enter-active, .pop-leave-active { transition: opacity .15s ease; }
.pop-enter-from, .pop-leave-to { opacity: 0; }
</style>

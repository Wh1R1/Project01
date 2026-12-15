// ECharts 暗色主题通用配置（统一配色 / 坐标轴 / 提示框 / 渐变）
import * as echarts from 'echarts'

// 品牌内聚调色板：蓝 → 紫，避免花哨多色（去掉金 / 青 / 粉的离散使用）
export const PALETTE = ['#38bdf8', '#818cf8', '#a78bfa', '#c084fc', '#22d3ee', '#60a5fa', '#7c8cf8', '#b794f6']
export const TEXT_PRIMARY = '#f1f5f9'
export const TEXT_SECONDARY = '#94a3b8'

// 弱化后的坐标轴 / 网格（透明度 < 30%，让图形成为绝对焦点）
export const AXIS_LINE = 'rgba(148,163,184,0.20)'
export const AXIS_FAINT = 'rgba(148,163,184,0.28)'
export const SPLIT_FAINT = 'rgba(148,163,184,0.07)'

// vertical=true 表示从上到下的纵向渐变（面积填充），否则为横向渐变（柱状）
export function grad(from, to, vertical = false) {
  return new echarts.graphic.LinearGradient(
    vertical ? 0 : 0, vertical ? 0 : 0,
    vertical ? 0 : 1, vertical ? 1 : 0,
    [{ offset: 0, color: from }, { offset: 1, color: to }]
  )
}

// —— 价格「冷→暖」热力色：低价蓝青，高价红橙 ——
// stops 在 0→1 上由冷到暖过渡，天然强化「价高色暖」认知
const HEAT_STOPS = ['#22d3ee', '#38bdf8', '#7da9ff', '#fb923c', '#f43f5e']
function hexToRgb(h) {
  const n = parseInt(h.slice(1), 16)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}
function lerp(a, b, t) { return Math.round(a + (b - a) * t) }
function mix(c1, c2, t) {
  const a = hexToRgb(c1), b = hexToRgb(c2)
  return `rgb(${lerp(a[0], b[0], t)}, ${lerp(a[1], b[1], t)}, ${lerp(a[2], b[2], t)})`
}
// t∈[0,1] 返回热力色（实心）
export function heat(t) {
  const x = Math.max(0, Math.min(1, t)) * (HEAT_STOPS.length - 1)
  const i = Math.floor(x), f = x - i
  return f <= 0 ? HEAT_STOPS[i] : mix(HEAT_STOPS[i], HEAT_STOPS[i + 1], f)
}
// 单条「单向渐变」填充：左端低透明 → 右端热力实色
export function heatBar(t) {
  const c = heat(t)
  return new echarts.graphic.LinearGradient(0, 0, 1, 0, [
    { offset: 0, color: 'rgba(148,163,184,0.25)' },
    { offset: 0.55, color: c },
    { offset: 1, color: c }
  ])
}

export const baseGrid = { left: 56, right: 28, top: 36, bottom: 30, containLabel: true }

export function tooltip(axis = true) {
  const base = {
    backgroundColor: 'rgba(11,18,34,0.94)',
    borderColor: 'rgba(148,163,184,0.28)',
    borderWidth: 1,
    padding: [9, 13],
    textStyle: { color: TEXT_PRIMARY, fontSize: 12.5 },
    extraCssText: 'border-radius:10px; box-shadow:0 10px 30px -10px rgba(0,0,0,.6);'
  }
  if (!axis) return { ...base, trigger: 'item' }
  return {
    ...base,
    trigger: 'axis',
    axisPointer: { type: 'line', lineStyle: { color: 'rgba(148,163,184,0.45)', type: 'dashed' }, z: 0 }
  }
}

export function categoryAxis(data, opts = {}) {
  return {
    type: 'category',
    data,
    axisLine: { lineStyle: { color: AXIS_LINE } },
    axisTick: { show: false },
    axisLabel: { color: '#e2e8f0', fontSize: 12 },
    ...opts
  }
}

export function valueAxis(name = '', opts = {}) {
  return {
    type: 'value',
    name,
    nameTextStyle: { color: TEXT_SECONDARY, fontSize: 11, padding: [0, 0, 0, 0] },
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: TEXT_SECONDARY, fontSize: 12 },
    splitLine: { lineStyle: { color: SPLIT_FAINT, type: 'dashed' } },
    ...opts
  }
}

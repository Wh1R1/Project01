<template>
  <div class="app">
    <header class="topbar">
      <div class="brand">
        <span class="brand__logo" v-html="ICONS.house"></span>
        <div class="brand__txt">
          <h1 class="brand__title">二手房价数据看板</h1>
          <p class="brand__sub">Second-hand Housing Intelligence · 真实房源驱动</p>
        </div>
      </div>

      <nav class="nav">
        <button v-for="v in VIEWS" :key="v.key" class="nav__btn"
          :class="{ active: current === v.key }" @click="current = v.key">
          <span class="nav__ico" v-html="ICONS[v.icon]"></span>{{ v.label }}
        </button>
      </nav>

      <div class="citysel">
        <span class="citysel__label">城市</span>
        <div class="select-wrap">
          <select v-model="city" @change="onCityChange">
            <option v-for="c in cityOptions" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
        <button class="refresh" :class="{ spinning: refreshing }" title="刷新数据" @click="refresh">
          <span v-html="ICONS.refresh"></span>
        </button>
      </div>
    </header>

    <main class="stage">
      <transition name="fade" mode="out-in">
        <component :is="currentComp" :key="current + '|' + city" :city="city" :districts="districts" />
      </transition>
    </main>

    <footer class="foot">
      数据来源：链家网真实在售二手房
    </footer>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { api } from './api.js'
import { ICONS } from './icons.js'
import OverviewView from './views/OverviewView.vue'
import ListingsView from './views/ListingsView.vue'
import AnalyticsView from './views/AnalyticsView.vue'
import RegionView from './views/RegionView.vue'
import SparkAnalysisView from './views/SparkAnalysisView.vue'

const VIEWS = [
  { key: 'overview', label: '总览', icon: 'home' },
  { key: 'listings', label: '房源', icon: 'list' },
  { key: 'analytics', label: '分析', icon: 'chart' },
  { key: 'region', label: '区域', icon: 'pin' },
  { key: 'spark', label: 'Spark 分析', icon: 'spark' },
]
const comps = { overview: OverviewView, listings: ListingsView, analytics: AnalyticsView,
                region: RegionView, spark: SparkAnalysisView }

const current = ref('overview')
const currentComp = computed(() => comps[current.value])

const city = ref('成都')
const cityOptions = ref(['成都'])
const districts = ref([])
const refreshing = ref(false)
const updatedAt = ref(new Date().toLocaleString('zh-CN', { hour12: false }))

const DISTRICT_FALLBACK = ['高新区', '锦江区', '武侯区', '青羊区', '金牛区', '成华区', '天府新区', '双流区', '温江区', '郫都区', '龙泉驿区', '新都区', '青白江区']

async function loadCities() {
  try {
    const cs = await api.cities()
    if (cs && cs.length) {
      cityOptions.value = cs
      if (!cs.includes(city.value)) city.value = cs[0]
    }
  } catch (e) { console.error('城市列表加载失败', e) }
}

async function loadDistricts() {
  try {
    const regions = await api.regionAvgPrice(city.value)
    const ds = (regions || []).map(r => r.district).filter(Boolean)
    districts.value = ds.length ? [...new Set(ds)] : DISTRICT_FALLBACK
  } catch (e) { districts.value = DISTRICT_FALLBACK }
}

function onCityChange() { loadDistricts() }

async function refresh() {
  refreshing.value = true
  try { await Promise.all([loadCities(), loadDistricts()]) }
  finally { refreshing.value = false; updatedAt.value = new Date().toLocaleString('zh-CN', { hour12: false }) }
}

onMounted(() => { loadCities(); loadDistricts() })
watch(() => city.value, loadDistricts)
</script>

<style scoped>
.app { max-width: 1320px; margin: 0 auto; padding: 0 24px 36px; }
.topbar { position: sticky; top: 0; z-index: 20; display: flex; align-items: center; gap: 18px;
  padding: 14px 18px; margin: 14px 0 24px; border-radius: 16px;
  background: rgba(7,11,22,.82); backdrop-filter: blur(16px);
  border: 1px solid var(--panel-border); border-bottom: 1px solid rgba(148,163,184,.18);
  box-shadow: 0 12px 30px -16px rgba(0,0,0,.7); }
.brand { display: flex; align-items: center; gap: 12px; }
.brand__logo { width: 42px; height: 42px; border-radius: 12px; background: var(--grad); display: grid; place-items: center;
  box-shadow: 0 10px 24px -8px rgba(56,189,248,.65); flex: 0 0 auto; }
.brand__logo :deep(svg) { width: 24px; height: 24px; color: #fff; }
.brand__title { margin: 0; font-size: 17px; font-weight: 750; letter-spacing: .3px; color: var(--text-0); }
.brand__sub { margin: 2px 0 0; font-size: 11px; color: var(--text-2); letter-spacing: .3px; }

.nav { display: flex; gap: 4px; margin-left: auto; }
.nav__btn { position: relative; display: inline-flex; align-items: center; gap: 7px; font-family: inherit; font-size: 14px; font-weight: 600;
  color: var(--text-2); opacity: .72; background: transparent; border: 0; padding: 10px 16px 12px; cursor: pointer;
  transition: color .2s, opacity .2s; }
.nav__btn:hover { color: var(--text-1); opacity: 1; }
.nav__btn.active { color: var(--text-0); opacity: 1; }
.nav__btn.active::after { content: ''; position: absolute; left: 14px; right: 14px; bottom: 4px; height: 2.5px; border-radius: 3px;
  background: var(--grad); box-shadow: 0 0 10px rgba(56,189,248,.65); }
.nav__ico :deep(svg) { width: 16px; height: 16px; }

.citysel { display: flex; align-items: center; gap: 8px; }
.citysel__label { font-size: 11px; color: var(--text-2); letter-spacing: .6px; }
.select-wrap { position: relative; }
.select-wrap select { appearance: none; font-family: inherit; font-size: 13.5px; font-weight: 600; color: var(--text-0);
  background: rgba(11,18,34,.6); border: 1px solid var(--panel-border); padding: 9px 34px 9px 14px;
  border-radius: 10px; cursor: pointer; outline: none; min-width: 92px; transition: border-color .2s, box-shadow .2s; }
.select-wrap select:hover, .select-wrap select:focus { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(56,189,248,.15); }
.select-wrap::after { content: ''; position: absolute; right: 13px; top: 50%; width: 7px; height: 7px;
  border-right: 2px solid var(--text-2); border-bottom: 2px solid var(--text-2);
  transform: translateY(-65%) rotate(45deg); pointer-events: none; }
.refresh { width: 38px; height: 38px; flex: 0 0 auto; border-radius: 10px; border: 1px solid var(--panel-border);
  background: rgba(148,163,184,.08); color: var(--text-1); cursor: pointer; display: grid; place-items: center;
  transition: all .2s; }
.refresh:hover { border-color: var(--accent); color: var(--accent); }
.refresh :deep(svg) { width: 17px; height: 17px; }
.refresh.spinning :deep(svg) { animation: spin .8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.stage { min-height: 60vh; }
.foot { margin-top: 26px; text-align: center; font-size: 12px; color: var(--text-2); letter-spacing: .3px; }

.fade-enter-active, .fade-leave-active { transition: opacity .28s ease, transform .28s ease; }
.fade-enter-from { opacity: 0; transform: translateY(10px); }
.fade-leave-to { opacity: 0; transform: translateY(-10px); }

@media (max-width: 860px) {
  .topbar { flex-wrap: wrap; gap: 12px; }
  .nav { margin-left: 0; order: 3; width: 100%; justify-content: space-between; }
  .citysel { margin-left: auto; }
}
</style>

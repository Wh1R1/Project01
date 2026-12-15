<template>
  <div class="view-pad region">
    <div class="sec-head">
      <h3 class="sec-title"><span v-html="ICONS.pin"></span> 区域分布分析</h3>
      <p class="sec-sub">按行政区查看均价、热门小区与面积结构</p>
    </div>

    <div class="region-top">
      <RegionAvgChart :city="city" />
    </div>

    <div class="filter-bar">
      <div class="select">
        <select v-model="district">
          <option value="">全市（全部行政区）</option>
          <option v-for="d in districts" :key="d" :value="d">{{ d }}</option>
        </select>
      </div>
      <span class="filter-hint">当前筛选：<b>{{ district || '全市' }}</b></span>
    </div>

    <section class="rg-grid">
      <CommunityRank :city="city" :district="district || null" />
      <AreaRose :city="city" :district="district || null" />
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { api } from '../api.js'
import { ICONS } from '../icons.js'
import RegionAvgChart from '../components/RegionAvgChart.vue'
import CommunityRank from '../components/CommunityRank.vue'
import AreaRose from '../components/AreaRose.vue'

const props = defineProps({ city: String })
const districts = ref([])
const district = ref('')

async function loadDistricts() {
  try {
    const regions = await api.regionAvgPrice(props.city)
    districts.value = (regions || []).map(r => r.district).filter(Boolean)
  } catch (e) { console.error(e); districts.value = [] }
}
onMounted(loadDistricts)
watch(() => props.city, () => { district.value = ''; loadDistricts() })
</script>

<style scoped>
.view-pad { padding: 4px 2px 8px; }
.sec-head { margin: 2px 2px 14px; }
.sec-title { margin: 0; font-size: 17px; font-weight: 700; color: var(--text-0);
  display: inline-flex; align-items: center; gap: 8px; }
.sec-title :deep(svg) { width: 18px; height: 18px; color: var(--accent); }
.sec-sub { margin: 4px 0 0; font-size: 12.5px; color: var(--text-2); }
.region-top { margin-bottom: 14px; }
.filter-bar { display: flex; align-items: center; gap: 14px; margin: 0 2px 18px; flex-wrap: wrap; }
.select { position: relative; }
.select select { appearance: none; font-family: inherit; font-size: 13.5px; color: var(--text-0);
  background: rgba(148,163,184,.08); border: 1px solid var(--panel-border); padding: 9px 32px 9px 14px;
  border-radius: 10px; cursor: pointer; outline: none; transition: border-color .2s; }
.select select:hover { border-color: var(--panel-border-strong); }
.select::after { content: ''; position: absolute; right: 13px; top: 50%; width: 7px; height: 7px;
  border-right: 2px solid var(--text-2); border-bottom: 2px solid var(--text-2);
  transform: translateY(-65%) rotate(45deg); pointer-events: none; }
.filter-hint { font-size: 13px; color: var(--text-2); }
.filter-hint b { color: var(--text-0); }
.rg-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 980px) { .rg-grid { grid-template-columns: 1fr; } }
</style>

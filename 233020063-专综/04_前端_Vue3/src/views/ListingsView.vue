<template>
  <div class="view-pad listings">
    <FeaturedGallery :city="city" />

    <div class="tbl-head">
      <h3 class="sec-title"><span v-html="ICONS.list"></span> 房源明细列表</h3>
      <p class="sec-sub">支持行政区 / 户型 / 面积筛选与分页浏览真实数据</p>
    </div>
    <HouseTable :city="city" :districts="districts" />
  </div>
</template>

<script setup>
import { ICONS } from '../icons.js'
import FeaturedGallery from '../components/FeaturedGallery.vue'
import HouseTable from '../components/HouseTable.vue'

defineProps({ city: String, districts: { type: Array, default: () => [] } })
</script>

<style scoped>
.view-pad { padding: 4px 2px 8px; }
.listings > .tbl-head { margin: 18px 2px 10px; display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.sec-title { margin: 0; font-size: 17px; font-weight: 700; color: var(--text-0);
  display: inline-flex; align-items: center; gap: 8px; }
.sec-title :deep(svg) { width: 18px; height: 18px; color: var(--accent); }
.sec-sub { margin: 0; font-size: 12.5px; color: var(--text-2); }
</style>

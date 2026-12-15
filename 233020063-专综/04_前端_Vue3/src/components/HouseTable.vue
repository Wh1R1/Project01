<template>
  <PanelCard title="房源明细" subtitle="支持行政区 / 户型 / 面积筛选与分页"
    icon="list" accent="#22d3ee" :loading="loading" :error="error" badge="实时">
    <div class="filters">
      <div class="select">
        <select v-model="district" @change="reload">
          <option value="">全部行政区</option>
          <option v-for="d in districts" :key="d" :value="d">{{ d }}</option>
        </select>
      </div>
      <div class="select">
        <select v-model="layout" @change="reload">
          <option value="">全部户型</option>
          <option v-for="l in layouts" :key="l" :value="l">{{ l }}</option>
        </select>
      </div>
      <div class="select">
        <select v-model="areaRange" @change="reload">
          <option value="">全部面积</option>
          <option value="0,60">&lt;60㎡</option>
          <option value="60,90">60-90㎡</option>
          <option value="90,120">90-120㎡</option>
          <option value="120,1000">&gt;120㎡</option>
        </select>
      </div>
      <span class="total">共 <b>{{ total.toLocaleString() }}</b> 套</span>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-img">图片</th>
            <th>小区</th><th>行政区</th><th>商圈</th><th>户型</th>
            <th>面积(㎡)</th><th>朝向</th><th>楼层</th>
            <th>总价(万)</th><th>单价(元/㎡)</th><th>挂牌日期</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="h in rows" :key="h.id">
            <td class="col-img">
              <a v-if="h.detailUrl" :href="h.detailUrl" target="_blank" rel="noopener" class="thumb-link">
                <img v-if="isRealImage(h.imageUrl)" :src="h.imageUrl" referrerpolicy="no-referrer" loading="lazy" @error="onErr" alt="房源" />
                <span v-else class="thumb-ph" v-html="ICONS.house"></span>
              </a>
              <span v-else-if="isRealImage(h.imageUrl)" class="thumb-link">
                <img :src="h.imageUrl" referrerpolicy="no-referrer" loading="lazy" @error="onErr" alt="房源" />
              </span>
              <span v-else class="thumb-ph" v-html="ICONS.house"></span>
            </td>
            <td>{{ h.community }}</td>
            <td>{{ h.district }}</td>
            <td>{{ h.bizCircle }}</td>
            <td>{{ h.layout }}</td>
            <td>{{ h.area }}</td>
            <td>{{ h.orientation }}</td>
            <td>{{ h.floorLevel }}</td>
            <td class="total-cell">{{ h.totalPrice }}</td>
            <td class="price">{{ h.unitPrice }}</td>
            <td>{{ h.listingDate }}</td>
          </tr>
        </tbody>
      </table>
      <div v-if="!rows.length && !loading" class="empty">暂无符合条件的房源</div>
    </div>
    <div class="pager">
      <button :disabled="page <= 0" @click="prev">‹ 上一页</button>
      <span class="pager__info">第 {{ page + 1 }} 页</span>
      <button :disabled="!hasNext" @click="next">下一页 ›</button>
    </div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { api, isRealImage } from '../api.js'
import { ICONS } from '../icons.js'
import PanelCard from './PanelCard.vue'

const props = defineProps({ city: String, districts: { type: Array, default: () => [] } })
const district = ref('')
const layout = ref('')
const areaRange = ref('')
const rows = ref([])
const page = ref(0)
const size = 12
const total = ref(0)
const hasNext = ref(false)
const loading = ref(true)
const error = ref(false)

const FALLBACK = ['锦江区', '青羊区', '武侯区', '高新区', '成华区', '金牛区', '天府新区', '双流区', '温江区', '郫都区', '龙泉驿区', '新都区', '青白江区']
const districts = props.districts && props.districts.length ? props.districts : FALLBACK
const layouts = ['1室1厅', '2室1厅', '2室2厅', '3室1厅', '3室2厅', '4室2厅', '5室2厅']

function onErr(e) {
  const img = e.target
  img.style.display = 'none'
  const ph = img.parentElement.querySelector('.thumb-ph')
  if (ph) ph.style.display = 'grid'
}

async function reload() {
  loading.value = true
  error.value = false
  try {
    const [minArea, maxArea] = areaRange.value ? areaRange.value.split(',').map(Number) : [null, null]
    const res = await api.houses({
      city: props.city, district: district.value || null, layout: layout.value || null,
      minArea, maxArea, page: page.value, size
    })
    rows.value = res.content
    total.value = res.totalElements
    hasNext.value = !res.last
  } catch (e) { error.value = true; console.error(e) }
  finally { loading.value = false }
}

function prev() { if (page.value > 0) { page.value--; reload() } }
function next() { if (hasNext.value) { page.value++; reload() } }

onMounted(reload)
watch(() => props.city, () => { page.value = 0; reload() })
</script>

<style scoped>
.filters { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin-bottom: 12px; }
.select { position: relative; }
.select select { appearance: none; font-family: inherit; font-size: 13px; color: var(--text-1);
  background: rgba(148,163,184,.08); border: 1px solid var(--panel-border); padding: 8px 30px 8px 12px;
  border-radius: 10px; cursor: pointer; outline: none; transition: border-color .2s, background .2s; }
.select select:hover { border-color: var(--panel-border-strong); }
.select::after { content: ''; position: absolute; right: 12px; top: 50%; width: 7px; height: 7px;
  border-right: 2px solid var(--text-2); border-bottom: 2px solid var(--text-2);
  transform: translateY(-65%) rotate(45deg); pointer-events: none; }
.total { margin-left: auto; color: var(--text-2); font-size: 13px; }
.total b { color: var(--text-0); }
.table-wrap { max-height: 360px; overflow: auto; border-radius: 12px; border: 1px solid var(--panel-border); }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { padding: 11px 12px; text-align: left; white-space: nowrap; }
th.col-img, td.col-img { width: 64px; text-align: center; padding-left: 8px; padding-right: 8px; }
.thumb-link { display: inline-flex; width: 48px; height: 36px; border-radius: 8px; overflow: hidden;
  background: linear-gradient(135deg, #1e293b, #0f172a); vertical-align: middle; }
.thumb-link img { width: 100%; height: 100%; object-fit: cover; display: block; }
.thumb-ph { display: none; place-items: center; width: 48px; height: 36px; border-radius: 8px;
  background: rgba(148,163,184,.1); color: var(--text-2); }
.thumb-ph :deep(svg) { width: 18px; height: 18px; opacity: .6; }
thead th { position: sticky; top: 0; background: rgba(15,23,42,.92); color: var(--text-2);
  font-weight: 600; font-size: 12px; letter-spacing: .4px; border-bottom: 1px solid var(--panel-border); z-index: 1; }
tbody tr { border-bottom: 1px solid rgba(148,163,184,.08); transition: background .15s; }
tbody tr:hover { background: rgba(56,189,248,.06); }
td { color: var(--text-1); }
td.price { color: var(--gold); font-weight: 600; font-variant-numeric: tabular-nums; }
td.total-cell { color: var(--text-0); font-weight: 600; font-variant-numeric: tabular-nums; }
.empty { padding: 40px; text-align: center; color: var(--text-2); font-size: 13px; }
.pager { margin-top: 12px; display: flex; gap: 12px; align-items: center; justify-content: flex-end; }
.pager button { font-family: inherit; font-size: 13px; padding: 7px 16px; border-radius: 10px;
  border: 1px solid var(--panel-border-strong); background: rgba(148,163,184,.06); color: var(--text-1);
  cursor: pointer; transition: all .2s; }
.pager button:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); }
.pager button:disabled { opacity: .35; cursor: not-allowed; }
.pager__info { color: var(--text-2); font-size: 13px; }
</style>

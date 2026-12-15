<template>
  <PanelCard title="热门小区 TOP10" subtitle="按挂牌量排序 · 实拍图直观对比"
    icon="building" accent="#f472b6" :loading="loading" :error="error">
    <div class="rank">
      <div v-if="!rows.length && !loading" class="rank__empty">暂无小区数据</div>
      <div v-for="(r, i) in rows" :key="r.community" class="rank__item" :class="'rank__item--' + (i + 1)">
        <div class="rank__num">{{ i + 1 }}</div>
        <div class="rank__thumb">
          <img
            v-show="showImg(i)"
            :src="r.imageUrl"
            alt=""
            referrerpolicy="no-referrer"
            @load="setImg(i, 'ok')"
            @error="setImg(i, 'err')"
          />
          <div v-show="!showImg(i)" class="rank__thumb--empty">
            <span v-if="imgState[i] === 'loading'" class="rank__thumb--spin"></span>
            <span v-else class="rank__thumb--initial">{{ (r.community || '·').slice(0, 1) }}</span>
          </div>
        </div>
        <div class="rank__info">
          <div class="rank__name">{{ r.community }}</div>
          <div class="rank__meta">
            <span class="rank__district" v-if="r.district">{{ r.district }}</span>
            <span class="rank__cnt">挂牌 {{ r.listingCnt }} 套</span>
          </div>
        </div>
        <div class="rank__price">
          <span class="mono">{{ fmt(r.avgUnitPrice) }}</span>
          <small>元/㎡</small>
        </div>
      </div>
    </div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { api, isRealImage } from '../api.js'
import PanelCard from './PanelCard.vue'

const props = defineProps({ city: String, district: String })
const rows = ref([])
const loading = ref(true)
const error = ref(false)
const imgState = ref({}) // { [index]: 'loading' | 'ok' | 'err' }
const fmt = n => (n == null ? '—' : Number(n).toLocaleString())

const showImg = (i) => {
  const r = rows.value[i]
  return !!(r && isRealImage(r.imageUrl) && imgState.value[i] !== 'err')
}
const setImg = (i, state) => { imgState.value[i] = state }

async function load() {
  loading.value = true
  error.value = false
  imgState.value = {}
  try {
    const data = await api.communityTop10(props.city, props.district || null)
    rows.value = (data || []).sort((a, b) => b.listingCnt - a.listingCnt).slice(0, 10)
    rows.value.forEach((_, i) => {
      imgState.value[i] = isRealImage(rows.value[i].imageUrl) ? 'loading' : 'err'
    })
  } catch (e) { error.value = true; console.error(e) }
  finally { loading.value = false }
}

onMounted(load)
watch(() => [props.city, props.district], load)
</script>

<style scoped>
.rank { max-height: 320px; overflow-y: auto; padding-right: 4px; }
.rank__empty { color: var(--text-2); font-size: 13px; text-align: center; padding: 40px 0; }
.rank__item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 12px; margin-bottom: 8px; border-radius: 12px;
  background: rgba(148, 163, 184, 0.06);
  border: 1px solid rgba(148, 163, 184, 0.10);
  transition: transform .15s, background .15s, box-shadow .15s;
}
.rank__item:hover {
  background: rgba(148, 163, 184, 0.12);
  transform: translateY(-2px);
  box-shadow: 0 8px 20px -10px rgba(0, 0, 0, 0.45);
}
.rank__item--1 { background: linear-gradient(90deg, rgba(251,191,36,.18), rgba(251,191,36,.04)); border-color: rgba(251,191,36,.35); }
.rank__item--2 { background: linear-gradient(90deg, rgba(148,163,184,.16), rgba(148,163,184,.04)); border-color: rgba(148,163,184,.30); }
.rank__item--3 { background: linear-gradient(90deg, rgba(251,146,60,.16), rgba(251,146,60,.04)); border-color: rgba(251,146,60,.30); }

.rank__num {
  width: 24px; height: 24px; border-radius: 50%;
  display: grid; place-items: center;
  font-size: 12px; font-weight: 750; color: var(--text-1);
  background: rgba(148, 163, 184, 0.18); flex: 0 0 auto;
}
.rank__item--1 .rank__num { background: rgba(251,191,36,.85); color: #1a1200; }
.rank__item--2 .rank__num { background: rgba(226,232,240,.85); color: #0f172a; }
.rank__item--3 .rank__num { background: rgba(251,146,60,.85); color: #1a1200; }

.rank__thumb {
  width: 56px; height: 42px; border-radius: 8px; overflow: hidden;
  background: rgba(148, 163, 184, 0.12); flex: 0 0 auto;
  display: grid; place-items: center;
}
.rank__thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.rank__thumb--empty {
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; color: var(--text-2); width: 100%; height: 100%;
}
.rank__thumb--spin {
  width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid rgba(148,163,184,.25);
  border-top-color: rgba(56,189,248,.9);
  animation: spin .8s linear infinite;
}
/* 无实拍图时用小区首字做占位，避免显示站点「加载中」灰图 */
.rank__thumb--initial {
  width: 100%; height: 100%; display: grid; place-items: center;
  font-size: 17px; font-weight: 700; color: #7dd3fc;
  background: linear-gradient(135deg, rgba(56,189,248,.20), rgba(56,189,248,.05));
}
@keyframes spin { to { transform: rotate(360deg); } }

.rank__info { min-width: 0; flex: 1 1 auto; }
.rank__name {
  font-size: 13.5px; font-weight: 650; color: var(--text-0);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.rank__meta {
  display: flex; align-items: center; gap: 8px; margin-top: 4px;
  font-size: 11.5px; color: var(--text-2);
}
.rank__district {
  padding: 1px 6px; border-radius: 4px;
  background: rgba(56, 189, 248, 0.12); color: #7dd3fc;
}
.rank__cnt { color: var(--text-1); }

.rank__price {
  text-align: right; flex: 0 0 auto;
  font-size: 14px; font-weight: 700; color: #f1f5f9;
}
.rank__price small { display: block; font-size: 10px; font-weight: 400; color: var(--text-2); margin-top: 1px; }

.rank::-webkit-scrollbar { width: 5px; }
.rank::-webkit-scrollbar-thumb { background: rgba(148,163,184,.25); border-radius: 3px; }
</style>

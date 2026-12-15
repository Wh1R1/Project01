<template>
  <PanelCard title="房源实拍" subtitle="真实在售房源封面 · 点击查看原页"
    icon="camera" accent="#f59e0b" :loading="loading" :error="error" badge="真实图片">
    <div class="gallery">
      <a v-for="h in rows" :key="h.id" class="card" :href="h.detailUrl || '#'"
         target="_blank" rel="noopener" @click="h.detailUrl ? null : $event.preventDefault()">
        <div class="card__img">
          <div class="card__ph"><span v-html="ICONS.house"></span></div>
          <img v-if="h.imageUrl" :src="h.imageUrl" referrerpolicy="no-referrer"
               loading="lazy" alt="房源图片" @error="onErr" />
          <!-- 核心卖点徽章：固定图片左上角（基于真实字段派生） -->
          <div class="card__tags">
            <span v-for="b in badges(h)" :key="b" class="tag">{{ b }}</span>
          </div>
          <!-- 总价：放大发光，悬浮图片左下角 -->
          <span class="card__price">{{ fmt(h.totalPrice) }}<i>万</i></span>
        </div>
        <div class="card__body">
          <div class="card__title" :title="h.title || h.community">{{ h.title || h.community }}</div>
          <div class="card__meta">
            <span>{{ h.layout }}</span><span class="dot">·</span>
            <span>{{ fmt(h.area) }}㎡</span><span class="dot">·</span>
            <span class="gold">{{ fmt(h.unitPrice) }}/㎡</span>
          </div>
          <div class="card__loc">{{ h.district }} · {{ h.bizCircle }}</div>
        </div>
      </a>
    </div>
    <div v-if="!rows.length && !loading" class="empty">该城市暂无实拍图房源</div>
  </PanelCard>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { api, isRealImage } from '../api.js'
import { ICONS } from '../icons.js'
import PanelCard from './PanelCard.vue'

const props = defineProps({ city: String })
const rows = ref([])
const loading = ref(true)
const error = ref(false)
const fmt = n => (n == null ? '—' : Number(n).toLocaleString())

// 由真实字段派生卖点徽章（最多 2 个）
function badges(h) {
  const out = []
  const o = (h.orientation || '')
  if (o.includes('南')) out.push('南向')
  const f = (h.floorLevel || '')
  if (f.includes('低')) out.push('低楼层')
  else if (f.includes('中')) out.push('中楼层')
  else if (f.includes('高')) out.push('高楼层')
  if (out.length < 2 && (h.layout || '').includes('室')) out.push(h.layout)
  return out.slice(0, 2)
}

async function reload() {
  loading.value = true; error.value = false
  try {
    // 房天下列表页抓到的多为 loading 占位图，先扩大取样再过滤出真实图片
    const res = await api.houses({ city: props.city, page: 0, size: 200 })
    rows.value = (res.content || []).filter(h => isRealImage(h.imageUrl)).slice(0, 12)
  } catch (e) { error.value = true; console.error(e) }
  finally { loading.value = false }
}
function onErr(e) {
  // 底层占位图始终存在，隐藏加载失败的图片即可露出
  e.target.style.display = 'none'
}
onMounted(reload)
watch(() => props.city, reload)
</script>

<style scoped>
.gallery { display: grid; grid-auto-flow: column; grid-auto-columns: 188px; gap: 14px;
  overflow-x: auto; padding: 4px 2px 10px; scroll-snap-type: x mandatory; }
.gallery::-webkit-scrollbar { height: 8px; }
.gallery::-webkit-scrollbar-thumb { background: rgba(148,163,184,.3); border-radius: 8px; }
.card { scroll-snap-align: start; text-decoration: none; border-radius: 14px; overflow: hidden;
  background: var(--glass-fill); border: 1px solid var(--panel-border);
  transition: transform .24s, border-color .24s, box-shadow .24s; display: flex; flex-direction: column; }
.card:hover { transform: translateY(-6px); border-color: var(--panel-border-strong);
  box-shadow: 0 18px 38px -16px rgba(0,0,0,.75), 0 0 22px -12px rgba(56,189,248,.4); }
.card__img { position: relative; height: 132px; background: linear-gradient(135deg, #1e293b, #0f172a); border-radius: 14px 14px 0 0; }
.card__img img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }
/* 轻微暗角，提升画面质感 */
.card__img::after { content: ''; position: absolute; inset: 0; pointer-events: none; border-radius: inherit;
  box-shadow: inset 0 0 42px 8px rgba(0,0,0,.45); }
.card__ph { display: grid; place-items: center; height: 100%; color: var(--text-2); }
.card__ph :deep(svg) { width: 34px; height: 34px; opacity: .6; }
/* 卖点徽章 */
.card__tags { position: absolute; left: 8px; top: 8px; z-index: 2; display: flex; gap: 5px; flex-wrap: wrap; }
.tag { font-size: 10.5px; font-weight: 600; color: #fff; padding: 2px 7px; border-radius: 999px;
  background: rgba(11,18,34,.55); border: 1px solid rgba(255,255,255,.22); backdrop-filter: blur(4px);
  text-shadow: 0 1px 3px rgba(0,0,0,.5); }
/* 总价前置突出 */
.card__price { position: absolute; left: 10px; bottom: 8px; z-index: 2; font-size: 21px; font-weight: 800;
  color: #fff; letter-spacing: .3px; text-shadow: 0 2px 10px rgba(0,0,0,.7), 0 0 14px rgba(56,189,248,.3); }
.card__price i { font-style: normal; font-size: 11px; margin-left: 2px; opacity: .85; }
.card__body { padding: 9px 11px 11px; display: flex; flex-direction: column; gap: 4px; }
.card__title { font-size: 13px; font-weight: 650; color: var(--text-0); line-height: 1.35;
  display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; min-height: 35px; }
.card__meta { font-size: 11.5px; color: var(--text-2); display: flex; align-items: center; gap: 5px;
  white-space: nowrap; overflow: hidden; }
.card__meta .dot { opacity: .5; }
.card__meta .gold { color: var(--gold); font-weight: 600; }
.card__loc { font-size: 11px; color: var(--text-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.empty { padding: 34px; text-align: center; color: var(--text-2); font-size: 13px; }
</style>

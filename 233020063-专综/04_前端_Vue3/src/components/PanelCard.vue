<template>
  <section class="panel">
    <header class="panel__head">
      <span class="panel__icon" v-html="iconSvg"></span>
      <div class="panel__txt">
        <h3 class="panel__title">{{ title }}</h3>
        <p v-if="subtitle" class="panel__sub">{{ subtitle }}</p>
      </div>
      <span v-if="badge" class="panel__badge">{{ badge }}</span>
    </header>
    <div class="panel__body">
      <slot />
    </div>
    <transition name="fade">
      <div v-if="loading" class="panel__overlay">
        <span class="spinner"></span><span>加载中…</span>
      </div>
    </transition>
    <transition name="fade">
      <div v-if="error" class="panel__overlay panel__overlay--err">
        <span class="err-ico">!</span><span>数据加载失败</span>
      </div>
    </transition>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { ICONS } from '../icons.js'

const props = defineProps({
  title: String,
  subtitle: String,
  icon: String,
  accent: { type: String, default: '#38bdf8' },
  loading: Boolean,
  error: Boolean,
  badge: String
})
const iconSvg = computed(() => ICONS[props.icon] || '')
</script>

<style scoped>
.panel {
  position: relative;
  border-radius: var(--radius);
  padding: 18px 18px 14px;
  overflow: hidden;
  /* 玻璃拟态：低透白填充 + 微弱外发光 */
  background: var(--glass-fill);
  border: 1px solid var(--panel-border);
  box-shadow: var(--glass-glow);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}
.panel::before {
  content: '';
  position: absolute;
  inset: 0 0 auto 0;
  height: 2px;
  background: var(--grad);
  opacity: 0.5;
}
.panel:hover {
  transform: translateY(-3px);
  border-color: var(--panel-border-strong);
  box-shadow: 0 18px 42px -18px rgba(2, 6, 23, 0.85), 0 0 26px -12px rgba(56, 189, 248, 0.3);
}
.panel__head { display: flex; align-items: center; gap: 11px; margin-bottom: 14px; }
/* 模块标题前的图标：去掉底色方块，直接与文字搭配，统一主色 */
.panel__icon { width: 22px; height: 22px; flex: 0 0 auto; display: grid; place-items: center; color: var(--accent); }
.panel__icon :deep(svg) { width: 21px; height: 21px; }
.panel__txt { min-width: 0; }
.panel__title { margin: 0; font-size: 15.5px; font-weight: 650; color: var(--text-0); letter-spacing: 0.2px; }
.panel__sub { margin: 2px 0 0; font-size: 11.5px; color: var(--text-2); }
.panel__badge {
  margin-left: auto; font-size: 11px; color: var(--accent); white-space: nowrap;
  border: 1px solid color-mix(in srgb, var(--accent) 35%, transparent);
  background: color-mix(in srgb, var(--accent) 12%, transparent);
  padding: 2px 9px; border-radius: 999px;
}
.panel__body { position: relative; }
.panel__overlay {
  position: absolute; inset: 0; z-index: 5;
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px;
  background: rgba(11, 18, 34, 0.55); color: var(--text-2); font-size: 13px;
  backdrop-filter: blur(2px);
}
.spinner {
  width: 22px; height: 22px; border-radius: 50%;
  border: 2.5px solid rgba(148, 163, 184, 0.3); border-top-color: var(--accent);
  animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.panel__overlay--err { color: #fca5a5; }
.err-ico {
  width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; font-weight: 700;
  background: rgba(248, 113, 113, 0.15); border: 1px solid rgba(248, 113, 113, 0.4);
}
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>

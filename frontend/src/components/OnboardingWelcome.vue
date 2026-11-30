<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, Clock3, Sparkles, X } from 'lucide-vue-next'
import { api } from '../recipeEditing'
import { INTEREST_GROUPS, filterStartersByInterest } from '../onboarding'

const props = defineProps({
  existingNames: { type: Array, default: () => [] },
})
const emit = defineEmits(['close', 'imported'])

const items = ref([])
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const activeInterest = ref('全部推荐')
const picked = ref([])

const existingSet = computed(() => new Set(props.existingNames))
const visibleItems = computed(() => filterStartersByInterest(items.value, activeInterest.value))

function isExisting(name) {
  return existingSet.value.has(name)
}

function isPicked(name) {
  return picked.value.includes(name)
}

function toggle(name) {
  if (saving.value || isExisting(name)) return
  picked.value = isPicked(name)
    ? picked.value.filter(n => n !== name)
    : [...picked.value, name]
}

async function fetchStarters() {
  loading.value = true
  error.value = ''
  try {
    const data = await api('/starter-recipes')
    items.value = Array.isArray(data?.items) ? data.items : []
  } catch (e) {
    error.value = e.message || '加载推荐菜谱失败'
  } finally {
    loading.value = false
  }
}

async function confirmImport() {
  if (!picked.value.length || saving.value) return
  saving.value = true
  error.value = ''
  try {
    const data = await api('/starter-recipes/import', 'POST', { names: picked.value })
    emit('imported', data)
  } catch (e) {
    error.value = e.message || '导入失败，请稍后重试'
  } finally {
    saving.value = false
  }
}

function handleKeydown(event) {
  if (event.key === 'Escape' && !saving.value) emit('close')
}

onMounted(() => {
  fetchStarters()
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <div class="overlay onboarding-overlay" @click.self="!saving && emit('close')">
    <section class="modal onboarding-modal" role="dialog" aria-modal="true" aria-labelledby="onboarding-title">
      <div class="onboarding-head">
        <div>
          <span class="onboarding-badge"><Sparkles :size="13" /> 新手起步 · 掌勺计划</span>
          <h2 id="onboarding-title">挑几道合胃口的菜，开启你的小厨房</h2>
          <p class="onboarding-sub">新账号默认干干净净，不会强塞演示数据。按兴趣选几道放进食谱库，也可以直接空白开始，之后每到一个新窗口都会有简短讲解。</p>
        </div>
        <button type="button" class="onboarding-close" :disabled="saving" aria-label="关闭新手引导" @click="emit('close')">
          <X :size="18" />
        </button>
      </div>

      <div class="onboarding-interests" role="tablist" aria-label="按兴趣筛选推荐菜谱">
        <button
          v-for="group in INTEREST_GROUPS"
          :key="group"
          type="button"
          :class="{ chosen: activeInterest === group }"
          :aria-pressed="activeInterest === group"
          @click="activeInterest = group"
        >
          {{ group }}
        </button>
      </div>

      <p v-if="error" class="alert" role="alert">{{ error }}</p>

      <div v-if="loading" class="onboarding-loading">正在准备新手推荐菜谱…</div>
      <div v-else class="onboarding-grid">
        <button
          v-for="item in visibleItems"
          :key="item.name"
          type="button"
          class="starter-card"
          :class="{ picked: isPicked(item.name), owned: isExisting(item.name) }"
          :disabled="saving || isExisting(item.name)"
          :aria-pressed="isPicked(item.name)"
          @click="toggle(item.name)"
        >
          <div class="starter-cover">
            <img v-if="item.cover" :src="item.cover" :alt="item.name" loading="lazy" />
            <span v-else class="starter-emoji" aria-hidden="true">{{ item.emoji }}</span>
            <span class="starter-check" :class="{ checked: isPicked(item.name) || isExisting(item.name) }" aria-hidden="true">
              <Check v-if="isPicked(item.name) || isExisting(item.name)" :size="13" />
            </span>
          </div>
          <div class="starter-body">
            <div class="starter-title-row">
              <strong>{{ item.name }}</strong>
              <span v-if="isExisting(item.name)" class="starter-owned-tag">已收藏</span>
            </div>
            <p class="starter-summary">{{ item.summary }}</p>
            <div class="starter-meta">
              <span><Clock3 :size="12" /> {{ item.minutes }} 分钟</span>
              <span v-for="tag in (item.tags || []).slice(0, 2)" :key="tag.name" class="starter-tag">{{ tag.name }}</span>
            </div>
          </div>
        </button>
      </div>

      <div class="onboarding-actions">
        <button type="button" class="secondary" :disabled="saving" @click="emit('close')">
          暂不添加，空白开始
        </button>
        <button type="button" class="primary" :disabled="!picked.length || saving" @click="confirmImport">
          {{ saving ? '正在加入…' : `加入所选（${picked.length} 道）并进入` }}
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.onboarding-overlay {
  align-items: center;
  padding: 16px;
}

.onboarding-modal {
  --onboarding-green: var(--green, #c6613f);
  display: flex;
  flex-direction: column;
  gap: 16px;
  width: min(980px, calc(100vw - 32px));
  max-width: none;
  max-height: calc(100dvh - 32px);
  margin: auto;
  padding: 28px 30px 24px;
  overflow: hidden;
  border-radius: 12px;
  background: var(--paper, #faf9f5);
}

.onboarding-head {
  position: relative;
  padding-right: 42px;
}

.onboarding-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  color: var(--green, #c6613f);
  font-size: 12px;
  font-weight: 650;
}

.onboarding-head h2 {
  margin: 0 0 8px;
  font-size: 25px;
  line-height: 1.35;
}

.onboarding-sub {
  max-width: 820px;
  margin: 0;
  color: var(--muted, #6b665d);
  font-size: 13px;
  line-height: 1.65;
}

.onboarding-close {
  position: absolute;
  top: 0;
  right: 0;
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--border, #e6e2d8);
  border-radius: 50%;
  background: var(--surface, #fff);
  color: var(--muted, #6b665d);
}

.onboarding-interests {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.onboarding-interests button {
  min-height: 34px;
  padding: 6px 13px;
  border: 1px solid var(--border, #e6e2d8);
  border-radius: 999px;
  background: var(--surface, #fff);
  color: var(--muted, #6b665d);
  font-size: 12px;
}

.onboarding-interests button.chosen {
  border-color: var(--green, #c6613f);
  background: var(--green, #c6613f);
  color: #fff;
}

.onboarding-loading {
  display: grid;
  min-height: 180px;
  place-items: center;
  color: var(--muted, #6b665d);
}

.onboarding-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  min-height: 0;
  max-height: min(52dvh, 500px);
  overflow: auto;
  overscroll-behavior: contain;
  padding: 2px;
}

.starter-card {
  display: grid;
  grid-template-columns: minmax(112px, 34%) minmax(0, 1fr);
  align-items: stretch;
  justify-content: stretch;
  gap: 0;
  width: 100%;
  min-width: 0;
  min-height: 132px;
  padding: 0;
  overflow: hidden;
  border: 1px solid var(--border, #e6e2d8);
  border-radius: 8px;
  background: var(--surface, #fff);
  text-align: left;
  transition: border-color .18s ease, background-color .18s ease, box-shadow .18s ease, transform .18s ease;
}

.starter-card:hover:not(:disabled) {
  transform: translateY(-1px);
  border-color: #c9b9a4;
  box-shadow: 0 5px 16px #211d1510;
}

.starter-card.picked {
  border-color: var(--green, #c6613f);
  box-shadow: 0 0 0 1px var(--green, #c6613f);
}

.starter-card.owned {
  background: var(--soft, #f2efe9);
}

.starter-cover {
  position: relative;
  display: grid;
  width: 100%;
  min-width: 0;
  min-height: 132px;
  place-items: center;
  overflow: hidden;
  background: var(--soft, #f2efe9);
}

.starter-cover img {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.starter-emoji {
  font-size: 38px;
}

.starter-check {
  position: absolute;
  top: 8px;
  left: 8px;
  display: grid;
  width: 23px;
  height: 23px;
  place-items: center;
  border: 1px solid #ffffffd9;
  border-radius: 50%;
  background: #19181666;
  color: #fff;
}

.starter-check.checked {
  border-color: var(--green, #c6613f);
  background: var(--green, #c6613f);
}

.starter-body {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 7px;
  min-width: 0;
  padding: 12px 14px;
}

.starter-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  min-width: 0;
}

.starter-title-row strong {
  min-width: 0;
  color: var(--ink, #191816);
  font-size: 15px;
  line-height: 1.45;
  overflow-wrap: anywhere;
}

.starter-owned-tag {
  flex: 0 0 auto;
  padding: 2px 6px;
  border-radius: 4px;
  background: var(--soft, #f2efe9);
  color: var(--muted, #6b665d);
  font-size: 10px;
}

.starter-summary {
  display: -webkit-box;
  min-width: 0;
  margin: 0;
  overflow: hidden;
  color: var(--muted, #6b665d);
  font-size: 12px;
  line-height: 1.55;
  overflow-wrap: anywhere;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.starter-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  color: var(--muted, #6b665d);
  font-size: 10px;
}

.starter-meta > span:first-child {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.starter-tag {
  padding: 3px 6px;
  border-radius: 4px;
  background: var(--soft, #f2efe9);
}

.onboarding-actions {
  display: flex;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 9px;
  padding-top: 14px;
  border-top: 1px solid var(--border, #e6e2d8);
}

.onboarding-actions button {
  min-height: 40px;
}

.onboarding-actions .primary {
  border: 1px solid var(--onboarding-green);
  background: var(--onboarding-green);
  color: #fff;
}

.onboarding-actions .primary:hover:not(:disabled) {
  background: var(--green-hover, #af5233);
}

.onboarding-actions .primary:disabled {
  border-color: #9c6d5d;
  background: #9c6d5d;
  color: #fff;
  opacity: .72;
}

@media (max-width: 700px) {
  .onboarding-modal {
    gap: 13px;
    width: min(560px, calc(100vw - 20px));
    max-height: calc(100dvh - 20px);
    padding: 20px 18px 16px;
  }

  .onboarding-head h2 { font-size: 21px; }
  .onboarding-sub { font-size: 12px; }
  .onboarding-grid {
    grid-template-columns: minmax(0, 1fr);
    max-height: min(48dvh, 420px);
    gap: 9px;
  }
  .starter-card { grid-template-columns: 112px minmax(0, 1fr); min-height: 112px; }
  .starter-cover { min-height: 112px; }
  .starter-body { gap: 5px; padding: 9px 11px; }
  .starter-title-row strong { font-size: 14px; }
  .starter-summary { font-size: 11px; }
  .onboarding-actions { justify-content: stretch; }
  .onboarding-actions button { flex: 1 1 180px; }
}

@media (max-width: 390px) {
  .onboarding-modal { padding: 17px 14px 13px; }
  .onboarding-head { padding-right: 34px; }
  .onboarding-head h2 { font-size: 19px; }
  .starter-card { grid-template-columns: 92px minmax(0, 1fr); }
  .starter-body { padding: 8px; }
  .starter-title-row strong { font-size: 13px; }
  .onboarding-actions button { flex-basis: 100%; }
}
</style>

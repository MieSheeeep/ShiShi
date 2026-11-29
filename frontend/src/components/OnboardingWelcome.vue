<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, Clock3, Sparkles, X } from 'lucide-vue-next'
import { api } from '../recipeEditing'
import { INTEREST_GROUPS, filterStartersByInterest } from '../onboarding'
import CraftLoader from './CraftLoader.vue'
import CraftIllustration from './CraftIllustration.vue'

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
        <CraftIllustration src="/illustrations/empty-kitchen.jpg" size="xs" steam />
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

      <CraftLoader v-if="loading" compact label="正在准备新手推荐菜谱…" />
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

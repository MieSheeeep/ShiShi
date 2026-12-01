<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, Clock3, X } from 'lucide-vue-next'
import { api } from '../recipeEditing'
import { INTEREST_GROUPS } from '../onboarding'
import CraftLoader from './CraftLoader.vue'
import KitchenArtwork from './KitchenArtwork.vue'

const props = defineProps({
  existingNames: { type: Array, default: () => [] },
  initialNickname: { type: String, default: '' },
  mealPlanEnabled: { type: Boolean, default: false },
  menuEnabled: { type: Boolean, default: false },
})
const emit = defineEmits(['close', 'completed', 'imported'])

const steps = [
  { title: '认识你的小厨房', body: '给厨房起个名字，选一个符合你的下厨阶段。' },
  { title: '挑选感兴趣的风味领域', body: '可多选。适合你口味的食谱会优先展示。' },
  { title: '自选起步食谱', body: '收藏几道想做的菜，也可以空白起步。' },
  { title: '初始偏好与开关确认', body: '选好你希望开启的功能。' },
]
const stages = [
  { label: '厨房萌新', icon: '🌱', description: '想学几道容易上手的菜' },
  { label: '周末掌勺', icon: '🍳', description: '空下来就想做顿好饭' },
  { label: '每日主厨', icon: '🧑‍🍳', description: '做饭已经是日常' },
]
const interests = [...INTEREST_GROUPS.slice(1), '下饭菜', '暖胃汤煲']
const extraStarterInterests = new Map([
  ['番茄炒蛋', '下饭菜'],
  ['南瓜小米粥', '暖胃汤煲'],
])
const basics = ['盐', '食用油', '生抽']

const step = ref(0)
const direction = ref('forward')
const title = ref(null)
const panel = ref(null)
const dialog = ref(null)
const nickname = ref(props.initialNickname)
const stage = ref('')
const flavors = ref([])
const picked = ref([])
const guidesEnabled = ref(true)
const stockBasics = ref(false)
const openAiSettings = ref(false)
const mealPlanEnabled = ref(props.mealPlanEnabled)
const menuEnabled = ref(props.menuEnabled)
const items = ref([])
const loading = ref(false)
const loaded = ref(false)
const readError = ref('')
const saveError = ref('')
const saving = ref(false)
let savedNickname = props.initialNickname
let importedCount = 0
const importedRecipes = []
let previousFocus

const existingSet = computed(() => new Set(props.existingNames))
const importedNames = ref([])
const orderedItems = computed(() => items.value.map(item => {
  const tags = new Set((item.tags || []).map(tag => typeof tag === 'string' ? tag : tag.name))
  tags.add(extraStarterInterests.get(item.name))
  return { ...item, matches: flavors.value.filter(flavor => tags.has(flavor)).length }
}).sort((a, b) => b.matches - a.matches))

function toggle(list, value) {
  return list.includes(value) ? list.filter(item => item !== value) : [...list, value]
}

async function fetchStarters() {
  loading.value = true
  readError.value = ''
  try {
    const data = await api('/starter-recipes')
    items.value = data.items || []
    loaded.value = true
  } catch (error) {
    readError.value = error.message || '推荐食谱暂时无法加载'
  } finally {
    loading.value = false
  }
}

function focusStep() {
  if (panel.value) panel.value.scrollTop = 0
  title.value?.focus({ preventScroll: true })
}

async function go(next) {
  direction.value = next > step.value ? 'forward' : 'backward'
  step.value = next
  saveError.value = ''
  if (next === 2 && !loaded.value && !loading.value) fetchStarters()
  await nextTick()
  focusStep()
}

function isOwned(name) {
  return existingSet.value.has(name) || importedNames.value.includes(name)
}

async function addBasics() {
  const { categories, items: stock } = await api('/fridge')
  const category = categories.find(item => item.name === '调料') || categories[categories.length - 1]
  const activeNames = new Set(stock.filter(item => item.status === 'active').map(item => item.name))
  for (const name of basics) {
    if (activeNames.has(name)) continue
    await api('/fridge/items', 'POST', {
      name, kind: '调料', category_id: category.id, location: '常温',
    })
  }
}

async function finish() {
  if (saving.value) return
  saving.value = true
  saveError.value = ''
  try {
    const name = nickname.value.trim()
    if (name && name !== savedNickname) {
      const data = await api('/profile/nickname', 'PUT', { nickname: name })
      savedNickname = data.nickname
    }
    const names = picked.value.filter(name => !isOwned(name))
    if (names.length) {
      const data = await api('/starter-recipes/import', 'POST', { names })
      importedCount += data.count
      importedRecipes.push(...(data.imported || []))
      importedNames.value.push(...names)
      picked.value = picked.value.filter(name => !names.includes(name))
    }
    if (stockBasics.value) await addBasics()
    emit('completed', {
      importedCount, guidesMuted: !guidesEnabled.value, openAiSettings: openAiSettings.value, nickname: savedNickname,
      mealPlanEnabled: mealPlanEnabled.value,
      menuEnabled: menuEnabled.value,
    })
    // Preserve the original starter import response for legacy listeners.
    emit('imported', { imported: importedRecipes, count: importedCount })
  } catch (error) {
    saveError.value = error.message || '保存失败，请重试'
  } finally {
    saving.value = false
  }
}

function close() {
  if (saving.value) return
  if (importedCount) emit('imported', { imported: importedRecipes, count: importedCount })
  else emit('close')
}

function handleKeydown(event) {
  if (event.key === 'Escape') {
    event.preventDefault()
    close()
  }
  if (event.key !== 'Tab') return
  const controls = [...dialog.value.querySelectorAll('button:not(:disabled), input:not(:disabled)')]
  const first = controls[0]
  const last = controls.at(-1)
  if (!first) {
    event.preventDefault()
    return
  }
  const active = document.activeElement
  if (event.shiftKey ? active === first || !controls.includes(active) : active === last) {
    event.preventDefault()
    const next = event.shiftKey ? last : first
    next.focus()
  }
}

onMounted(() => {
  previousFocus = document.activeElement
  focusStep()
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleKeydown)
  if (previousFocus?.isConnected) previousFocus.focus({ preventScroll: true })
})
</script>

<template>
  <div class="overlay onboarding-overlay" @click.self="close">
    <section ref="dialog" class="modal onboarding-modal" role="dialog" aria-modal="true" aria-labelledby="onboarding-title">
      <header class="wizard-header">
        <div class="wizard-progress" role="progressbar" aria-label="注册向导进度" :aria-valuenow="step + 1" aria-valuemin="1" aria-valuemax="4">
          <span v-for="index in 4" :key="index" :class="{ filled: index <= step + 1 }"></span>
        </div>
        <span class="wizard-count" aria-hidden="true">{{ step + 1 }}/4</span>
        <button type="button" class="onboarding-close" :disabled="saving" aria-label="关闭注册向导" @click="close">
          <X :size="18" />
        </button>
      </header>

      <div ref="panel" class="wizard-scroll">
        <div class="wizard-intro">
          <div>
            <h2 id="onboarding-title" ref="title" tabindex="-1">{{ steps[step].title }}</h2>
            <p class="wizard-description">{{ steps[step].body }}</p>
          </div>
          <KitchenArtwork class="wizard-art" scene="kitchen" state="invite" />
        </div>
        <Transition :name="direction">
          <div :key="step" class="wizard-step">
            <template v-if="step === 0">
              <label class="wizard-field">
                <strong>厨房昵称 <small>可选</small></strong>
                <input v-model="nickname" maxlength="24" placeholder="例如：小满的厨房" />
              </label>
              <div class="wizard-stages" role="group" aria-label="下厨阶段">
                <button v-for="option in stages" :key="option.label" type="button" :aria-pressed="stage === option.label"
                  class="stage-card" @click="stage = option.label">
                  <span aria-hidden="true">{{ option.icon }}</span>
                  <strong>{{ option.label }}</strong>
                  <small>{{ option.description }}</small>
                </button>
              </div>
            </template>

            <div v-else-if="step === 1" class="onboarding-interests wizard-interests" role="group" aria-label="风味兴趣">
              <button v-for="interest in interests" :key="interest" type="button" :aria-pressed="flavors.includes(interest)"
                @click="flavors = toggle(flavors, interest)">
                <Check v-if="flavors.includes(interest)" :size="15" /> {{ interest }}
              </button>
            </div>

            <template v-else-if="step === 2">
              <CraftLoader v-if="loading" compact label="正在准备推荐食谱…" />
              <div v-else-if="readError">
                <p class="alert" role="alert">{{ readError }}</p>
                <button type="button" class="secondary" @click="fetchStarters">重新加载</button>
              </div>
              <div v-else class="onboarding-grid">
                <button v-for="item in orderedItems" :key="item.name" type="button" class="starter-card"
                  :class="{ picked: picked.includes(item.name), owned: isOwned(item.name) }"
                  :disabled="isOwned(item.name)" :aria-pressed="picked.includes(item.name)" @click="picked = toggle(picked, item.name)">
                  <div class="starter-cover">
                    <img v-if="item.cover" :src="item.cover" alt="" loading="lazy" />
                    <span v-else class="starter-emoji" aria-hidden="true">{{ item.emoji }}</span>
                    <span class="starter-check" :class="{ checked: picked.includes(item.name) || isOwned(item.name) }" aria-hidden="true">
                      <Check v-if="picked.includes(item.name) || isOwned(item.name)" :size="13" />
                    </span>
                  </div>
                  <div class="starter-body">
                    <div class="starter-title-row">
                      <strong>{{ item.name }}</strong>
                      <span v-if="isOwned(item.name)" class="starter-owned-tag">已收藏</span>
                    </div>
                    <p class="starter-summary">{{ item.summary }}</p>
                    <div class="starter-meta">
                      <span><Clock3 :size="12" /> {{ item.minutes }} 分钟</span>
                      <span v-if="item.matches" class="starter-tag flavor-match">符合你的兴趣</span>
                    </div>
                  </div>
                </button>
                <p v-if="!orderedItems.length">暂无推荐食谱，可以继续空白起步。</p>
              </div>
            </template>

            <div v-else class="wizard-options">
              <label><span>开启每周饮食计划<small>按天安排三餐，默认关闭。以后也可在设置里开启。</small></span><input v-model="mealPlanEnabled" type="checkbox" role="switch" :disabled="saving" /></label>
              <label><span>开启菜单与采购<small>显示独立导航入口，默认关闭。首页多选也可直接进入采购。</small></span><input v-model="menuEnabled" type="checkbox" role="switch" :disabled="saving" /></label>
              <label><span>每到新页面开启交互式高亮引导</span><input v-model="guidesEnabled" type="checkbox" role="switch" :disabled="saving" /></label>
              <label><span>为冰箱一键备好基础调料<small>盐、食用油、生抽</small></span><input v-model="stockBasics" type="checkbox" role="switch" :disabled="saving" /></label>
              <label><span>稍后前往设置配置 AI 食谱助手</span><input v-model="openAiSettings" type="checkbox" role="switch" :disabled="saving" /></label>
            </div>
          </div>
        </Transition>
      </div>

      <p v-if="saveError" class="alert" role="alert">{{ saveError }}</p>
      <footer class="onboarding-actions wizard-actions">
        <button v-if="step > 0" type="button" class="secondary" :disabled="saving" @click="go(step - 1)">上一步</button>
        <button type="button" class="text-button wizard-skip" :disabled="saving" @click="close">跳过全部</button>
        <button v-if="step < 3" type="button" class="primary" @click="go(step + 1)">下一步</button>
        <button v-else type="button" class="primary" :disabled="saving" @click="finish">
          {{ saving ? '正在保存…' : '开启我的掌勺计划' }}
        </button>
      </footer>
    </section>
  </div>
</template>

<style scoped>
.wizard-header { display: flex; align-items: center; gap: 12px; }
.wizard-header .onboarding-close { position: static; }
.wizard-progress { flex: 1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
.wizard-progress span { height: 5px; border-radius: 99px; background: var(--soft); transition: background-color 220ms ease; }
.wizard-progress .filled { background: var(--onboarding-green); }
.wizard-count { color: var(--onboarding-green); font-weight: 700; font-variant-numeric: tabular-nums; }
.wizard-scroll { min-height: 0; overflow: auto; overscroll-behavior: contain; padding: 4px; }
.wizard-scroll h2 { margin: 0; color: var(--onboarding-green); font-size: clamp(1.45rem, 4vw, 2rem); }
.wizard-scroll h2:focus { outline: none; }
.wizard-intro { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 20px; }
.wizard-description { margin: 6px 0 0; color: var(--muted); }
.wizard-art { flex: none; width: clamp(48px, 12vw, 80px); height: auto; }
.wizard-field { display: grid; gap: 7px; margin-bottom: 16px; }
.wizard-field input { width: 100%; min-height: 44px; box-sizing: border-box; padding: 8px 12px; border: 1px solid var(--border); border-radius: 12px; font: inherit; }
.wizard-field small, .stage-card small, .wizard-options small { color: var(--muted); }
.wizard-stages { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.stage-card { display: grid; gap: 5px; text-align: left; padding: 12px; border: 1px solid var(--border); border-radius: 14px; color: var(--ink); background: var(--paper); cursor: pointer; }
.stage-card span { font-size: 1.35rem; }
.stage-card[aria-pressed="true"] { border-color: var(--onboarding-green); background: var(--onboarding-green-light); }
.wizard-interests button { display: inline-flex; align-items: center; gap: 5px; min-height: 44px; padding-inline: 16px; font-weight: 650; }
.wizard-interests button[aria-pressed="true"] { animation: flavor-pop 270ms cubic-bezier(.2, .9, .35, 1.4); }
.flavor-match { color: var(--onboarding-green); background: var(--onboarding-green-light); }
.wizard-options { display: grid; gap: 8px; }
.wizard-options label { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px; border: 1px solid var(--border); border-radius: 14px; cursor: pointer; }
.wizard-options small { display: block; margin-top: 3px; }
.wizard-options input { appearance: none; flex: 0 0 44px; width: 44px; height: 26px; margin: 0; padding: 0; border: 1px solid #66756a; border-radius: 99px; background: #dce3da; cursor: pointer; }
.wizard-options input::before { content: ''; display: block; width: 18px; height: 18px; margin: 3px; border-radius: 50%; background: white; transition: transform 180ms ease; }
.wizard-options input:checked { background: var(--onboarding-green); }
.wizard-options input:checked::before { transform: translateX(18px); }
.wizard-actions { align-items: center; flex-shrink: 0; }
.wizard-actions .wizard-skip { margin-inline-end: auto; min-height: 44px; }
.forward-enter-active, .backward-enter-active { transition: opacity 210ms ease, transform 260ms cubic-bezier(.2,.8,.25,1); }
.forward-enter-from { opacity: 0; transform: translateX(16px); }
.backward-enter-from { opacity: 0; transform: translateX(-16px); }
.forward-leave-active, .backward-leave-active { display: none; }
@keyframes flavor-pop { 45% { transform: scale(1.08); } }
@media (max-width: 560px) {
  .wizard-stages { grid-template-columns: 1fr; }
  .stage-card { grid-template-columns: auto 1fr; align-items: center; }
  .stage-card span { grid-row: span 2; }
  .onboarding-modal .wizard-actions > button { flex: 0 1 auto; min-height: 44px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before { animation: none !important; transition: none !important; }
}
</style>

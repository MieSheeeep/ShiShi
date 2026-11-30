<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { Plus, Search, Refrigerator, Pencil, Check, Trash2, RotateCcw, X, SlidersHorizontal, Sparkles, Flame } from 'lucide-vue-next'
import { api } from '../recipeEditing'
import { UNITS, isCondiment } from '../pantry'
import { inventorySettings } from '../fridgeState'
import KitchenArtwork from './KitchenArtwork.vue'

const props = defineProps({
  accountId: { type: Number, default: null },
  selectionEnabled: { type: Boolean, default: true },
  selected: { type: Array, default: () => [] },
  initialView: { type: String, default: 'fuzzy' },
  recipes: { type: Array, default: () => [] }
})
const emit = defineEmits(['detail', 'select', 'change', 'cook', 'generated', 'open-ai-settings'])

const showInventory = ref(false)

// Fuzzy search state
const rawInput = ref('')
const quickPicks = ['鸡蛋', '番茄', '土豆', '豆腐', '西兰花', '青菜', '鸡胸肉', '五花肉', '挂面', '南瓜', '黄瓜', '大蒜']
const matches = ref([])
const matchBusy = ref(false)
const matchError = ref('')
let matchTimer = null
let matchSeq = 0

// AI state
const aiDishes = ref([])
const aiBusy = ref(false)
const aiError = ref('')
const aiFromCache = ref(false)
const aiNoKey = ref(false)
const aiPreferences = ref([])
const customPreference = ref('')
function loadCustomPreferences() {
  try {
    const rows = JSON.parse(localStorage.getItem('shishi-search-preferences:' + props.accountId) || '[]')
    return Array.isArray(rows) ? [...new Set(rows.filter(value => typeof value === 'string' && value.trim() && value.length <= 40))] : []
  } catch { return [] }
}
const customPreferences = ref(loadCustomPreferences())
watch(customPreferences, rows => {
  try { localStorage.setItem('shishi-search-preferences:' + props.accountId, JSON.stringify(rows)) } catch {}
}, { deep: true })
const preferenceChips = ['15分钟快手', '清淡减脂', '下饭硬菜', '一人食', '不辣']
const generatingName = ref('')

// Fridge inventory state (secondary drawer/view)
const stock = ref({ categories: [], items: [] })
const ready = ref(false)
const busy = ref(false)
const error = ref('')
const query = ref('')
const category = ref('')
const location = ref('')
const status = ref('active')
const stockPage = ref(1)
const PAGE_SIZE = 6
const editing = ref(null)
const managing = ref(false)
const newCategory = ref('')
const renames = ref({})
const deleting = ref('')
const categoryDelete = ref('')

const settings = computed(() => inventorySettings(stock.value.items))
const suggestions = computed(() => [...new Set((props.recipes || []).flatMap(r => r.ingredients.map(i => i.name)))].sort())
const locations = ['冷藏', '冷冻', '常温']
const active = computed(() => stock.value.items.filter(i => i.status === 'active'))
const used = computed(() => stock.value.items.filter(i => i.status === 'used').length)
const rows = computed(() => stock.value.items.filter(i => (!category.value || i.category_id === category.value) && (!location.value || i.location === location.value) && i.status === status.value && (i.name + i.notes).includes(query.value.trim())))
const categoryName = id => stock.value.categories.find(c => c.id === id)?.name || '未分类'
const visibleRows = computed(() => rows.value.slice((stockPage.value - 1) * PAGE_SIZE, stockPage.value * PAGE_SIZE))
const stockPages = computed(() => Math.max(1, Math.ceil(rows.value.length / PAGE_SIZE)))

function parseTokens(text) {
  const cleaned = (text || '')
    .replace(/[，,、；;。\n+]+/g, ' ')
    .replace(/(?:还有|家里有|手边有|冰箱有|一点|一些|适量|几|半|两|一|二|三|四|五|六|七|八|九|十|\d+)\s*(?:个|颗|根|把|块|片|斤|两|克|g|kg|袋|盒|瓶|勺|碗|份|只|条)?/gi, ' ')
  return [...new Set(cleaned.split(/\s+/).map(s => s.trim()).filter(s => s.length >= 1))]
}

const tokens = computed(() => parseTokens(rawInput.value))

function toggleQuick(word) {
  const list = rawInput.value.trim() ? rawInput.value.trim().split(/\s+/) : []
  const idx = list.indexOf(word)
  if (idx >= 0) list.splice(idx, 1)
  else list.push(word)
  rawInput.value = list.join(' ')
}

function togglePreference(chip) {
  const list = [...aiPreferences.value]
  const idx = list.indexOf(chip)
  if (idx >= 0) list.splice(idx, 1)
  else if (list.length < 8) list.push(chip)
  aiPreferences.value = list
}

function addPreference() {
  const value = customPreference.value.trim()
  if (!value || aiPreferences.value.length >= 8) return
  if (!preferenceChips.includes(value) && !customPreferences.value.includes(value)) customPreferences.value.push(value)
  if (!aiPreferences.value.includes(value)) aiPreferences.value.push(value)
  customPreference.value = ''
}

function removePreference(value) {
  customPreferences.value = customPreferences.value.filter(item => item !== value)
  aiPreferences.value = aiPreferences.value.filter(item => item !== value)
}

function fillFromFridge() {
  const names = [...new Set(active.value.map(i => i.name))].slice(0, 10)
  if (!names.length) return
  rawInput.value = names.join(' ')
}

// 后端模糊匹配（归一别名 + 双向子串），带防抖与请求序号，避免旧响应覆盖新结果。
async function fetchMatches() {
  const keys = tokens.value.slice()
  const seq = ++matchSeq
  matchBusy.value = true
  matchError.value = ''
  try {
    const rows = await api('/match', 'POST', {
      ingredients: keys.map(name => ({ name })),
      staples: settings.value.staples,
    })
    if (seq === matchSeq) matches.value = rows
  } catch (e) {
    if (seq === matchSeq) matchError.value = e.message
  } finally {
    if (seq === matchSeq) matchBusy.value = false
  }
}

watch(tokens, () => {
  clearTimeout(matchTimer)
  if (!tokens.value.length) {
    matches.value = []
    matchBusy.value = false
    matchError.value = ''
    return
  }
  matchBusy.value = true
  matchTimer = setTimeout(fetchMatches, 250)
})

function isNoKey(message) {
  return /API Key|还没有配置|没有权限/.test(message || '')
}

async function askAi(refresh = false) {
  if (aiBusy.value) return
  const list = tokens.value.length ? tokens.value.map(name => ({ name, amount: '' })) : settings.value.ingredients
  if (!list.length) {
    aiError.value = '先随手输入一两样食材吧'
    return
  }
  aiBusy.value = true
  aiError.value = ''
  aiNoKey.value = false
  try {
    const data = await api('/ai/suggest', 'POST', {
      ingredients: list,
      staples: settings.value.staples,
      refresh,
      preferences: aiPreferences.value,
    })
    aiDishes.value = data.dishes || []
    aiFromCache.value = !!data.from_cache
  } catch (e) {
    aiError.value = e.message
    aiNoKey.value = isNoKey(e.message)
  } finally {
    aiBusy.value = false
  }
}

// 逐卡生成食谱：本组件自己发请求并管理 loading，避免连点重复提交。
async function generateRecipe(dish) {
  if (generatingName.value) return
  generatingName.value = dish.name
  aiError.value = ''
  try {
    const names = (tokens.value.join('、') || settings.value.ingredients.map(i => i.name).join('、')).slice(0, 120)
    const prompt = `用厨房现有的${names || '食材'}，做一道「${dish.name}」。${dish.reason || ''}`.slice(0, 300)
    emit('generated', await api('/imports/generate', 'POST', { prompt }))
  } catch (e) {
    aiError.value = e.message
    if (isNoKey(e.message)) aiNoKey.value = true
  } finally {
    generatingName.value = ''
  }
}

async function load() {
  stock.value = await api('/fridge')
  emit('change', settings.value)
  if (category.value && !stock.value.categories.some(c => c.id === category.value)) category.value = ''
}
onMounted(async () => {
  try { await load(); ready.value = true } catch (e) { error.value = e.message }
})

async function perform(path, method, body) {
  if (busy.value) return false
  busy.value = true; error.value = ''
  try { await api(path, method, body); await load(); deleting.value = ''; categoryDelete.value = ''; return true }
  catch (e) { error.value = e.message; return false }
  finally { busy.value = false }
}
async function edit(item) {
  editing.value = item ? { ...item } : { name: '', amount: '', unit: '', kind: '食材', category_id: category.value || stock.value.categories.find(c => c.name === '其他')?.id || stock.value.categories[0]?.id, location: location.value || '冷藏', status: 'active', notes: '' }
  error.value = ''; await nextTick(); document.querySelector('#fridge-food-name')?.focus()
}
function classify() {
  if (!editing.value.id && isCondiment(editing.value.name)) {
    editing.value.kind = '调料'; editing.value.location = '常温'
    editing.value.category_id = stock.value.categories.find(c => c.name === '调料')?.id || editing.value.category_id
  }
}
async function save() {
  const item = editing.value
  if (await perform('/fridge/items' + (item.id ? '/' + item.id : ''), item.id ? 'PUT' : 'POST', item)) {
    editing.value = null
    if (!item.id) stockPage.value = 1
  }
}
async function addCategory() {
  if (await perform('/fridge/categories', 'POST', { name: newCategory.value.trim() })) newCategory.value = ''
}

watch([query, category, location, status], () => { stockPage.value = 1 })
watch(stockPages, n => { stockPage.value = Math.min(stockPage.value, n) })
const dialogOpen = computed(() => !!editing.value || !!managing.value)
let priorFocus, priorOverflow
function closeDialog() { if (!busy.value) { editing.value = null; managing.value = false; error.value = '' } }
function dialogKeys(event) {
  if (!dialogOpen.value) return
  if (event.key === 'Escape') { event.preventDefault(); closeDialog() }
}
watch(dialogOpen, async open => {
  if (open) { priorFocus = document.activeElement; priorOverflow = document.body.style.overflow; document.body.style.overflow = 'hidden'; await nextTick(); document.querySelector('.fridge-dialog input')?.focus() }
  else { document.body.style.overflow = priorOverflow ?? ''; await nextTick(); if (priorFocus?.isConnected) priorFocus.focus() }
})
onMounted(() => document.addEventListener('keydown', dialogKeys))
onBeforeUnmount(() => { clearTimeout(matchTimer); document.removeEventListener('keydown', dialogKeys); if (dialogOpen.value) document.body.style.overflow = priorOverflow ?? '' })
</script>

<template>
  <section class="kj kj-search-page">
    <header class="kj-compact-head">
      <h1>{{ showInventory ? '常备食材' : '按食材搜菜' }}<span class="title-dot">。</span></h1>
      <div class="kj-head-actions" data-tour="fridge-add">
        <button v-if="showInventory" class="kj-primary" :disabled="!ready || busy" @click="edit()"><Plus :size="15" />添加</button>
        <button class="kj-soft-btn" data-tour="fridge-tabs" @click="showInventory = !showInventory">
          <Refrigerator :size="15" /> {{ showInventory ? '返回搜菜' : `常备食材${active.length ? ' (' + active.length + ')' : ''}` }}
        </button>
      </div>
    </header>

    <p v-if="error && !dialogOpen" class="kj-error" role="alert">{{ error }}</p>

    <!-- Primary: Low-friction Fuzzy Ingredient Search + AI -->
    <template v-if="!showInventory">
      <div class="kj-card kj-fuzzy-box">
        <label class="kj-fuzzy-input">
          <Search :size="18" />
          <input
            v-model="rawInput"
            placeholder="手边有什么？随便打，如：鸡蛋 半颗白菜 挂面"
            aria-label="输入手边食材"
            @keydown.enter.prevent="askAi()"
          />
          <button v-if="rawInput" type="button" class="kj-clear-btn" aria-label="清空" @click="rawInput = ''; aiDishes = []"><X :size="15" /></button>
        </label>

        <div class="kj-chip-strip" data-tour="fridge-quick" role="group" aria-label="常见食材快选">
          <button v-if="active.length" type="button" class="kj-chip-btn is-accent" @click="fillFromFridge">
            带入冰箱 ({{ active.length }})
          </button>
          <button
            v-for="word in quickPicks"
            :key="word"
            type="button"
            :class="['kj-chip-btn', { 'is-active': tokens.includes(word) }]"
            @click="toggleQuick(word)"
          >
            {{ word }}
          </button>
        </div>

        <div class="rs-pref-row" role="group" aria-label="口味与场景偏好">
          <span class="rs-pref-label">口味/场景</span>
          <button
            v-for="chip in preferenceChips"
            :key="chip"
            type="button"
            :class="['rs-pref-chip', { 'is-on': aiPreferences.includes(chip) }]"
            :aria-pressed="aiPreferences.includes(chip)"
            :disabled="aiPreferences.length >= 8 && !aiPreferences.includes(chip)"
            @click="togglePreference(chip)"
          >
            {{ chip }}
          </button>
          <span v-for="chip in customPreferences" :key="chip" class="rs-custom-chip">
            <button type="button" :aria-pressed="aiPreferences.includes(chip)"
            :disabled="aiPreferences.length >= 8 && !aiPreferences.includes(chip)" :class="['rs-pref-chip', { 'is-on': aiPreferences.includes(chip) }]" @click="togglePreference(chip)">{{ chip }}</button>
            <button type="button" :aria-label="'删除偏好' + chip" @click="removePreference(chip)"><X :size="12" /></button>
          </span>
        </div>
        <form class="rs-custom-preference" @submit.prevent="addPreference">
          <input v-model="customPreference" maxlength="40" aria-label="自定义口味或场景" placeholder="例如：少油、带饭、两人晚餐" />
          <button class="kj-soft-btn" :disabled="!customPreference.trim() || aiPreferences.length >= 8"><Plus :size="14" />添加偏好</button>
          <small>已选 {{ aiPreferences.length }}/8</small>
        </form>

        <div class="kj-fuzzy-bar">
          <span class="kj-muted" v-if="tokens.length">已识别：{{ tokens.join('、') }}</span>
          <span class="kj-muted" v-else>点上面标签或直接打字，不用填克数</span>
          <button class="kj-primary" data-tour="fridge-ai" :disabled="aiBusy || (!tokens.length && !active.length)" @click="askAi()">
            <Sparkles :size="15" /> {{ aiBusy ? 'AI 正在想…' : 'AI 灵感推荐' }}
          </button>
        </div>
      </div>

      <!-- 无 AI Key 引导 -->
      <div v-if="aiNoKey && !aiBusy" class="rs-key-hint" role="alert">
        <span>还没有配置 AI 接口，「AI 灵感推荐」暂时不可用。</span>
        <button type="button" class="kj-primary" @click="emit('open-ai-settings')">去配置 AI Key</button>
      </div>

      <p v-if="aiError && !aiNoKey" class="kj-error" role="alert">{{ aiError }}</p>

      <!-- AI 思考骨架屏 -->
      <section v-if="aiBusy && !aiDishes.length" class="kj-fuzzy-section" aria-busy="true">
        <div class="kj-sub-head"><h2>AI 灵感推荐</h2></div>
        <div class="kj-ai-list">
          <div v-for="n in 3" :key="n" class="kj-card rs-skeleton">
            <span class="rs-skeleton-bar w40"></span>
            <span class="rs-skeleton-bar w90"></span>
          </div>
        </div>
      </section>

      <!-- AI Suggestions -->
      <section v-if="aiDishes.length" class="kj-fuzzy-section">
        <div class="kj-sub-head">
          <h2>AI 灵感推荐 <small :class="['rs-cache-hint', { live: !aiFromCache }]">{{ aiFromCache ? '已秒出 · 来自缓存' : 'AI 刚刚生成' }}</small></h2>
          <div class="rs-head-actions">
            <button type="button" class="kj-link" :disabled="aiBusy" @click="askAi(true)">{{ aiBusy ? '换一批中…' : '换一批' }}</button>
            <button type="button" class="kj-link" @click="aiDishes = []">收起</button>
          </div>
        </div>
        <div class="kj-ai-list">
          <article v-for="dish in aiDishes" :key="dish.name" class="kj-card kj-ai-card rs-ai-card">
            <div>
              <h3>{{ dish.name }}</h3>
              <p class="kj-muted">{{ dish.reason }}</p>
            </div>
            <button type="button" class="kj-soft-btn" :disabled="!!generatingName" @click="generateRecipe(dish)">
              <span v-if="generatingName === dish.name" class="rs-spin" aria-hidden="true"></span>
              {{ generatingName === dish.name ? '生成中…' : '生成食谱' }}
            </button>
          </article>
        </div>
      </section>

      <!-- Fuzzy Local Matches -->
      <section class="kj-fuzzy-section">
        <div class="kj-sub-head">
          <h2>菜谱库匹配</h2>
          <span class="kj-muted" v-if="tokens.length">{{ matchBusy ? '匹配中…' : '找到 ' + matches.length + ' 道' }}</span>
        </div>

        <div v-if="!tokens.length" class="kj-empty-quiet">
          <p>随便敲一两样手边食材，马上从你的菜谱库里挑出能做的菜，也可以让 AI 直接出主意。</p>
        </div>

        <p v-else-if="matchError" class="kj-error" role="alert">{{ matchError }}</p>

        <div v-else-if="matches.length" class="kj-match-grid">
          <article
            v-for="(item, i) in matches"
            :key="item.id"
            class="kj-card kj-match-card rs-enter"
            :style="{ animationDelay: (i * 40) + 'ms' }"
          >
            <div class="kj-match-top" @click="emit('detail', item)">
              <img v-if="item.cover" class="kj-match-thumb" :src="item.cover" :alt="item.name" loading="lazy" />
              <span v-else class="kj-match-emoji">{{ item.emoji || '🍲' }}</span>
              <div class="kj-match-info">
                <h3>{{ item.name }}</h3>
                <p class="kj-match-hit">命中：{{ item.matched.join('、') }}</p>
                <small v-if="item.missing.length" class="kj-muted">还差：{{ item.missing.slice(0, 3).join('、') }}{{ item.missing.length > 3 ? '等' : '' }}</small>
                <small v-else class="kj-hit-all">主料齐全，直接开火</small>
              </div>
            </div>
            <div class="kj-match-actions">
              <button type="button" class="kj-primary" @click="emit('cook', item.id)"><Flame :size="14" /> 开始做</button>
              <button v-if="selectionEnabled" type="button" :class="['rs-select-btn', { chosen: selected.includes(item.id) }]" @click="emit('select', item.id)">
                <Check v-if="selected.includes(item.id)" :size="14" /> {{ selected.includes(item.id) ? '已选入' : '选入菜单' }}
              </button>
            </div>
          </article>
        </div>

        <div v-else class="kj-empty-quiet">
          <p>菜谱库里暂时没有匹配「{{ tokens.join('、') }}」的菜，试试点上面的 <b>AI 灵感推荐</b>。</p>
        </div>
      </section>
    </template>

    <!-- Secondary: Full Fridge Inventory -->
    <template v-else>
      <p v-if="!ready" class="kj-muted" role="status">正在读取常备食材…</p>
      <template v-else>
        <div class="fridge-toolbar">
          <div class="fridge-tabs">
            <button :class="{ chosen: status === 'active' }" @click="status = 'active'">在库 {{ active.length }}</button>
            <button :class="{ chosen: status === 'used' }" @click="status = 'used'">已用完 {{ used }}</button>
          </div>
          <button class="text-button" @click="managing = true; error = ''"><SlidersHorizontal :size="15" />管理分类</button>
        </div>
        <div class="fridge-filters">
          <label class="search"><Search :size="16" /><input v-model="query" placeholder="搜索食材" aria-label="搜索冰箱食品" /></label>
          <select v-model="location" aria-label="按存放位置筛选"><option value="">全部位置</option><option v-for="place in locations" :key="place">{{ place }}</option></select>
          <select v-model="category" aria-label="按食材分类筛选"><option value="">全部分类</option><option v-for="item in stock.categories" :key="item.id" :value="item.id">{{ item.name }}</option></select>
        </div>
        <div class="fridge-food-grid">
          <article v-for="item in visibleRows" :key="item.id" class="fridge-food" :class="{ 'food-used': item.status === 'used' }">
            <div class="fridge-food-top"><span>{{ categoryName(item.category_id) }} · {{ item.kind }}</span><span>{{ item.location }}</span></div>
            <h3>{{ item.name }}</h3>
            <p class="fridge-quantity">{{ item.amount || item.unit ? item.amount + item.unit : '数量未填' }}</p>
            <div class="fridge-food-actions">
              <button class="text-button" :disabled="busy" @click="edit(item)"><Pencil :size="13" />编辑</button>
              <button class="text-button" :disabled="busy" @click="perform('/fridge/items/' + item.id, 'PUT', { ...item, status: item.status === 'used' ? 'active' : 'used' })"><RotateCcw v-if="item.status === 'used'" :size="13" /><Check v-else :size="13" />{{ item.status === 'used' ? '恢复' : '用完' }}</button>
              <button class="icon-button danger" :disabled="busy" @click="deleting = deleting === item.id ? '' : item.id"><Trash2 :size="14" /></button>
            </div>
            <div v-if="deleting === item.id" class="fridge-confirm"><span>删除？</span><button :disabled="busy" @click="perform('/fridge/items/' + item.id, 'DELETE')">确定</button><button :disabled="busy" @click="deleting = ''">取消</button></div>
          </article>
        </div>
        <div v-if="!active.length && status === 'active'" class="kj-empty-quiet craft-fridge-empty">
          <KitchenArtwork class="fridge-empty-art" scene="fridge" state="invite" />
          <p>冰箱里还空着，点右上角「添加」，记下你手边的第一样食材吧。</p>
        </div>
        <div v-else-if="!rows.length" class="kj-empty-quiet">
          <p>{{ status === 'used' && !used ? '还没有用完的食材记录。' : '没有符合筛选条件的食材。' }}</p>
        </div>
        <div v-if="stockPages > 1" class="fridge-pagination"><button class="secondary" :disabled="stockPage === 1" @click="stockPage--">上一页</button><span>{{ stockPage }} / {{ stockPages }}</span><button class="secondary" :disabled="stockPage === stockPages" @click="stockPage++">下一页</button></div>
      </template>
    </template>

    <Teleport to="body">
      <div v-if="dialogOpen" class="overlay fridge-dialog-overlay" @click.self="closeDialog">
        <section class="modal fridge-dialog" role="dialog" aria-modal="true" aria-labelledby="fridge-dialog-title">
          <p v-if="error" class="alert" role="alert">{{ error }}</p>
          <form v-if="editing" class="fridge-editor" @submit.prevent="save">
            <div class="fridge-section-title"><h2 id="fridge-dialog-title">{{ editing.id ? '编辑食材' : '添加食材' }}</h2><button type="button" class="text-button" :disabled="busy" @click="closeDialog"><X :size="15" />取消</button></div>
            <div class="fridge-form-grid">
              <label>名称 <span>必填</span><input id="fridge-food-name" v-model="editing.name" required maxlength="100" list="fridge-ingredient-suggestions" placeholder="如：鸡蛋、西兰花" @change="classify" /><datalist id="fridge-ingredient-suggestions"><option v-for="name in suggestions" :key="name" :value="name" /></datalist></label>
              <label>数量<input v-model="editing.amount" maxlength="100" placeholder="可选" /></label>
              <label>单位<select v-model="editing.unit"><option value="">未填</option><option v-if="editing.unit && !UNITS.includes(editing.unit)" :value="editing.unit">{{ editing.unit }}</option><option v-for="unit in UNITS" :key="unit" :value="unit">{{ unit }}</option></select></label>
              <label>用途<select v-model="editing.kind"><option>食材</option><option>调料</option></select></label>
              <label>分类<select v-model="editing.category_id" required><option v-for="c in stock.categories" :key="c.id" :value="c.id">{{ c.name }}</option></select></label>
              <label>位置<select v-model="editing.location"><option v-for="place in locations" :key="place">{{ place }}</option></select></label>
            </div>
            <div class="fridge-form-footer"><button class="primary wide" :disabled="busy">{{ busy ? '保存中…' : '保存' }}<Check :size="16" /></button></div>
          </form>
          <section v-if="managing" class="fridge-categories">
            <div class="fridge-section-title"><h2 id="fridge-dialog-title">食材分类</h2><button type="button" class="text-button" :disabled="busy" @click="closeDialog">关闭</button></div>
            <div class="fridge-category-grid">
              <div v-for="c in stock.categories" :key="c.id" class="fridge-category-row">
                <input :value="renames[c.id] ?? c.name" maxlength="40" @input="renames[c.id] = $event.target.value" />
                <button class="icon-button" :disabled="busy" @click="perform('/fridge/categories/' + c.id, 'PATCH', { name: renames[c.id] ?? c.name })"><Check :size="16" /></button>
                <button class="icon-button danger" :disabled="busy" @click="categoryDelete = categoryDelete === c.id ? '' : c.id"><Trash2 :size="15" /></button>
                <div v-if="categoryDelete === c.id" class="fridge-confirm"><span>删除？</span><button :disabled="busy" @click="perform('/fridge/categories/' + c.id, 'DELETE')">确定</button><button :disabled="busy" @click="categoryDelete = ''">取消</button></div>
              </div>
            </div>
            <form class="fridge-new-category" @submit.prevent="addCategory"><input v-model="newCategory" required maxlength="40" placeholder="新建分类" /><button class="secondary" :disabled="busy || !newCategory.trim()"><Plus :size="15" />新建</button></form>
          </section>
        </section>
      </div>
    </Teleport>
  </section>
</template>

<style>
.kj-search-page .fridge-filters .search { display: flex; flex-direction: row; align-items: center; gap: 8px; padding: 0 12px; height: 44px; }
.kj-search-page .fridge-filters .search input { border: 0; background: transparent; padding: 0; min-width: 0; box-shadow: none; height: 42px; }
.kj-search-page .fridge-filters { align-items: center; }
.kj-search-page .fridge-food h3 { font-size: 20px; color: var(--green); margin: 0; }
.kj-search-page .fridge-food-top { margin-bottom: 10px; }
.kj-search-page .fridge-food { padding: 16px; }
.kj-search-page .fridge-quantity { margin: 8px 0 12px; }
.rs-custom-preference { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.rs-custom-preference input { flex: 1 1 200px; min-width: 0; }
.rs-custom-preference small { color: var(--muted); font-size: 11px; }
.rs-custom-chip { display: inline-flex; align-items: center; gap: 3px; }
.rs-custom-chip > button:last-child { display: grid; place-items: center; width: 28px; height: 32px; color: var(--muted); }
@media (max-width: 650px) {
  .kj-search-page .fridge-filters { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .kj-search-page .fridge-filters .search { grid-column: 1 / -1; min-width: 0; width: auto; }
  .kj-search-page .fridge-filters select { width: 100%; max-width: none; min-width: 0; }
  .kj-search-page .fridge-food { position: relative; padding: 14px; display: grid; grid-template-columns: 1fr auto; gap: 6px 14px; }
  .kj-search-page .fridge-food-top { grid-column: 1 / -1; margin-bottom: 2px; }
  .kj-search-page .fridge-quantity { margin: 0; align-self: center; }
  .kj-search-page .fridge-food-actions, .kj-search-page .fridge-confirm { grid-column: 1 / -1; }
  .kj-search-page .fridge-food-grid { gap: 10px; }
}
.rs-pref-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.rs-pref-label { font-size: 11px; color: var(--muted); letter-spacing: .08em; }
.rs-pref-chip { border: 1px solid var(--border); background: #fff; color: #6b7565; border-radius: 999px; padding: 6px 12px; font-size: 12px; line-height: 1.2; transition: background .15s ease, border-color .15s ease, transform .1s ease; }
.rs-pref-chip:hover { border-color: #9aa88a; }
.rs-pref-chip:active { transform: scale(.96); }
.rs-pref-chip.is-on { background: var(--kj-soft, #eef2e3); border-color: #8fa676; color: #3f5334; font-weight: 600; }
.rs-key-hint { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 16px; margin-bottom: 18px; border: 1px solid #e6cf9e; border-radius: 12px; background: #fbf5e6; font-size: 12px; color: #7a5f2a; }
.rs-key-hint .kj-primary { flex: none; }
.rs-head-actions { display: flex; align-items: center; gap: 12px; }
.rs-cache-hint { font-size: 11px; font-weight: 500; color: #7c8571; margin-left: 6px; }
.rs-cache-hint.live { color: #5e7a4e; }
.rs-ai-card { transition: box-shadow .15s ease; }
.rs-ai-card .kj-soft-btn { flex: none; white-space: nowrap; }
.rs-select-btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; flex: 1; border: 1px solid var(--border); border-radius: 9px; padding: 9px 10px; background: #fff; font-size: 12px; color: #4c5340; transition: background .15s ease, border-color .15s ease, transform .12s ease; }
.rs-select-btn:active { transform: scale(.96); }
.rs-select-btn.chosen { background: var(--kj-soft, #eef2e3); border-color: #8fa676; color: #3f5334; font-weight: 600; animation: rs-pop .28s ease; }
.rs-skeleton { display: grid; gap: 9px; }
.rs-skeleton-bar { display: block; height: 12px; border-radius: 6px; background: linear-gradient(90deg, #eceee5 25%, #f5f6f0 37%, #eceee5 63%); background-size: 400% 100%; animation: rs-shimmer 1.2s ease-in-out infinite; }
.rs-skeleton-bar.w40 { width: 40%; }
.rs-skeleton-bar.w60 { width: 60%; }
.rs-skeleton-bar.w90 { width: 90%; }
.rs-spin { width: 13px; height: 13px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; display: inline-block; animation: rs-rotate .7s linear infinite; }
.rs-enter { animation: rs-rise .26s ease both; }
@keyframes rs-pop { 0% { transform: scale(.92); } 60% { transform: scale(1.04); } 100% { transform: scale(1); } }
@keyframes rs-shimmer { 0% { background-position: 100% 0; } 100% { background-position: 0 0; } }
@keyframes rs-rotate { to { transform: rotate(360deg); } }
@keyframes rs-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
@media (prefers-reduced-motion: reduce) {
  .rs-enter, .rs-select-btn.chosen { animation: none; }
  .rs-skeleton-bar { animation: none; }
  .rs-spin { animation: none; border-right-color: currentColor; }
}
</style>

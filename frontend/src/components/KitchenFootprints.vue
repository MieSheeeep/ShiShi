<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ArrowUpRight, Plus, ChevronLeft, ChevronRight, CalendarDays, BookMarked, History, Search, X } from 'lucide-vue-next'
import { effectiveDishes, recordPhoto, buildCalendarMonth } from '../cookingJournal.js'
import { MEAL_SLOTS, MEAL_LABELS, defaultMealSlot } from '../mealSlots.js'
import { renderMonthlyPoster } from '../monthlyPoster.js'
import { notify } from '../toast'
import CookingRecordDetail from './CookingRecordDetail.vue'
import KeepsakeHero from './KeepsakeHero.vue'
import KeepsakeStillLife from './KeepsakeStillLife.vue'
import KitchenArtwork from './KitchenArtwork.vue'
import { formatStampDate } from '../keepsakeNarrative.js'

const props = defineProps({ journal: { type: Object, required: true }, recipes: { type: Array, default: () => [] } })
const emit = defineEmits(['browse', 'cook', 'manual'])

const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Shanghai' })
const currentYM = today.slice(0, 7)

const mode = ref('calendar')
const activeMonth = ref(currentYM)
const monthRecords = ref([])
const monthLoading = ref(false)
const selectedDate = ref(today)
const detail = ref(null)
const showManual = ref(false)
const manualBusy = ref(false)
const manualRecipe = ref(null)
const manualNote = ref('')
const manualOutcome = ref('success')
const manualPhotos = ref([])
const manualCreated = ref(null)
const recordView = ref('calendar')
const manualDrawer = ref(null)
const manualPicker = ref(null)
const manual = ref('')
const manualDate = ref(today)
const manualSlot = ref(defaultMealSlot())
const pickerOpen = ref(false)
const pickerQuery = ref('')
const compareDish = ref(null)
const posterUrl = ref('')
const posterBusy = ref(false)
const localError = ref('')

const repertoireFilter = ref('all')
const expandedDish = ref('')
const dishHistory = ref({})
const historyLoading = ref('')
let monthGeneration = 0

const calendar = computed(() => buildCalendarMonth(activeMonth.value, monthRecords.value, today))
const selectedDayCell = computed(() => calendar.value.cells.find(c => c.date === selectedDate.value) || null)
const selectedRecords = computed(() => selectedDayCell.value?.records || [])
const dayRecordIndex = ref(0)
const visibleDayRecords = computed(() => selectedRecords.value.slice(dayRecordIndex.value, dayRecordIndex.value + 1))
watch(selectedDate, () => { dayRecordIndex.value = 0 })
watch(() => selectedRecords.value.length, count => { dayRecordIndex.value = Math.min(dayRecordIndex.value, Math.max(0, count - 1)) })
const slotGroups = computed(() => {
  const groups = MEAL_SLOTS.map(slot => ({ ...slot, records: visibleDayRecords.value.filter(r => r.meal_slot === slot.id) }))
  const blank = visibleDayRecords.value.filter(r => !MEAL_LABELS[r.meal_slot])
  if (blank.length) groups.push({ id: '', label: '未标注', records: blank })
  return groups.filter(group => group.records.length)
})
const cookedCells = computed(() => calendar.value.cells.filter(c => c.inMonth && c.records.length).reverse())

const filteredRepertoire = computed(() => {
  const list = props.journal.summary.repertoire || []
  if (repertoireFilter.value === 'all') return list
  return list.filter(d => d.status === repertoireFilter.value)
})

const allPhotos = record => effectiveDishes(record).flatMap(d => d.photos || [])
const monthPhotos = computed(() => monthRecords.value.flatMap(record =>
  effectiveDishes(record).flatMap(dish => (dish.photos || []).map(url => ({ url, name: dish.snapshot.name })))
).filter((photo, index, photos) => photos.findIndex(item => item.url === photo.url) === index))

const pickerList = computed(() => {
  const keyword = pickerQuery.value.trim()
  const list = props.recipes || []
  if (!keyword) return list
  return list.filter(r => (r.name + r.ingredients.map(i => i.name).join('')).includes(keyword))
})

const safely = async fn => {
  localError.value = ''
  try { return await fn() } catch (e) { localError.value = e.message }
}

async function fetchMonth(ym = activeMonth.value) {
  if (props.journal.accountId == null) return
  const gen = ++monthGeneration
  monthLoading.value = true
  try {
    const items = await props.journal.loadMonth(ym)
    if (gen !== monthGeneration) return
    monthRecords.value = items
    const datesWithRecords = items.map(r => r.cooked_on).filter(Boolean).sort()
    if (!selectedDate.value.startsWith(ym) || (!datesWithRecords.includes(selectedDate.value) && datesWithRecords.length)) {
      selectedDate.value = datesWithRecords.at(-1) || (ym === currentYM ? today : `${ym}-01`)
    }
  } catch (e) {
    if (gen === monthGeneration) localError.value = e.message
  } finally {
    if (gen === monthGeneration) monthLoading.value = false
  }
}

watch(() => [props.journal.accountId, activeMonth.value, props.journal.summary.meals], () => {
  fetchMonth(activeMonth.value)
}, { immediate: true })

function shiftMonth(delta) {
  const [y, m] = activeMonth.value.split('-').map(Number)
  const d = new Date(Date.UTC(y, m - 1 + delta, 1))
  activeMonth.value = `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`
}

function goThisMonth() {
  activeMonth.value = currentYM
  selectedDate.value = today
}

async function openManualFor(date = today) {
  manualDate.value = date || today
  manualSlot.value = defaultMealSlot()
  localError.value = ''
  showManual.value = true
  await nextTick()
  document.getElementById('footprint-manual')?.focus()
}

function openPicker() {
  pickerQuery.value = ''
  localError.value = ''
  pickerOpen.value = true
}

const posterName = computed(() => `shishi-${activeMonth.value}.png`)
const compareItems = computed(() => {
  const key = compareDish.value?.dish_key
  const list = key ? dishHistory.value[key] || [] : []
  if (list.length < 2) return []
  const pick = (record, index, label) => ({ label, date: record.cooked_on, dish: dishInRecord(record, key), position: index + 1 })
  return [pick(list[0], 0, '第一次'), pick(list[list.length - 1], list.length - 1, '最近一次')]
})

async function openCompare(dish) {
  if (!dishHistory.value[dish.dish_key]) {
    historyLoading.value = dish.dish_key
    await safely(async () => {
      dishHistory.value = { ...dishHistory.value, [dish.dish_key]: await props.journal.history(dish.dish_key) }
    })
    if (historyLoading.value === dish.dish_key) historyLoading.value = ''
  }
  compareDish.value = dish
}

async function makePoster() {
  if (posterBusy.value) return
  posterBusy.value = true
  await safely(async () => {
    posterUrl.value = await renderMonthlyPoster({
      label: calendar.value.label,
      cookedDays: calendar.value.cookedDays,
      meals: monthRecords.value.length,
      level: props.journal.summary.level,
      records: monthRecords.value
    })
    notify('✓ 本月食光海报已生成')
  })
  posterBusy.value = false
}

let pickerTrigger = null
watch([showManual, pickerOpen], async ([manualOpen, pickerIsOpen]) => {
  await nextTick()
  if (pickerIsOpen && manualPicker.value && !manualPicker.value.open) {
    manualPicker.value.showModal()
    document.querySelector('.kj-picker-search input')?.focus()
  } else if (manualOpen && !pickerIsOpen && manualDrawer.value && !manualDrawer.value.open) {
    manualDrawer.value.showModal()
    document.getElementById('footprint-manual')?.focus()
  }
})
const anyOverlay = computed(() => showManual.value || pickerOpen.value || !!compareDish.value || !!posterUrl.value)
function onKeydown(event) {
  if (event.key === 'Tab' && (showManual.value || pickerOpen.value)) {
    const panel = document.querySelector(pickerOpen.value ? '.kj-picker-modal' : '.kj-manual-dialog')
    const fields = [...(panel?.querySelectorAll('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled)') || [])]
    const first = fields[0], last = fields.at(-1)
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
    return
  }
  if (event.key !== 'Escape') return
  if (posterUrl.value) posterUrl.value = ''
  else if (compareDish.value) compareDish.value = null
  else if (pickerOpen.value) pickerOpen.value = false
  else if (showManual.value) closeManual()
  else return
  event.preventDefault()
}
watch(anyOverlay, open => {
  document.body.style.overflow = open ? 'hidden' : ''
  if (open) pickerTrigger = document.activeElement
  else pickerTrigger?.focus?.()
})
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})

function recordFromRecipe(recipe) {
  manualRecipe.value = recipe
  manual.value = recipe.name
  pickerOpen.value = false
}

function closeManual() {
  if (manualBusy.value || props.journal.uploading) return
  if ((manual.value.trim() || manualNote.value.trim() || manualPhotos.value.length) && !confirm('还没有保存这条补记，确定关闭吗？')) return
  showManual.value = false
}

async function uploadManual(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file || manualBusy.value) return
  await safely(async () => {
    const url = await props.journal.uploadPhoto(file)
    if (url) manualPhotos.value.push(url)
  })
}

async function open(id) {
  const record = await safely(() => props.journal.getRecord(id))
  if (record) detail.value = record
}

async function addManual() {
  if (manualBusy.value || props.journal.uploading || !manual.value.trim()) return
  manualBusy.value = true
  await safely(async () => {
    const selection = manualRecipe.value ? { recipe_ids: [manualRecipe.value.id] } : { manual_name: manual.value.trim() }
    const record = manualCreated.value || await props.journal.start({ ...selection, cooked_on: manualDate.value || today, meal_slot: manualSlot.value })
    if (!record) return
    manualCreated.value = record
    await props.journal.patch({
      note: manualNote.value, cooked_on: manualDate.value || today, meal_slot: manualSlot.value,
      dishes: record.dishes.map(dish => ({ id: dish.id, outcome: manualOutcome.value, photos: manualPhotos.value })),
    }, record.id)
    const completed = await props.journal.complete()
    if (!completed) return
    showManual.value = false
    selectedDate.value = completed.cooked_on
    activeMonth.value = completed.cooked_on.slice(0, 7)
    recordView.value = 'day'
    dayRecordIndex.value = 0
    manual.value = ''
    manualNote.value = ''
    manualOutcome.value = 'success'
    manualPhotos.value = []
    manualRecipe.value = null
    manualCreated.value = null
    notify('已补记这一餐')
    await fetchMonth()
  })
  manualBusy.value = false
}

async function again(dish) {
  await safely(async () => {
    const r = await props.journal.start({ manual_name: '继续练习', dish_key: dish.dish_key })
    if (r) emit('cook')
  })
}

async function toggleEvolution(dish) {
  if (expandedDish.value === dish.dish_key) {
    expandedDish.value = ''
    return
  }
  expandedDish.value = dish.dish_key
  historyLoading.value = dish.dish_key
  await safely(async () => {
    const list = await props.journal.history(dish.dish_key)
    dishHistory.value = { ...dishHistory.value, [dish.dish_key]: list }
  })
  if (historyLoading.value === dish.dish_key) historyLoading.value = ''
}

function dishInRecord(record, dishKey) {
  return effectiveDishes(record).find(d => d.dish_key === dishKey)
}

function formatDayHeading(dateStr) {
  if (!dateStr) return ''
  const [, m, d] = dateStr.split('-').map(Number)
  return `${m} 月 ${d} 日`
}

function onDetailClosed() {
  detail.value = null
  fetchMonth(activeMonth.value)
}
</script>

<template>
  <section class="kj kj-footprints">
    <header class="kj-compact-head">
      <div class="kj-head-left">
        <h1>下厨记录<span class="title-dot">。</span></h1>

        <div class="kj-seg-tabs" data-tour="record-tabs" role="tablist">
          <button :aria-pressed="mode === 'calendar'" @click="mode = 'calendar'">
            <CalendarDays :size="15" /> 食光月历
          </button>
          <button :aria-pressed="mode === 'repertoire'" @click="mode = 'repertoire'">
            <BookMarked :size="15" /> 拿手菜进化史
          </button>
        </div>
      </div>
      <button class="kj-soft-btn" data-tour="record-add" @click="openManualFor(selectedDate)">
        <Plus :size="15" /> 补记
      </button>
    </header>

    <p v-if="localError || journal.error" class="kj-error" role="alert">{{ localError || journal.error }}</p>

    <KeepsakeHero
      :photos="monthLoading ? [] : monthPhotos"
      :meals="journal.summary.meals"
      :dishes="journal.summary.dishes"
      :cooked-days="calendar.cookedDays"
      :month-label="calendar.label"
      :level-title="journal.summary.level.title"
      :stars="journal.summary.level.stars"
      :poster-busy="posterBusy"
      :has-month-records="!monthLoading && calendar.totalMeals > 0"
      @poster="makePoster"
      @cook="journal.draft ? emit('cook') : emit('browse')"
    />

    <div v-if="mode === 'calendar'" class="record-mobile-tabs" role="group" aria-label="记录视图">
      <button :aria-pressed="recordView === 'calendar'" @click="recordView = 'calendar'">食光月历</button>
      <button :aria-pressed="recordView === 'day'" @click="recordView = 'day'">当日记录（{{ selectedRecords.length }}）</button>
    </div>
    <!-- View A: 食光月历 -->
    <div v-if="mode === 'calendar'" class="kj-calendar-layout" :class="'record-view-' + recordView">
      <article class="kj-card kj-calendar-card" data-tour="record-calendar">
        <div class="kj-cal-head">
          <div class="kj-cal-nav">
            <button type="button" class="kj-icon-btn" aria-label="上个月" @click="shiftMonth(-1)"><ChevronLeft :size="17" /></button>
            <h2>{{ calendar.label }}</h2>
            <button type="button" class="kj-icon-btn" aria-label="下个月" @click="shiftMonth(1)"><ChevronRight :size="17" /></button>
          </div>
          <div class="kj-cal-meta">
            <span>开火 <b>{{ calendar.cookedDays }}</b> 天</span>
            <button v-if="activeMonth !== currentYM" type="button" class="kj-link" @click="goThisMonth">本月</button>
          </div>
        </div>

        <div class="kj-cal-weekdays" aria-hidden="true">
          <span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span><span>日</span>
        </div>

        <div :key="activeMonth" class="kj-cal-grid kj-cal-enter" role="grid" :aria-label="calendar.label + '下厨日历'">
          <template v-for="(cell, idx) in calendar.cells" :key="cell.date || 'pad-' + idx">
            <div v-if="!cell.inMonth" class="kj-cal-cell is-pad" aria-hidden="true"></div>
            <button
              v-else
              type="button"
              :class="['kj-cal-cell', { 'has-meal': cell.records.length > 0, 'has-photo': !!cell.photo, 'is-selected': cell.date === selectedDate, 'is-today': cell.isToday }]"
              :aria-pressed="cell.date === selectedDate"
              :aria-label="`${cell.date}，${cell.records.length ? cell.records.length + ' 餐' : '无记录'}`"
              @click="selectedDate = cell.date; recordView = 'day'"
            >
              <img v-if="cell.photo" class="kj-cal-thumb" :src="cell.photo" alt="" loading="lazy" />
              <span class="kj-cal-day">{{ cell.day }}</span>
              <span v-if="cell.records.length" class="kj-cal-dots" aria-hidden="true">
                <i v-for="n in Math.min(cell.records.length, 3)" :key="n"></i>
              </span>
            </button>
          </template>
        </div>

        <div v-if="cookedCells.length" class="kj-cal-quick">
          <button
            v-for="cell in cookedCells"
            :key="cell.date"
            type="button"
            :class="['kj-quick-day', { 'is-active': cell.date === selectedDate }]"
            @click="selectedDate = cell.date; recordView = 'day'"
          >
            {{ cell.day }}日 · {{ effectiveDishes(cell.records[0]).map(d => d.snapshot.name).slice(0, 1).join('') || '一餐' }}
          </button>
        </div>
      </article>

      <aside class="kj-card kj-day-panel">
        <div class="kj-day-head">
          <h3>{{ formatDayHeading(selectedDate) }}</h3>
          <span class="kj-muted" v-if="selectedRecords.length">{{ selectedRecords.length }} 餐</span>
        </div>

        <p v-if="monthLoading" class="kj-muted" role="status">读取中…</p>

        <div v-else-if="selectedRecords.length" class="kj-day-meals">
          <div v-if="selectedRecords.length > 1" class="kj-record-pager" role="group" aria-label="切换当日餐次">
            <button type="button" class="kj-soft-btn" :disabled="dayRecordIndex === 0" @click="dayRecordIndex--">上一餐</button>
            <span role="status">{{ dayRecordIndex + 1 }} / {{ selectedRecords.length }} 餐</span>
            <button type="button" class="kj-soft-btn" :disabled="dayRecordIndex === selectedRecords.length - 1" @click="dayRecordIndex++">下一餐</button>
          </div>
          <section v-for="group in slotGroups" :key="group.id || 'none'" class="kj-slot-group">
            <h4 class="kj-slot-head">{{ group.label }}<span class="kj-muted">{{ group.records.length }} 餐</span></h4>
            <article v-for="record in group.records" :key="record.id" class="kj-card kj-meal-card">
            <img v-if="recordPhoto(record)" class="kj-meal-cover" :src="recordPhoto(record)" :alt="effectiveDishes(record).map(d => d.snapshot.name).join('、') + '成品照'" loading="lazy" />
            <div v-else class="keepsake-meal-illustration"><KeepsakeStillLife /><span>这一餐，记在心里</span></div>
            <div v-if="allPhotos(record).length > 1" class="kj-filmstrip">
              <img v-for="(url, i) in allPhotos(record).slice(1, 5)" :key="url" :src="url" :alt="`过程照${i + 1}`" loading="lazy" />
            </div>
            <div class="kj-meal-body">
              <div class="kj-spread">
                <h4>{{ record.title || effectiveDishes(record).map(d => d.snapshot.name).join('、') }}</h4>
                <div class="keepsake-record-meta">
                  <time v-if="formatStampDate(record.cooked_on)" class="keepsake-date" :datetime="record.cooked_on">{{ formatStampDate(record.cooked_on) }}</time>
                  <span class="kj-muted">#{{ String(record.number).padStart(3, '0') }}</span>
                </div>
              </div>
              <div class="kj-dish-tags">
                <span v-for="dish in record.dishes" :key="dish.id" :class="['kj-dish-chip', 'is-' + dish.outcome]">
                  <span v-if="record.title || record.dishes.length > 1">{{ dish.snapshot.name }}</span>
                  <em>{{ { success: '做成了', practice: '再练', skipped: '没做', pending: '待定' }[dish.outcome] }}</em>
                </span>
              </div>
              <p v-if="record.note || effectiveDishes(record).some(d => d.note)" class="kj-meal-note">
                {{ record.note || effectiveDishes(record).map(d => d.note).filter(Boolean).join(' · ') }}
              </p>
              <button class="kj-soft-btn kj-wide" @click="open(record.id)">
                查看详情与编辑 <ArrowUpRight :size="15" />
              </button>
            </div>
          </article>
          </section>
        </div>

        <div v-else class="kj-card kj-day-empty">
          <KeepsakeStillLife class="keepsake-empty-art" />
          <p class="kj-muted">这一天还没有下厨记录</p>
          <button class="kj-primary" @click="openManualFor(selectedDate)">补记这一天</button>
        </div>
      </aside>
    </div>

    <!-- View C: 拿手菜进化史 -->
    <div v-else class="kj-repertoire-view">
      <div class="kj-chip-strip" role="group" aria-label="按熟练度筛选">
        <button
          v-for="tab in [{ id: 'all', label: '全部' }, { id: 'signature', label: '我的拿手菜' }, { id: 'practice', label: '练习中' }, { id: 'tried', label: '试过' }]"
          :key="tab.id"
          :class="['kj-chip-btn', { 'is-active': repertoireFilter === tab.id }]"
          @click="repertoireFilter = tab.id"
        >
          {{ tab.label }}
        </button>
      </div>

      <div v-if="filteredRepertoire.length" class="kj-repertoire-grid">
        <article v-for="dish in filteredRepertoire" :key="dish.dish_key" class="kj-card kj-dish-card">
          <div class="kj-spread">
            <div>
              <h3>{{ dish.name }}</h3>
              <small class="kj-muted">做过 {{ dish.attempts }} 次 · 做成 {{ dish.successes }} 次 · {{ dish.last_cooked_on }}</small>
            </div>
            <span :class="['kj-status-pill', 'is-' + dish.status]">
              {{ { tried: '试过', practice: '练习中', signature: '拿手菜' }[dish.status] }}
            </span>
          </div>

          <p v-if="dish.last_note" class="kj-quote">{{ dish.last_note }}</p>

          <div class="kj-dish-controls">
            <div class="kj-actions">
              <button @click="toggleEvolution(dish)">
                <History :size="14" /> {{ expandedDish === dish.dish_key ? '收起' : '进化史' }}
              </button>
              <button v-if="dish.attempts >= 2" @click="openCompare(dish)">
                <History :size="14" /> 首末对比
              </button>
              <button class="kj-primary" :disabled="journal.finalizing" @click="again(dish)">再做一次</button>
            </div>
          </div>

          <Transition name="kj-evo">
          <section v-if="expandedDish === dish.dish_key" class="kj-evolution" aria-live="polite">
            <p v-if="historyLoading === dish.dish_key" class="kj-muted">加载中…</p>
            <ol v-else-if="dishHistory[dish.dish_key]?.length" class="kj-evo-list">
              <li v-for="(item, idx) in dishHistory[dish.dish_key]" :key="item.id" class="kj-evo-step">
                <div class="kj-evo-dot"></div>
                <div class="kj-evo-content">
                  <div class="kj-spread">
                    <strong>第 {{ idx + 1 }} 次 · {{ item.cooked_on }}</strong>
                    <span :class="['kj-outcome-chip', 'is-' + (dishInRecord(item, dish.dish_key)?.outcome || 'success')]">
                      {{ dishInRecord(item, dish.dish_key)?.outcome === 'success' ? '做成了' : '再练' }}
                    </span>
                  </div>
                  <p v-if="dishInRecord(item, dish.dish_key)?.note">{{ dishInRecord(item, dish.dish_key).note }}</p>
                  <div v-if="dishInRecord(item, dish.dish_key)?.photos?.length" class="kj-evo-photos">
                    <img v-for="url in dishInRecord(item, dish.dish_key).photos.slice(0, 4)" :key="url" :src="url" :alt="`${dish.name}第${idx + 1}次`" loading="lazy" />
                  </div>
                  <button type="button" class="kj-link" @click="open(item.id)">查看这餐 →</button>
                </div>
              </li>
            </ol>
            <p v-else class="kj-muted">暂无更多历史。</p>
          </section>
          </Transition>
        </article>
      </div>

      <div v-else class="kj-card kj-day-empty">
        <KitchenArtwork v-if="!journal.summary.repertoire.length" class="repertoire-empty-art" scene="journal" state="invite" />
        <BookMarked v-else :size="24" stroke-width="1.5" />
        <p class="kj-muted">{{ journal.summary.repertoire.length ? '该分类下暂无菜品' : '还没有做过的菜，去首页或闯关做第一顿吧' }}</p>
        <button class="kj-primary" @click="emit('browse')">去选一道菜</button>
      </div>
    </div>

    <Teleport to="body">
    <Transition name="kj-overlay">
    <dialog v-if="showManual && !pickerOpen" ref="manualDrawer" class="modal kj kj-manual-dialog" aria-labelledby="manual-record-title" @cancel.prevent="closeManual" @click="event => { if (event.target === manualDrawer) closeManual() }">
    <form @submit.prevent="addManual">
      <fieldset :disabled="manualBusy || journal.finalizing">
      <p v-if="localError || journal.error" class="kj-error" role="alert">{{ localError || journal.error }}</p>
      <div class="kj-spread">
        <h2 id="manual-record-title">补记一餐</h2>
        <button type="button" class="kj-link" aria-label="关闭补记" @click="closeManual"><X :size="18" /></button>
      </div>
      <div class="kj-manual-fields">
        <label>手动输入菜名或从食谱选择<input id="footprint-manual" v-model="manual" :readonly="!!manualRecipe || !!manualCreated" required maxlength="80" placeholder="写下做过的菜名" /></label>

        <button type="button" class="kj-soft-btn kj-manual-pick" :disabled="!!manualCreated" @click="openPicker"><BookMarked :size="15" /> 从食谱选择</button>
      </div>
      <div class="kj-manual-secondary">
        <label>日期<input v-model="manualDate" type="date" required :max="today" /></label>
        <div class="kj-slot-row" role="group" aria-label="这一餐的餐点">
          <span class="kj-slot-label">餐点</span>
          <button
            v-for="slot in MEAL_SLOTS"
            :key="slot.id"
            type="button"
            :class="['kj-slot-chip', { 'is-active': manualSlot === slot.id }]"
            :aria-pressed="manualSlot === slot.id"
            :title="slot.range"
            @click="manualSlot = slot.id"
          >{{ slot.label }}</button>
        </div>
      </div>
      <div class="manual-record-details">
        <label>这次结果<select v-model="manualOutcome"><option value="success">做成了</option><option value="practice">还想再练</option></select></label>
        <label>这一餐的心得<textarea v-model="manualNote" maxlength="1000" placeholder="口味、火候，或今天想记住的一件事" /></label>
        <label class="kj-soft-btn manual-upload">添加成品照<input type="file" accept="image/jpeg,image/png,image/webp" :disabled="!!journal.uploading || manualPhotos.length >= 12" @change="uploadManual" /></label>
        <span v-if="journal.uploading" role="status">照片上传中…</span>
        <div class="manual-photo-strip"><button v-for="url in manualPhotos" :key="url" type="button" aria-label="移除补记照片" @click="manualPhotos = manualPhotos.filter(item => item !== url)"><img :src="url" alt="补记成品照" /></button></div>
      </div>
      </fieldset>
      <footer class="manual-record-footer"><button class="kj-primary kj-wide" :disabled="manualBusy || journal.finalizing || !manual.trim() || !!journal.uploading">{{ manualBusy ? '保存中…' : '保存这一餐' }}</button></footer>
    </form>
    </dialog>
    </Transition>
    </Teleport>

    <Teleport to="body">
    <Transition name="kj-overlay">
    <dialog v-if="pickerOpen" ref="manualPicker" class="modal kj-picker-modal" aria-label="从食谱中选择一道菜补记" @cancel.prevent="pickerOpen = false" @click="event => { if (event.target === manualPicker) pickerOpen = false }">
        <div class="kj-spread">
          <h2>从食谱选择</h2>
          <button type="button" class="kj-icon-btn" aria-label="关闭" @click="pickerOpen = false"><X :size="17" /></button>
        </div>
        <p class="kj-muted">记录日期：{{ manualDate || today }} · 先选餐点，再选中食谱即可开始记录</p>
        <div class="kj-slot-row" role="group" aria-label="这一餐的餐点">
          <span class="kj-slot-label">餐点</span>
          <button
            v-for="slot in MEAL_SLOTS"
            :key="slot.id"
            type="button"
            :class="['kj-slot-chip', { 'is-active': manualSlot === slot.id }]"
            :aria-pressed="manualSlot === slot.id"
            :title="slot.range"
            @click="manualSlot = slot.id"
          >{{ slot.label }}</button>
        </div>
        <div class="kj-picker-search">
          <Search :size="16" />
          <input v-model="pickerQuery" placeholder="搜索菜名或食材" aria-label="搜索食谱" />
        </div>
        <p v-if="localError" class="kj-error" role="alert">{{ localError }}</p>
        <div class="kj-picker-list">
          <button
            v-for="recipe in pickerList"
            :key="recipe.id"
            type="button"
            class="kj-picker-row"
            :disabled="journal.finalizing || manualBusy"
            @click="recordFromRecipe(recipe)"
          >
            <span class="kj-picker-art">
              <img v-if="recipe.cover" :src="recipe.cover" alt="" loading="lazy" />
              <template v-else>{{ recipe.emoji || '🍲' }}</template>
            </span>
            <span class="kj-picker-main">
              <strong>{{ recipe.name }}</strong>
              <small>{{ recipe.ingredients.slice(0, 3).map(i => i.name).join(' · ') || '未填写材料' }}</small>
            </span>
            <ArrowUpRight :size="15" />
          </button>
          <p v-if="!pickerList.length" class="kj-muted">没有匹配的食谱，换个词试试，或返回手写菜名。</p>
        </div>
    </dialog>
    </Transition>

    </Teleport>
    <Transition name="kj-overlay">
    <div v-if="compareDish" class="overlay" @click.self="compareDish = null">
      <section class="modal kj-compare-modal" role="dialog" aria-label="首末对比">
        <div class="kj-spread">
          <h2>{{ compareDish.name }} · 首末对比</h2>
          <button type="button" class="kj-icon-btn" aria-label="关闭" @click="compareDish = null"><X :size="17" /></button>
        </div>
        <div v-if="compareItems.length" class="kj-compare-grid">
          <article v-for="item in compareItems" :key="item.label" class="kj-compare-col">
            <div class="kj-spread"><strong>{{ item.label }}</strong><small>{{ item.date }}</small></div>
            <img v-if="item.dish?.photos?.length" :src="item.dish.photos[0]" :alt="compareDish.name + item.label" loading="lazy" />
            <div v-else class="kj-word-small"><span>{{ compareDish.name }}</span><small>这次没有拍照</small></div>
            <p class="kj-own-note">{{ item.dish?.note || '这次没有留下心得。' }}</p>
          </article>
        </div>
        <p v-else class="kj-muted">这道菜还没有两次可对比的记录。</p>
      </section>
    </div>
    </Transition>

    <Transition name="kj-overlay">
    <div v-if="posterUrl" class="overlay" @click.self="posterUrl = ''">
      <section class="modal kj-poster-modal" role="dialog" aria-label="本月食光海报">
        <div class="kj-spread">
          <h2>本月食光海报</h2>
          <button type="button" class="kj-icon-btn" aria-label="关闭" @click="posterUrl = ''"><X :size="17" /></button>
        </div>
        <img class="kj-poster-img" :src="posterUrl" alt="本月下厨总结海报" />
        <div class="kj-actions">
          <a class="kj-primary kj-poster-save" :href="posterUrl" :download="posterName">保存图片</a>
          <button type="button" @click="posterUrl = ''">关闭</button>
        </div>
      </section>
    </div>
    </Transition>

    <CookingRecordDetail :journal="journal" :record="detail" @close="onDetailClosed" @cook="emit('cook')" />
  </section>
</template>

<style scoped>
.kj-calendar-layout { grid-template-columns: minmax(0, 1fr) minmax(320px, 1fr); gap: 24px; }
.kj-calendar-card { padding: clamp(18px, 2.5vw, 30px); border-radius: 20px; }
.kj-day-panel { background: transparent; border: 0; padding: 0; }
.kj-day-head { padding: 12px 2px 18px; border-bottom: 1px solid #e6ddce; margin-bottom: 18px; }
.kj-meal-card { overflow: hidden; border-radius: 18px; box-shadow: 0 8px 28px #344b3510; }
.kj-meal-cover { height: auto; aspect-ratio: 16 / 10; border-radius: 0; }
.kj-meal-body { padding: 20px; }
.kj-meal-note { padding: 14px 0; color: #665d4c; line-height: 1.8; border-top: 1px solid #eee6d8; }
.keepsake-meal-illustration { position: relative; display: grid; place-items: center; padding: 10px; background: #eee2cb; }
.keepsake-meal-illustration svg { width: 100%; height: 170px; }
.keepsake-meal-illustration span { color: #77654e; font-size: 12px; padding-bottom: 8px; }
.kj-day-empty { padding: 24px; border-radius: 20px; background: #f5eedf; border: 1px dashed #d8c8aa; }
.keepsake-empty-art { width: min(100%, 280px); height: auto; }
@media (max-width: 850px) { .kj-calendar-layout { grid-template-columns: minmax(0, 1fr); } }
</style>

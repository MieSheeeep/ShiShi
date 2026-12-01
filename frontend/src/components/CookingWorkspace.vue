<script setup>
import { computed, ref, watch, nextTick, onBeforeUnmount } from 'vue'
import { Camera, Check, Flame, ArrowRight, Trophy, RotateCcw, Sparkles, Plus, Shuffle, ChevronLeft, ChevronRight, List, Layers, UtensilsCrossed, Lock, Star, BookOpen, X, Clock, Award, ChevronDown, Refrigerator } from 'lucide-vue-next'
import { effectiveDishes, recordPhoto, previousAttempt, buildChapterMap, pickBlindBox, buildCelebration } from '../cookingJournal.js'
import { MEAL_SLOTS } from '../mealSlots.js'
import { buildQuestView, allStages, stageById, stageForDish, starGoalsForDish, noteLength, starPips, rankTiers, rankLine, questAwards, hasAwards, cheerFor, formatElapsed, blindBoxOptions, elapsedSince, movePhotoToCover, parseStepDuration, RANK_RULE, QUEST_STAR_RULES, RANK_TIERS } from '../kitchenQuest.js'
import { api } from '../recipeEditing.js'
import CookingRecordDetail from './CookingRecordDetail.vue'
import KitchenArtwork from './KitchenArtwork.vue'

const props = defineProps({
  mode: { type: String, default: 'quest' },
  journal: { type: Object, required: true },
  recipes: { type: Array, default: () => [] },
  pantryCount: { type: Number, default: 0 }
})
const emit = defineEmits(['browse', 'pantry', 'recorded', 'records', 'start-recipe', 'quest', 'enter-stove', 'open-ai-settings'])

const manual = ref('')
const questScreen = ref('hub')
const questHubTab = ref('continue')
const chapterIndex = ref(0)
const finishing = ref(false)
const cookingStarted = ref(false)
const abandonConfirm = ref(false)
const viewMode = ref('card')
const activeDishIdx = ref(0)
const activeStepIdx = ref(0)
const preparedIngredients = ref(new Map())
const detail = ref(null)
const localError = ref('')
const blindBox = ref(null)
const blindIndex = ref(0)
const briefing = ref(null)
const selectedChoice = ref('')
const customRecipeId = ref('')
const customName = ref('')
const customIngredients = ref('')
const customSteps = ref('')
const assessment = ref(null)
const assessmentError = ref('')
const assessing = ref(false)
const aiAvailable = ref(false)
let assessmentGeneration = 0
const choiceOptions = computed(() => briefing.value?.choices || [])
const chosenDish = computed(() => choiceOptions.value.find(c => c.id === selectedChoice.value) || briefing.value)
watch([selectedChoice, customRecipeId, customName, customIngredients, customSteps], () => {
  assessmentGeneration++
  assessment.value = null
  assessmentError.value = ''
})
async function assessChoice() {
  if (!briefing.value || assessing.value || !aiAvailable.value) return
  const generation = ++assessmentGeneration
  const stageId = briefing.value.id
  assessing.value = true
  assessmentError.value = ''
  try {
    const input = customRecipeId.value ? { recipe_id: Number(customRecipeId.value) } : {
      candidate: { name: customName.value.trim(), ingredients: customIngredients.value.split('\n').map(name => name.trim()).filter(Boolean).map(row => { const [name, ...amount] = row.split('|'); return {name: name.trim(), amount: amount.join('|').trim() || '适量', kind: '食材'} }), steps: customSteps.value.split('\n').map(text => text.trim()).filter(Boolean).map(text => ({text})) }
    }
    const result = await api('/kitchen-quest/assessments', 'POST', {stage_id: stageId, ...input})
    if (generation !== assessmentGeneration || briefing.value?.id !== stageId) return
    assessment.value = result
    if (!result.eligible) assessmentError.value = '难度不足本关要求，可换一道菜重新评估。'
  } catch (error) {
    if (generation === assessmentGeneration) assessmentError.value = error.message
  } finally { assessing.value = false }
}

const showRules = ref(false)
const showCollection = ref(false)
const wasRevenge = ref(false)
const questBefore = ref(null)
const awardResult = ref(null)
const elapsed = ref(0)
const toast = ref('')
const slotFlash = ref('')
const photoBusy = ref('')
const photoFlash = ref('')
const stepFlash = ref('')
const countdown = ref(null)
const heatReady = ref(false)
const artworkCue = ref('')
const artworkCueKey = ref(0)
const sealedRecordId = ref(null)
const stepDir = ref(1)
let timer = null
let toastTimer = null
let slotTimer = null
let photoTimer = null
let stepTimer = null
let countdownTimer = null

const draft = computed(() => props.journal.draft)
const resumableDraft = computed(() => draft.value || props.journal.drafts[0])
const otherDrafts = computed(() => props.journal.drafts.filter(item => item.id !== resumableDraft.value?.id))
const draftDishNames = session => session.dishes.map(dish => dish.snapshot.name).join('、')
const done = computed(() => props.journal.lastCompleted)
const priorNotes = ref({})
let historyGeneration = 0

const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Shanghai' })
const chapterMap = computed(() => buildChapterMap(props.journal.summary, props.recipes))
const questView = computed(() => buildQuestView(props.journal.quest, props.journal.summary, props.recipes))
const questChapters = computed(() => questView.value.chapters)
const visibleQuestChapters = computed(() => questChapters.value.slice(chapterIndex.value, chapterIndex.value + 1))
const questStages = computed(() => allStages(questView.value))
const rank = computed(() => questView.value.rank)
const rankProgress = computed(() => rank.value?.progress || 0)
const totals = computed(() => questView.value.totals)
const nextQuest = computed(() => {
  const entries = questChapters.value.flatMap(chapter =>
    chapter.stages.map(stage => ({ chapter, stage }))
  )
  const unlocked = entries.filter(item => item.stage.unlocked !== false)
  return (
    unlocked.find(item => item.stage.state === 'revenge') ||
    unlocked.find(item => item.stage.state !== 'cleared') ||
    unlocked.find(item => (item.stage.stars || 0) < 3) ||
    unlocked[0] ||
    entries[0] ||
    null
  )
})
const secrets = computed(() => questView.value.secrets)
const easterEggs = computed(() => questView.value.easterEggs)
const blindOptions = computed(() => blindBoxOptions(props.journal.quest))
const activeBlind = computed(() => blindOptions.value.length
  ? blindOptions.value[blindIndex.value % blindOptions.value.length]
  : blindBox.value)
const activeBlindStage = computed(() => {
  const option = activeBlind.value
  if (!option) return null
  return option.stage_id ? stageById(questView.value, option.stage_id) : option
})
const activeDish = computed(() => draft.value?.dishes?.[activeDishIdx.value] || draft.value?.dishes?.[0] || null)
const activeSteps = computed(() => activeDish.value?.snapshot?.steps || [])
const activeIngredients = computed(() => activeDish.value?.snapshot?.ingredients || [])
const activePrepared = computed(() => preparedIngredients.value.get(activeDish.value?.id))
const preparedCount = computed(() => activeIngredients.value.filter(ingredient => activePrepared.value?.has(ingredient.id)).length)
const cookingProgress = computed(() => {
  let total = 0
  let completed = 0
  for (const dish of draft.value?.dishes || []) {
    const steps = dish.snapshot?.steps || []
    const completedIds = new Set(dish.completed_steps)
    total += steps.length
    completed += steps.filter(step => completedIds.has(step.id)).length
  }
  return { completed, percent: total ? Math.floor(completed * 100 / total) : 0 }
})
const cookingPhase = computed(() => {
  if (finishing.value) return 2
  if (cookingStarted.value) return 1
  return 0
})
const cookingPhases = ['① 备料核对', '② 沉浸掌勺', '③ 出锅封存']
const quickNotes = [
  '火候刚好，出锅很香',
  '偏咸，下次少放一点盐',
  '偏淡，下次可以多加生抽',
  '汤汁浓郁很下饭',
  '提前备好料顺手很多',
  '家里人都说好吃'
]
const currentStep = computed(() => activeSteps.value[activeStepIdx.value] || null)
const activeQuestStage = computed(() => stageForDish(questView.value, activeDish.value))
const activeGoals = computed(() => starGoalsForDish(activeDish.value))
const cheer = computed(() => cheerFor(activeStepIdx.value, activeSteps.value.length, activeDish.value?.snapshot?.name || ''))
const awards = computed(() => awardResult.value)
const hasFreshAwards = computed(() => hasAwards(awardResult.value))
const unlockedEggs = computed(() => easterEggs.value.filter(egg => egg.unlocked).length)
const stepDuration = computed(() => parseStepDuration(currentStep.value?.text || ''))
const countdownLabel = computed(() => formatElapsed(countdown.value?.left || 0))
const heatState = computed(() => {
  if (finishing.value || heatReady.value) return 'ready'
  const timer = countdown.value
  if (!timer) return 'idle'
  const warmup = Math.min(4, Math.max(1, Math.floor(timer.total * 0.1)))
  return timer.total - timer.left < warmup ? 'warming' : 'boiling'
})
const displayMealSlot = computed(() => draft.value?.meal_slot || props.journal.mealSlot)
const mealSlotLabel = id => MEAL_SLOTS.find(slot => slot.id === id)?.label || ''

const celebration = computed(() => done.value ? buildCelebration(done.value, props.journal.summary, { wasRevenge: wasRevenge.value }) : null)
const isQuestMeal = computed(() => Boolean(done.value?.dishes?.some(dish => stageForDish(questView.value, dish))))

function announce(text) {
  toast.value = text
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = '' }, 2000)
}

const overlays = computed(() => [briefing.value, showRules.value, showCollection.value, abandonConfirm.value].filter(Boolean))
let lastFocused = null
let bodyOverflow = ''
let overlayLocked = false
function closeOverlay() {
  if (briefing.value) briefing.value = null
  else if (showRules.value) showRules.value = false
  else if (showCollection.value) showCollection.value = false
  else if (abandonConfirm.value) abandonConfirm.value = false
}
function onOverlayKey(event) {
  if (event.key === 'Escape') {
    event.preventDefault()
    closeOverlay()
  }
}
watch(overlays, list => {
  if (list.length && !overlayLocked) {
    overlayLocked = true
    lastFocused = document.activeElement
    bodyOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onOverlayKey)
    nextTick(() => {
      const button = document.querySelector('.kj-modal .kj-modal-close, .kj-confirm-pop .kj-confirm-cancel')
      if (button) button.focus()
    })
  } else if (!list.length && overlayLocked) {
    overlayLocked = false
    document.body.style.overflow = bodyOverflow
    bodyOverflow = ''
    window.removeEventListener('keydown', onOverlayKey)
    if (lastFocused && lastFocused.isConnected) lastFocused.focus()
    lastFocused = null
  }
}, { flush: 'post' })

watch(() => [props.journal.accountId, props.mode === 'stove' ? draft.value?.id : null], async () => {
  const generation = ++historyGeneration
  const account = props.journal.accountId
  const session = draft.value
  priorNotes.value = {}
  activeDishIdx.value = 0
  activeStepIdx.value = 0
  cookingStarted.value = Boolean(session?.dishes.some(dish => dish.completed_steps.length))
  preparedIngredients.value.clear()
  artworkCue.value = ''
  stopCountdown()
  finishing.value = false
  blindIndex.value = 0
  briefing.value = null
  if (props.mode !== 'stove' || !session) return
  await Promise.all(session.dishes.map(async dish => {
    try {
      const records = await props.journal.history(dish.dish_key)
      if (generation !== historyGeneration || account !== props.journal.accountId || session.id !== draft.value?.id) return
      const prior = previousAttempt(records, dish.dish_key, session.id)
      if (prior) priorNotes.value = { ...priorNotes.value, [dish.id]: prior }
    } catch { /* Optional history never prevents cooking. */ }
  }))
}, { immediate: true })

watch(activeDishIdx, () => {
  activeStepIdx.value = 0
  artworkCue.value = ''
})
watch([activeDishIdx, activeStepIdx, finishing], () => { stopCountdown() })
watch(() => props.mode === 'stove' ? draft.value?.id : null, id => {
  clearInterval(timer)
  timer = null
  elapsed.value = id ? elapsedSince(draft.value?.started_at) : 0
  if (id) timer = setInterval(() => { elapsed.value = elapsedSince(draft.value?.started_at) }, 1000)
}, { immediate: true })
onBeforeUnmount(() => {
  historyGeneration++
  clearInterval(timer)
  clearInterval(countdownTimer)
  clearTimeout(toastTimer)
  clearTimeout(slotTimer)
  clearTimeout(photoTimer)
  clearTimeout(stepTimer)
  window.removeEventListener('keydown', onOverlayKey)
  if (overlayLocked) document.body.style.overflow = bodyOverflow
})

const attempt = async action => {
  localError.value = ''
  try { return await action() } catch (e) { localError.value = e.message }
}
async function startSession(input) {
  const session = await attempt(() => props.journal.start(input))
  if (session && props.mode === 'quest') emit('enter-stove')
  return session
}

async function startManual() {
  const name = manual.value.trim()
  if (!name || props.journal.finalizing) return
  if (await startSession({ manual_name: name })) manual.value = ''
}

async function resumeCooking(id) {
  if (draft.value?.id !== id) await attempt(() => props.journal.resume(id))
  if (draft.value?.id === id && props.mode === 'quest') emit('enter-stove')
}

function patch(value) { return attempt(() => props.journal.patch(value)) }
function dishPatch(dish, value) { return patch({ dishes: [{ id: dish.id, ...value }] }) }
function toggleIngredient(dish, ingredientId, checked) {
  if (!preparedIngredients.value.has(dish.id)) preparedIngredients.value.set(dish.id, new Set())
  const prepared = preparedIngredients.value.get(dish.id)
  if (checked && !prepared.has(ingredientId)) {
    prepared.add(ingredientId)
    artworkCue.value = 'drop'
    artworkCueKey.value++
  } else if (!checked) prepared.delete(ingredientId)
}

function appendQuickNote(dish, phrase) {
  const note = draft.value?.dishes.find(item => item.id === dish.id)?.note || ''
  if (note.includes(phrase)) return
  const updated = note && !note.endsWith('\n') ? note + '\n' + phrase : note + phrase
  if (updated.length > 1000) {
    announce('心得最多 1000 字，请精简后再添加')
    return
  }
  return dishPatch(dish, { note: updated })
}
async function toggleStep(dish, id) {
  const wasDone = dish.completed_steps.includes(id)
  const steps = new Set(dish.completed_steps)
  steps.has(id) ? steps.delete(id) : steps.add(id)
  await dishPatch(dish, { completed_steps: [...steps] })
  if (localError.value) return false
  if (!wasDone) {
    stepFlash.value = `${dish.id}:${id}`
    announce('✓ 本步完成')
    clearTimeout(stepTimer)
    stepTimer = setTimeout(() => { stepFlash.value = '' }, 1800)
  }
  return true
}
async function nextStep() {
  if (currentStep.value && activeDish.value && !activeDish.value.completed_steps.includes(currentStep.value.id)) {
    const saved = await toggleStep(activeDish.value, currentStep.value.id)
    if (!saved) return
  }
  if (activeStepIdx.value < activeSteps.value.length - 1) {
    goToStep(activeStepIdx.value + 1)
  } else {
    finishing.value = true
  }
}
function prevStep() {
  if (activeStepIdx.value > 0) goToStep(activeStepIdx.value - 1)
}
function goToStep(index) {
  stepDir.value = index < activeStepIdx.value ? -1 : 1
  activeStepIdx.value = index
}

async function upload(event, dish) {
  const files = [...event.target.files].slice(0, Math.max(0, 12 - dish.photos.length))
  event.target.value = ''
  if (!files.length) return
  photoBusy.value = dish.id
  let saved = 0
  try {
    for (const file of files) {
      if (dish.photos.length >= 12) break
      const url = await attempt(() => props.journal.uploadPhoto(file))
      if (!url) continue
      if (draft.value?.dishes.some(d => d.id === dish.id)) {
        await dishPatch(dish, { photos: [...dish.photos, url] })
        if (!localError.value) saved++
      }
    }
  } finally {
    photoBusy.value = ''
  }
  if (saved) {
    photoFlash.value = dish.id
    announce(`✓ 已拍下 ${saved} 张过程照`)
    clearTimeout(photoTimer)
    photoTimer = setTimeout(() => { photoFlash.value = '' }, 1800)
  }
}

async function setDraftSlot(id) {
  if (!draft.value || draft.value.meal_slot === id) return
  await patch({ meal_slot: id })
  if (!localError.value) {
    slotFlash.value = id
    announce(`✓ 已记为${mealSlotLabel(id)}`)
    clearTimeout(slotTimer)
    slotTimer = setTimeout(() => { slotFlash.value = '' }, 1600)
  }
}

function chooseSlot(id) {
  props.journal.setMealSlot(id)
  slotFlash.value = id
  clearTimeout(slotTimer)
  slotTimer = setTimeout(() => { slotFlash.value = '' }, 1600)
}

async function setCover(dish, url) {
  const photos = movePhotoToCover(dish.photos, url)
  if (photos[0] === dish.photos[0]) return
  const saving = dishPatch(dish, { photos })
  announce('✓ 已设为本餐封面')
  await saving
}

function stopCountdown() {
  clearInterval(countdownTimer)
  countdownTimer = null
  countdown.value = null
  heatReady.value = false
}

function toggleCountdown() {
  if (!currentStep.value || !stepDuration.value) return
  if (countdown.value?.stepId === currentStep.value.id) return stopCountdown()
  stopCountdown()
  artworkCue.value = ''
  countdown.value = { stepId: currentStep.value.id, left: stepDuration.value.seconds, total: stepDuration.value.seconds }
  countdownTimer = setInterval(() => {
    if (!countdown.value) return
    countdown.value.left--
    if (countdown.value.left <= 0) {
      stopCountdown()
      heatReady.value = true
      announce('⏰ 时间到，去看看锅里的火候')
    }
  }, 1000)
}

function finishArtworkCue(event) {
  if (event.target.classList.contains('pot-ingredients')) artworkCue.value = ''
}

async function complete() {
  if (!draft.value) return
  const pendingDishes = draft.value.dishes.filter(d => d.outcome === 'pending')
  if (pendingDishes.length) {
    for (const dish of pendingDishes) {
      dishPatch(dish, { outcome: 'success' })
    }
  }
  if (!effectiveDishes(draft.value).length) {
    localError.value = '至少需要有一道菜选择「做成了」或「还想再练」，才能盖章封存记录。'
    return
  }
  wasRevenge.value = Object.values(priorNotes.value).some(p => p?.dish?.outcome === 'practice')
  questBefore.value = props.journal.quest ? JSON.parse(JSON.stringify(props.journal.quest)) : null
  await attempt(async () => {
    const record = await props.journal.complete()
    if (record) {
      sealedRecordId.value = record.id
      awardResult.value = questAwards(questBefore.value, props.journal.quest)
      finishing.value = false
      emit('recorded', record)
      await nextTick()
      const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      window.scrollTo({ top: 0, behavior: reducedMotion ? 'instant' : 'smooth' })
    }
  })
}

async function abandonDraft() {
  const record = draft.value
  if (!record) return
  await attempt(async () => {
    await props.journal.withdraw(record.id, record.version)
    abandonConfirm.value = false
    finishing.value = false
  })
}

function openBriefing(stage) {
  if (!stage || stage.unlocked === false) return
  assessmentGeneration++
  assessment.value = null
  assessmentError.value = ''
  selectedChoice.value = stage.choices?.[0]?.id || ''
  customRecipeId.value = ''
  customName.value = ''
  customIngredients.value = ''
  customSteps.value = ''
  aiAvailable.value = Boolean(props.journal.quest?.free_choice_available)
  briefing.value = stage
  api('/ai/settings').then(settings => {
    if (briefing.value?.id === stage.id) aiAvailable.value = settings.configured
  }).catch(() => {})
}

async function startBriefing() {
  const stage = briefing.value
  if (!stage) return
  if (questView.value.server && stage.id?.startsWith('s-')) {
    if (selectedChoice.value === 'custom' && (!aiAvailable.value || !assessment.value?.eligible)) return
    const source = selectedChoice.value === 'custom' ? {quest_assessment_id: assessment.value.id} : {quest_choice: selectedChoice.value || stage.id + '-default'}
    const session = await startSession({ quest_stage: stage.id, ...source })
    if (session) briefing.value = null
    return
  }
  if (stage.recipeId) {
    emit('start-recipe', stage.recipeId)
    return
  }
  await startSession({ manual_name: stage.name, ...(stage.dishKey ? { dish_key: stage.dishKey } : {}) })
}

async function viewStageRecord(stage) {
  if (!stage.lastSessionId) return
  const record = await attempt(() => props.journal.getRecord(stage.lastSessionId))
  if (record) detail.value = record
}

function rollBlindBox() {
  if (blindOptions.value.length) {
    blindIndex.value = (blindIndex.value + 1) % blindOptions.value.length
    return
  }
  blindBox.value = pickBlindBox(props.recipes, props.journal.summary, Math.random())
}

const stageGoals = dish => starGoalsForDish(dish)

</script>

<template>
  <section class="kj kj-workspace">
    <header v-if="mode === 'stove'" class="kj-compact-head">
      <h1>灶台<span class="title-dot">。</span></h1>
    </header>
    <header v-else class="kj-compact-head">
      <div class="kj-head-left">
        <button v-if="questScreen === 'map'" type="button" class="kj-soft-btn kj-back-btn" @click="questScreen = 'hub'">
          <ChevronLeft :size="15" /> 返回闯关主页
        </button>
        <h1>{{ questScreen === 'map' ? '全部闯关地图' : '厨房闯关' }}<span class="title-dot">。</span></h1>
      </div>
      <div class="kj-head-badges">
        <button v-if="questScreen === 'hub'" type="button" class="kj-soft-btn" @click="questScreen = 'map'">
          <Layers :size="14" /> 全部关卡 ({{ totals.cleared }}/{{ totals.stages }})
        </button>
        <button v-if="rank" type="button" class="kj-rank-chip" aria-label="打开段位规则" @click="showRules = true">
          <Award :size="14" /> S1 · {{ rank.title }} {{ rank.stars }}★
        </button>
      </div>
    </header>

    <section v-if="mode === 'quest' && rank && questScreen === 'hub'" class="kj-card kj-rank-hero" data-tour="quest-rank" aria-label="段位赛进度">
      <div class="kj-rank-hero-badge">
        <span class="kj-rank-season-pill">{{ rank.season }} · S1 排位</span>
        <div class="kj-rank-crest">
          <Award :size="34" />
        </div>
        <strong class="kj-rank-hero-title">{{ rank.title }}</strong>
        <div class="kj-rank-hero-stars" :aria-label="`${rank.stars} 星`">
          <Star v-for="n in Math.max(3, rank.stars)" :key="n" :size="16" :class="{ 'is-on': n <= rank.stars }" />
          <span>{{ rank.stars }} 星</span>
        </div>
        <small class="kj-rank-hero-sub">厨龄 Lv.{{ journal.summary.level.number }} {{ journal.summary.level.title }}</small>
      </div>

      <div class="kj-rank-hero-body">
        <div class="kj-rank-hero-top">
          <div>
            <span class="kj-rank-kicker">赛季排位积分 · 放弃扣分</span>
            <div class="kj-rank-score-line">
              <b>{{ rank.points }}</b><span>分</span>
              <em>{{ rankLine(rank) }}</em>
            </div>
          </div>
          <div class="kj-rank-tools">
            <button type="button" class="kj-soft-btn" @click="showCollection = true">
              <BookOpen :size="14" /> 秘籍 {{ totals.secrets }}/{{ totals.secrets_total }} · 彩蛋 {{ unlockedEggs }}/{{ easterEggs.length }}
            </button>
            <button type="button" class="kj-link" @click="showRules = true">段位规则 <ChevronDown :size="14" /></button>
          </div>
        </div>

        <div class="kj-rank-track is-large" role="progressbar" :aria-valuenow="rankProgress" aria-valuemin="0" aria-valuemax="100">
          <i :style="{ width: rankProgress + '%' }"></i>
        </div>

        <div class="kj-rank-stats">
          <div class="kj-rank-stat">
            <span>已通关</span>
            <strong>{{ totals.cleared }} / {{ totals.stages }} 关</strong>
          </div>
          <div class="kj-rank-stat">
            <span>闯关星数</span>
            <strong>{{ totals.stars }} / {{ totals.max_stars }} ★</strong>
          </div>
          <div class="kj-rank-stat">
            <span>勇气积攒</span>
            <strong>{{ rank.courage }} / 3 餐 (+1 分)</strong>
          </div>
        </div>
      </div>
    </section>

    <p v-if="journal.finalizing" class="kj-status-banner" role="status">正在保存这一餐，请稍候…</p>
    <div v-if="localError || journal.error" class="kj-error" role="alert">
      <p>{{ localError || journal.error }}</p>
      <div class="kj-actions" v-if="journal.conflict">
        <button :disabled="journal.finalizing" @click="attempt(() => journal.resolveConflict('reload'))">恢复服务端版本</button>
        <button @click="attempt(() => journal.resolveConflict('retry'))">保留输入重试</button>
      </div>
      <button v-else-if="journal.error" :disabled="journal.finalizing" @click="attempt(() => journal.retry())">重试保存</button>
    </div>

    <!-- Celebration Poster Card -->
    <article v-if="mode === 'stove' && !draft && done && celebration" :class="['kj-card', 'kj-celebrate', { 'has-photo': !!recordPhoto(done) }]" aria-live="polite">
      <div class="kj-celebrate-main">
        <div class="kj-celebrate-top">
          <span class="kj-seal">{{ celebration.badge }}<small>{{ done.cooked_on }}</small></span>
          <KitchenArtwork :key="done.id" class="kj-celebrate-art" scene="seal" state="ready" :cue="sealedRecordId === done.id ? 'seal' : ''" />
          <span class="kj-muted">第 {{ String(done.number).padStart(3, '0') }} 餐</span>
        </div>
        <h2>{{ celebration.headline }}</h2>
        <p class="kj-muted">{{ celebration.subline }}</p>

        <div v-if="journal.feedback && !isQuestMeal" :class="['kj-feedback', { 'is-levelup': journal.feedback.levelUp }]" aria-live="polite">
          <template v-if="journal.feedback.levelUp">
            <span class="kj-feedback-tag">段位晋升</span>
            <strong>{{ journal.feedback.levelUp.from }} → {{ journal.feedback.levelUp.to }}</strong>
            <p>{{ journal.feedback.levelUp.to }} · {{ journal.feedback.stars }} 星</p>
          </template>
          <template v-else>
            <span class="kj-feedback-tag">{{ journal.feedback.starGained ? '+' + journal.feedback.starGained + ' 星' : '已记录' }}</span>
            <strong>{{ journal.feedback.title }} · {{ journal.feedback.stars }} 星</strong>
            <p v-if="journal.feedback.nextTitle">距离「{{ journal.feedback.nextTitle }}」还差 {{ journal.feedback.remaining }} 分</p>
            <p v-else>王者星数不封顶，继续累积</p>
          </template>
        </div>

        <div class="kj-dish-tags">
          <span v-for="dish in effectiveDishes(done)" :key="dish.id" :class="['kj-dish-chip', 'is-' + dish.outcome]">
            {{ dish.snapshot.name }}
            <em>{{ dish.outcome === 'success' ? '做成了' : '还想再练' }}</em>
          </span>
        </div>
        <p v-if="done.note" class="kj-quote">{{ done.note }}</p>
        <div v-if="hasFreshAwards" class="kj-awards" aria-label="本关奖励">
          <p v-if="awards.stars" class="kj-award-stars"><Star :size="15" /> 本关 +{{ awards.stars }} 星</p>
          <p v-if="awards.rankUp"><Award :size="15" /> 段位晋升：{{ awards.rankUp }}</p>
          <p v-for="secret in awards.secrets" :key="secret.id"><BookOpen :size="15" /> 解锁秘籍：{{ secret.title }}</p>
          <p v-for="egg in awards.eggs" :key="egg.id"><Sparkles :size="15" /> 隐藏彩蛋：{{ egg.title }}</p>
          <p v-for="chapter in awards.chapters" :key="chapter.id"><Trophy :size="15" /> 获得称号「{{ chapter.badge }}」</p>
        </div>
        <div class="kj-actions">
          <button class="kj-primary" @click="emit('records')">去看下厨记录 <ArrowRight :size="15" /></button>
          <button @click="emit('quest')">去厨房闯关</button>
          <button @click="emit('browse')">再选一道菜</button>
        </div>
      </div>
      <div v-if="recordPhoto(done)" class="kj-celebrate-media">
        <img class="kj-celebrate-photo" :src="recordPhoto(done)" alt="这一餐的成品照" />
      </div>
    </article>

    <!-- Idle: Separated Hub vs Full Chapter Map -->
    <template v-else-if="mode === 'quest'">
      <!-- HUB VIEW: Continue Quest Spotlight + Blind Box + Manual Log -->
      <template v-if="questScreen === 'hub'">
        <div class="kj-quest-hub-tabs" role="group" aria-label="闯关内容">
          <button :aria-pressed="questHubTab === 'continue'" @click="questHubTab = 'continue'">继续闯关</button>
          <button :aria-pressed="questHubTab === 'daily'" @click="questHubTab = 'daily'">今日挑战与自由掌勺</button>
        </div>
        <!-- Continue Quest Card (Active Draft OR Next Stage Details) -->
        <section v-if="questHubTab === 'continue' && resumableDraft" class="kj-card kj-continue-card is-resuming" data-tour="quest-stage">
          <div class="kj-continue-copy">
            <span class="kj-tag">灶台进行中 · 未收尾</span>
            <h2>{{ draftDishNames(resumableDraft) }}</h2>
            <p class="kj-muted">灶台上还有正在做的一餐，回到步骤即可继续打卡、拍成品照并盖章封存。</p>
            <div class="kj-continue-actions">
              <button type="button" class="kj-primary" data-tour="quest-start" :disabled="journal.finalizing" @click="resumeCooking(resumableDraft.id)">
                <RotateCcw :size="15" /> 前往灶台继续
              </button>
              <button type="button" class="kj-soft-btn" @click="questScreen = 'map'">
                查看全部关卡地图 ({{ totals.cleared }}/{{ totals.stages }}) <ArrowRight :size="15" />
              </button>
            </div>
            <div v-if="otherDrafts.length" class="kj-resume-list">
              <button v-for="item in otherDrafts" :key="item.id" type="button" class="kj-soft-btn" :disabled="journal.finalizing" @click="resumeCooking(item.id)">
                <RotateCcw :size="13" /> 继续：{{ draftDishNames(item) }}
              </button>
            </div>
          </div>
        </section>

        <section v-else-if="questHubTab === 'continue' && nextQuest" class="kj-card kj-continue-card" data-tour="quest-stage">
          <div class="kj-continue-media">
            <img v-if="nextQuest.stage.cover" :src="nextQuest.stage.cover" :alt="nextQuest.stage.name" loading="lazy" />
            <span v-else class="kj-continue-emoji">{{ nextQuest.stage.emoji }}</span>
          </div>
          <div class="kj-continue-copy">
            <div class="kj-continue-meta-top">
              <span class="kj-tag">继续闯关 · 第 {{ nextQuest.chapter.number }} 章 · {{ nextQuest.chapter.title }}</span>
              <span v-if="nextQuest.stage.state === 'revenge'" class="kj-revenge-tag">待复仇</span>
              <span v-else-if="nextQuest.stage.state === 'cleared'" class="kj-seal-mini">冲刺三星</span>
            </div>
            <h2>{{ nextQuest.stage.name }}</h2>
            <p class="kj-continue-story">{{ nextQuest.stage.story || nextQuest.stage.tip }}</p>
            <div class="kj-continue-facts">
              <span><Clock :size="14" /> 约 {{ nextQuest.stage.minutes }} 分钟</span>
              <span><Flame :size="14" /> 难度 {{ '★'.repeat(nextQuest.stage.difficulty || 1) }}</span>
              <span><Star :size="14" /> 当前 {{ nextQuest.stage.stars || 0 }}/3 星</span>
            </div>
            <div class="kj-continue-actions">
              <button type="button" class="kj-primary" :disabled="journal.finalizing || nextQuest.stage.unlocked === false" data-tour="quest-start" @click="openBriefing(nextQuest.stage)">
                <Flame :size="15" /> {{ nextQuest.stage.state === 'revenge' ? '再战这一关' : nextQuest.stage.state === 'cleared' ? '继续冲刺三星' : '立即开火，继续闯关' }}
              </button>
              <button type="button" class="kj-soft-btn" @click="questScreen = 'map'">
                查看全部关卡地图 ({{ totals.cleared }}/{{ totals.stages }}) <ArrowRight :size="15" />
              </button>
            </div>
          </div>
        </section>

        <!-- Secondary Row: Blind Box + Quick Manual Log -->
        <div v-if="questHubTab === 'daily'" class="kj-hub-extras">
          <section class="kj-card kj-blindbox" data-tour="quest-blindbox">
            <div class="kj-spread">
              <div>
                <span class="kj-tag">今日盲盒{{ journal.quest?.blind_box?.date ? ' · ' + journal.quest.blind_box.date : '' }}</span>
                <h2 v-if="!activeBlind">不知道做什么？摇一道来闯关</h2>
                <h2 v-else>{{ activeBlind.emoji }} {{ activeBlind.name }}</h2>
              </div>
              <button class="kj-soft-btn" @click="rollBlindBox">
                <Shuffle :size="15" /> {{ activeBlind ? '换一个' : '摇一下' }}
              </button>
            </div>
            <template v-if="activeBlind">
              <p class="kj-blind-twist"><Sparkles :size="14" /> 附加小任务：{{ activeBlind.twist }}</p>
              <p class="kj-muted">主厨提示：{{ activeBlind.tip }}</p>
              <div class="kj-actions">
                <span v-if="activeBlind.completed" class="kj-tag">今天已完成 · 可再练</span>
                <button class="kj-primary" :disabled="!activeBlindStage || activeBlindStage.unlocked === false" @click="openBriefing(activeBlindStage)">
                  <Flame :size="15" /> {{ activeBlind.completed ? '再练一次' : '接受挑战，现在开火' }}
                </button>
              </div>
            </template>
          </section>

          <section class="kj-card kj-hub-sidecard">
            <div>
              <span class="kj-tag">换一道菜闯关</span>
              <h2>想做自己的拿手菜？</h2>
              <p class="kj-muted">在关卡中选择自己的食谱，通过 AI 难度评估后即可替代内置菜计分。普通下厨和补记可在灶台、记录中继续使用。</p>
            </div>
            <button type="button" class="kj-soft-btn" :disabled="!nextQuest" @click="openBriefing(nextQuest?.stage)">选择关卡与菜谱 <ArrowRight :size="15" /></button>
          </section>
        </div>
      </template>

      <!-- MAP VIEW: Dedicated Full Chapters & Stages Page -->
      <div v-else class="kj-chapters">
        <div class="kj-quest-hub-tabs" role="group" aria-label="选择闯关章节">
          <button v-for="(chapter, index) in questChapters" :key="chapter.id" :aria-pressed="chapterIndex === index" @click="chapterIndex = index">第 {{ chapter.number }} 章 · {{ chapter.title }}</button>
        </div>
        <section v-for="chapter in visibleQuestChapters" :key="chapter.id" :class="['kj-chapter', { 'is-locked': chapter.unlocked === false }]">
          <div class="kj-chapter-head">
            <div>
              <span class="kj-chapter-num">第 {{ chapter.number }} 章</span>
              <h2>{{ chapter.title }}</h2>
              <span class="kj-muted">{{ chapter.subtitle }}</span>
            </div>
            <span :class="['kj-chapter-progress', { 'is-done': chapter.completed }]">
              {{ chapter.completed ? `已获「${chapter.badge}」· ${chapter.stars}/${chapter.max_stars}★` : `${chapter.cleared_count} / ${chapter.stages.length} · ${chapter.stars}/${chapter.max_stars}★` }}
            </span>
          </div>
          <p v-if="chapter.unlocked === false" class="kj-lock-note"><Lock :size="14" /> {{ chapter.unlock_hint }}</p>

          <div class="kj-stage-grid">
            <article v-for="stage in chapter.stages" :key="stage.id" :class="['kj-card', 'kj-stage-card', 'is-' + stage.state, { 'is-locked': stage.unlocked === false }]">
              <div class="kj-stage-top">
                <img v-if="stage.cover" class="kj-stage-thumb" :src="stage.cover" :alt="stage.name" loading="lazy" />
                <span v-else class="kj-stage-emoji">{{ stage.emoji }}</span>
                <div class="kj-stage-meta">
                  <div class="kj-spread">
                    <h3>{{ stage.name }}</h3>
                    <span v-if="stage.state === 'cleared'" class="kj-seal-mini">已通关</span>
                    <span v-else-if="stage.state === 'revenge'" class="kj-revenge-tag">待复仇</span>
                  </div>
                  <small class="kj-muted">{{ stage.minutes }} 分钟 · {{ '★'.repeat(stage.difficulty) }}</small>
                  <span class="kj-stage-stars" :aria-label="`${stage.stars} 颗星`">
                    <Star v-for="(on, i) in starPips(stage.stars)" :key="i" :size="14" :class="{ 'is-on': on }" />
                  </span>
                </div>
              </div>
              <p class="kj-stage-tip">{{ stage.tip }}</p>
              <p v-if="stage.secret_unlocked" class="kj-stage-secret"><BookOpen :size="14" /> 秘籍已解锁：{{ stage.secret }}</p>
              <div class="kj-stage-foot">
                <button v-if="stage.state === 'cleared' && stage.last_session_id" class="kj-link" @click="viewStageRecord(stage)">回看记录</button>
                <span v-else class="kj-muted">{{ stage.unlocked === false ? '上一章 3 星后解锁' : stage.state === 'revenge' ? '再战一次翻盘' : '内置菜谱直开' }}</span>
                <button :class="stage.state === 'cleared' ? 'kj-soft-btn' : 'kj-primary'" :disabled="journal.finalizing || stage.unlocked === false" @click="openBriefing(stage)">
                  <Lock v-if="stage.unlocked === false" :size="14" />
                  <Flame v-else :size="14" />
                  {{ stage.unlocked === false ? '未解锁' : stage.state === 'cleared' ? '再练一次' : stage.state === 'revenge' ? '去复仇' : '开始闯关' }}
                </button>
              </div>
            </article>
          </div>
        </section>
      </div>
    </template>

    <!-- Active Cooking Flow: Card Stepper or List View + Process Photos + Finish -->
    <section v-else-if="!draft" class="kj-card kj-stove-idle">
      <div v-if="resumableDraft" class="kj-stove-resume">
        <div>
          <h2>还有一餐未收尾</h2>
          <p class="kj-muted">{{ draftDishNames(resumableDraft) }}</p>
        </div>
        <button type="button" class="kj-primary" :disabled="journal.finalizing" @click="resumeCooking(resumableDraft.id)">
          <RotateCcw :size="16" /> 继续做这餐
        </button>
      </div>
      <div>
        <h2>今天做什么？</h2>
        <p class="kj-muted">输入菜名，直接开火或补记做过的菜。</p>
      </div>
      <form class="kj-quick-manual-inline" @submit.prevent="startManual">
        <input v-model="manual" maxlength="80" required placeholder="例如：番茄炒蛋" aria-label="菜名" />
        <button type="submit" class="kj-primary" :disabled="!manual.trim() || journal.finalizing"><Flame :size="16" /> 开火 / 补记</button>
      </form>
      <div class="kj-actions kj-stove-links">
        <button type="button" class="kj-soft-btn" @click="emit('browse')"><BookOpen :size="16" /> 从食谱库选菜开火</button>
        <button type="button" class="kj-soft-btn" @click="emit('quest')"><Trophy :size="16" /> 去厨房闯关挑一关</button>
        <button type="button" class="kj-soft-btn" @click="emit('pantry')"><Refrigerator :size="16" /> 按冰箱食材找菜</button>
      </div>
    </section>

    <fieldset v-else class="kj-finalizing-fields kj-cook-flow" :disabled="journal.finalizing" :aria-busy="journal.finalizing">
      <section class="craft-cook-rhythm" aria-label="做饭节奏">
        <KitchenArtwork :key="artworkCueKey" class="kj-heat-art" scene="pot" :state="heatState" :cue="artworkCue" @animationend="finishArtworkCue" />
        <div class="kj-rhythm-content">
          <ol class="craft-cook-phases">
            <li v-for="(phase, index) in cookingPhases" :key="phase" :aria-current="index === cookingPhase ? 'step' : undefined">
              {{ phase }}
            </li>
          </ol>
          <div class="craft-cook-progress">
            <progress :value="cookingProgress.percent" max="100" aria-label="整餐步骤完成进度"></progress>
            <span>步骤 {{ cookingProgress.percent }}%</span>
          </div>
        </div>
      </section>
      <header class="kj-cook-topbar">
        <div class="kj-cook-title">
          <strong>{{ activeDish?.snapshot?.name || '正在做菜' }}</strong>
          <small aria-live="polite"><Clock :size="12" /> {{ formatElapsed(elapsed) }} · {{ journal.uploading ? '照片上传中…' : journal.saving ? '保存中…' : '自动保存' }}</small>
        </div>
        <div class="kj-cook-switch" v-if="!finishing && cookingStarted">
          <button type="button" :class="['kj-mode-btn', { 'is-active': viewMode === 'card' }]" @click="viewMode = 'card'"><Layers :size="14" /> 卡片</button>
          <button type="button" :class="['kj-mode-btn', { 'is-active': viewMode === 'list' }]" @click="viewMode = 'list'"><List :size="14" /> 全览</button>
        </div>
        <div class="kj-topbar-actions">
          <button v-if="!finishing" type="button" class="kj-quiet-danger" @click="abandonConfirm = true">放弃</button>
          <button v-if="!finishing && cookingStarted" type="button" class="kj-primary" @click="finishing = true">出锅</button>
          <button v-else-if="finishing" type="button" class="kj-soft-btn" @click="finishing = false; cookingStarted = true">回步骤</button>
        </div>
      </header>

      <Transition name="kj-pop">
        <div v-if="abandonConfirm" class="kj-confirm-layer" @click.self="abandonConfirm = false">
          <div class="kj-confirm-pop" role="alertdialog" aria-modal="true" aria-labelledby="kj-abandon-title">
            <span class="kj-tag">放弃这一餐</span>
            <h3 id="kj-abandon-title">记录会撤回，不计入成长</h3>
            <p class="kj-muted">{{ draft?.dishes?.some(dish => dish.quest_stage) ? '主动放弃闯关扣 1 分，每餐仅扣一次，最低 0 分，可能降星降段。' : '这餐不会计入完成记录，不额外扣分。' }}</p>
            <div class="kj-actions">
              <button type="button" class="kj-confirm-cancel" @click="abandonConfirm = false">继续做</button>
              <button type="button" class="kj-quiet-danger" :disabled="journal.finalizing" @click="abandonDraft">确定放弃</button>
            </div>
          </div>
        </div>
      </Transition>

      <!-- Multi-dish switcher -->
      <div v-if="!finishing && draft.dishes.length > 1" class="kj-chip-strip">
        <button v-for="(d, idx) in draft.dishes" :key="d.id" type="button" :class="['kj-chip-btn', { 'is-active': activeDishIdx === idx }]" @click="activeDishIdx = idx">
          {{ d.snapshot.name }}
        </button>
      </div>

      <details v-if="!finishing && !cookingStarted && activeIngredients.length" :key="activeDish.id" class="kj-card craft-cook-prep" open>
        <summary>
          <strong><UtensilsCrossed :size="16" /> 备料核对</strong>
          <span>已备好 {{ preparedCount }} / {{ activeIngredients.length }} 项</span>
          <ChevronDown class="craft-cook-prep-chevron" :size="16" aria-hidden="true" />
        </summary>
        <p v-if="preparedCount === activeIngredients.length" class="craft-cook-ready" role="status">材料齐备，可以开火</p>
        <ul>
          <li v-for="ingredient in activeIngredients" :key="ingredient.id">
            <label>
              <input type="checkbox" :checked="activePrepared?.has(ingredient.id)" @change="toggleIngredient(activeDish, ingredient.id, $event.target.checked)" />
              <span>
                <span>{{ ingredient.name }}</span>
                <small>{{ ingredient.amount || '适量' }}</small>
              </span>
            </label>
          </li>
        </ul>
      </details>

      <div v-if="!finishing && !cookingStarted" class="kj-prep-next">
        <p v-if="!activeIngredients.length" class="kj-muted">这道菜没有预设食材，准备好后即可开始记录。</p>
        <button type="button" class="kj-primary" @click="cookingStarted = true">开始烹饪 <ArrowRight :size="16" /></button>
        <small class="kj-muted">可按实际情况核对食材，无需全部勾选。</small>
      </div>
      <button v-if="!finishing && cookingStarted" type="button" class="kj-link" @click="cookingStarted = false">查看备料清单</button>
      <section v-if="!finishing && cookingStarted && activeQuestStage" class="kj-quest-banner" aria-label="本关目标">
        <div class="kj-spread">
          <span class="kj-tag">{{ activeQuestStage.emoji }} {{ activeQuestStage.chapter_title }} · {{ activeQuestStage.name }}</span>
          <span class="kj-stage-stars">
            <Star v-for="(on, i) in starPips(activeGoals.filter(g => g.done).length)" :key="i" :size="14" :class="{ 'is-on': on }" />
          </span>
        </div>
        <p class="kj-cheer">{{ cheer }}</p>
        <ul class="kj-goal-list">
          <li v-for="goal in activeGoals" :key="goal.id" :class="{ 'is-done': goal.done }">
            <Check v-if="goal.done" :size="14" /><span v-else class="kj-goal-dot"></span>
            <span><b>{{ goal.title }}</b><small>{{ goal.detail }}</small></span>
          </li>
        </ul>
        <p class="kj-muted">当前菜心得 {{ noteLength(activeDish) }}/8 字 · 本关最高 {{ activeQuestStage.stars }}★</p>
      </section>

      <!-- Step-by-step Card Mode -->
      <template v-if="!finishing && cookingStarted && viewMode === 'card' && activeDish">
        <aside v-if="priorNotes[activeDish.id]" class="kj-prior-note">
          <small>上次给自己的提醒 ({{ priorNotes[activeDish.id].record.cooked_on }})</small>
          <p>{{ priorNotes[activeDish.id].dish.note || '上次没有写心得，这次可以顺手记一句。' }}</p>
        </aside>

        <div class="kj-card-meta-bar">
          <span v-if="activeSteps.length" class="kj-step-counter">第 <b>{{ activeStepIdx + 1 }}</b> / {{ activeSteps.length }} 步</span>
          <span v-else class="kj-step-counter">自由发挥模式</span>
          <span v-if="currentStep && activeDish.completed_steps.includes(currentStep.id)" class="kj-step-done"><Check :size="13" /> 本步完成</span>
        </div>

        <div v-if="activeSteps.length" class="kj-progress-dots" aria-hidden="true">
          <span v-for="(s, i) in activeSteps" :key="s.id" :class="{ 'is-current': i === activeStepIdx, 'is-past': i < activeStepIdx || activeDish.completed_steps.includes(s.id) }" @click="goToStep(i)"></span>
        </div>

        <Transition :name="stepDir > 0 ? 'kj-step-next' : 'kj-step-prev'" mode="out-in">
          <article :key="`${activeDish.id}:${currentStep?.id || 'free'}`" class="kj-card kj-step-stage">
            <div class="kj-step-content" tabindex="0" aria-label="当前步骤内容">
            <template v-if="currentStep">
              <p class="kj-step-text">{{ currentStep.text }}</p>
              <div v-if="stepDuration" class="kj-timer-row">
                <button type="button" :class="['kj-timer-pill', { 'is-running': countdown?.stepId === currentStep.id }]" @click="toggleCountdown">
                  <Clock :size="14" />
                  <span v-if="countdown?.stepId === currentStep.id">倒计时 {{ countdownLabel }} · 点此停止</span>
                  <span v-else>这一步约 {{ stepDuration.label }} · 开始计时</span>
                </button>
              </div>
              <span v-if="stepFlash === activeDish.id + ':' + currentStep.id" class="kj-saved-flash kj-step-saved">✓ 本步完成</span>
              <div v-if="currentStep.images?.length" class="kj-stage-imgs">
                <img v-for="url in currentStep.images" :key="url" :src="url" :alt="`第${activeStepIdx + 1}步参考图`" />
              </div>
            </template>
            <p v-else class="kj-step-text">这道菜没有预设步骤，按自己的节奏来，做完直接点「出锅」拍成品照吧。</p>
            </div>

            <!-- Process Photo Capture -->
            <div class="kj-process-cam">
              <div class="kj-cam-row">
                <label class="kj-cam-btn">
                  <Camera :size="16" /> {{ photoBusy === activeDish.id ? '上传中…' : '拍下这一步（过程记录）' }}
                  <input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" multiple :disabled="!!journal.uploading || !!photoBusy || activeDish.photos.length >= 12" @change="upload($event, activeDish)" />
                </label>
                <span v-if="photoFlash === activeDish.id" class="kj-saved-flash">✓ 已拍下</span>
                <span v-else-if="photoBusy === activeDish.id" class="kj-uploading-label"><Clock :size="13" /> 正在保存过程照…</span>
              </div>
              <div v-if="activeDish.photos.length || photoBusy === activeDish.id" class="kj-mini-strip">
                <img v-for="(url, i) in activeDish.photos" :key="url" :src="url" :alt="`过程照${i + 1}`" />
                <span v-if="photoBusy === activeDish.id" class="kj-photo-skeleton" aria-label="过程照上传中"></span>
              </div>
            </div>
          </article>
        </Transition>

        <div class="kj-stepper-bar">
          <button type="button" :disabled="activeStepIdx === 0" @click="prevStep"><ChevronLeft :size="18" /> 上一步</button>
          <button type="button" class="kj-primary" @click="nextStep">
            {{ activeStepIdx < activeSteps.length - 1 ? '下一步' : '出锅！拍成品照' }} <ChevronRight :size="18" />
          </button>
        </div>
      </template>

      <!-- List Overview Mode -->
      <template v-else-if="!finishing && cookingStarted && viewMode === 'list'">
        <div class="kj-cook-main">
          <article v-for="dish in draft.dishes" :key="dish.id" class="kj-card">
            <div class="kj-spread">
              <h2>{{ dish.snapshot.name }}</h2>
              <label class="kj-cam-btn">
                <Camera :size="15" /> 拍过程
                <input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" multiple :disabled="!!journal.uploading || dish.photos.length >= 12" @change="upload($event, dish)" />
              </label>
            </div>
            <aside v-if="priorNotes[dish.id]" class="kj-prior-note">
              <small>上次提醒 ({{ priorNotes[dish.id].record.cooked_on }})</small>
              <p>{{ priorNotes[dish.id].dish.note || '上次未写心得' }}</p>
            </aside>
            <details v-if="dish.id !== activeDish?.id && dish.snapshot.ingredients?.length" open class="kj-block-details">
              <summary>备料 ({{ dish.snapshot.ingredients.length }})</summary>
              <ul class="kj-ingredients">
                <li v-for="ing in dish.snapshot.ingredients" :key="ing.id"><span>{{ ing.name }}</span><strong>{{ ing.amount || '适量' }}</strong></li>
              </ul>
            </details>
            <ol v-if="dish.snapshot.steps?.length" class="kj-steps">
              <li v-for="(step, idx) in dish.snapshot.steps" :key="step.id" :class="{ 'is-done': dish.completed_steps.includes(step.id) }">
                <label>
                  <input type="checkbox" :checked="dish.completed_steps.includes(step.id)" @change="toggleStep(dish, step.id)" />
                  <div><b>{{ String(idx + 1).padStart(2, '0') }}</b><span>{{ step.text }}</span></div>
                </label>
              </li>
            </ol>
            <div v-if="dish.photos.length" class="kj-mini-strip" style="margin-top:12px">
              <img v-for="(url, i) in dish.photos" :key="url" :src="url" :alt="`过程照${i + 1}`" />
            </div>
          </article>
          <button type="button" class="kj-primary kj-wide" @click="finishing = true">出锅！拍张成品照 <ArrowRight :size="16" /></button>
        </div>
      </template>

      <!-- Finish & Final Dish Photo -->
      <div v-else-if="finishing" class="kj-finish">
        <div class="kj-card kj-session-head">
          <div class="kj-form-row">
            <label>日期<input type="date" :max="today" :value="draft.cooked_on" @change="patch({ cooked_on: $event.target.value })" /></label>
            <label>这一餐的名字（可选）<input :value="draft.title" maxlength="80" placeholder="例如：周五晚上的番茄炒蛋" @input="patch({ title: $event.target.value })" /></label>
          </div>
          <div class="kj-slot-row is-finish" role="group" aria-label="这一餐算作哪个餐点">
            <span class="kj-slot-label">这一餐算作</span>
            <button
              v-for="slot in MEAL_SLOTS"
              :key="slot.id"
              type="button"
              :class="['kj-slot-chip', { 'is-active': draft.meal_slot === slot.id, 'is-flash': slotFlash === slot.id }]"
              :aria-pressed="draft.meal_slot === slot.id"
              :title="slot.range"
              @click="setDraftSlot(slot.id)"
            ><Check v-if="slotFlash === slot.id" :size="12" /> {{ slot.label }}</button>
          </div>
        </div>

        <article v-for="dish in draft.dishes" :key="dish.id" class="kj-card">
          <h2>{{ dish.snapshot.name }}</h2>
          <div class="kj-finish-goals">
            <span v-for="goal in stageGoals(dish)" :key="goal.id" :class="{ 'is-done': goal.done }">
              <Star :size="13" /> {{ goal.title }}
            </span>
          </div>

          <!-- Prominent Final Photo Upload Box -->
          <label class="kj-photo-drop">
            <Camera :size="22" />
            <div>
              <strong>{{ photoBusy === dish.id ? '正在保存成品照…' : '拍一张成品照（或选相册）' }}</strong>
              <small>过程照与成品照都会留进你的下厨记录，最多 12 张</small>
            </div>
            <input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" multiple :disabled="!!journal.uploading || !!photoBusy || dish.photos.length >= 12" @change="upload($event, dish)" />
          </label>
          <span v-if="photoFlash === dish.id" class="kj-saved-flash">✓ 已拍下</span>

          <div v-if="dish.photos.length || photoBusy === dish.id" class="kj-photo-strip">
            <figure v-for="(url, index) in dish.photos" :key="url" :class="{ 'is-cover': index === 0 }">
              <span v-if="index === 0" class="kj-cover-badge">本餐封面</span>
              <img :src="url" :alt="`${dish.snapshot.name}照片${index + 1}`" />
              <div class="kj-photo-actions">
                <button v-if="index !== 0" type="button" @click="setCover(dish, url)">设为封面</button>
                <button type="button" @click="dishPatch(dish, { photos: dish.photos.filter((_, i) => i !== index) })">移除</button>
              </div>
            </figure>
            <span v-if="photoBusy === dish.id" class="kj-photo-skeleton is-large" aria-label="成品照上传中"></span>
          </div>

          <fieldset class="kj-outcomes">
            <legend>这道菜这次做得怎么样？</legend>
            <div class="kj-outcome-pills">
              <label v-for="option in [{ value: 'success', label: '做成了' }, { value: 'practice', label: '还想再练' }, { value: 'skipped', label: '这次没做' }]" :key="option.value" :class="['kj-pill', { 'is-active': dish.outcome === option.value }]">
                <input type="radio" :name="dish.id" :value="option.value" :checked="dish.outcome === option.value" @change="dishPatch(dish, { outcome: option.value })" />
                <span>{{ option.label }}</span>
              </label>
            </div>
          </fieldset>

          <div class="craft-cook-notes" role="group" :aria-label="`${dish.snapshot.name}的快捷心得`">
            <button
              v-for="phrase in quickNotes"
              :key="phrase"
              type="button"
              :aria-pressed="!!dish.note?.includes(phrase)"
              @click="appendQuickNote(dish, phrase)"
            >{{ phrase }}</button>
          </div>
          <label>留给下次的自己（可选）
            <textarea maxlength="1000" :value="dish.note" placeholder="火候、咸淡或一点小发现…" @input="dishPatch(dish, { note: $event.target.value })" />
          </label>
          <small class="kj-note-count">{{ noteLength(dish) }}/8 字解锁「留下色香味」</small>
        </article>

        <article class="kj-card kj-finish-foot">
          <header class="craft-cook-seal">
            <KitchenArtwork class="kj-seal-preview" scene="seal" state="ready" />
            <div>
              <h2>出锅封存</h2>
              <p>趁热留下一句心得或一张成品照，为这一餐盖上掌勺印章</p>
            </div>
          </header>
          <label>关于这一餐（可选）
            <textarea :value="draft.note" maxlength="1000" placeholder="今天和谁一起吃、心情如何…" @input="patch({ note: $event.target.value })" />
          </label>
          <p v-if="localError || journal.error" class="kj-finish-error" role="alert">{{ localError || journal.error }}</p>
          <p v-else-if="draft.dishes.some(d => d.outcome === 'pending')" class="kj-muted">未勾选结果的菜品将默认按「做成了」记录。</p>
          <div class="kj-actions">
            <button type="button" @click="finishing = false">回步骤</button>
            <button type="button" class="kj-primary" :disabled="journal.saving || !!journal.uploading || journal.finalizing" @click="complete">
              <Check :size="17" /> {{ journal.uploading ? '照片上传中…' : journal.saving || journal.finalizing ? '保存中…' : '盖章封存这一餐' }}
            </button>
          </div>
        </article>
      </div>
    </fieldset>

    <!-- Stage briefing: story, goals, meal slot and the final go -->
    <Transition name="kj-modal">
      <div v-if="briefing" class="kj-modal" @click.self="briefing = null">
        <article class="kj-card kj-briefing" role="dialog" aria-modal="true" aria-labelledby="kj-brief-title">
          <button type="button" class="kj-icon-btn kj-modal-close" aria-label="关闭" @click="briefing = null"><X :size="18" /></button>
          <span class="kj-tag">{{ briefing.emoji }} 第 {{ briefing.chapter_number }} 章 · {{ briefing.chapter_title }}</span>
          <h2 id="kj-brief-title">本关任选一道</h2>
          <p class="kj-brief-story">完成任意一道都计入本关，星数取最好成绩。</p>
          <div class="kj-choice-grid" role="group" aria-label="本关候选菜">
            <button v-for="choice in choiceOptions" :key="choice.id" type="button" :aria-pressed="selectedChoice === choice.id" :class="['kj-choice', {'is-selected': selectedChoice === choice.id}]" :disabled="assessing || journal.finalizing" @click="selectedChoice = choice.id">
              <img v-if="choice.cover" :src="choice.cover" alt="" /><span v-else class="kj-choice-emoji">{{ choice.emoji }}</span>
              <strong>{{ choice.name }}</strong><small>约 {{ choice.minutes }} 分钟</small>
            </button>
          </div>
          <button class="kj-custom-toggle" type="button" :disabled="!aiAvailable || assessing || journal.finalizing" :aria-pressed="selectedChoice === 'custom'" @click="selectedChoice = selectedChoice === 'custom' ? choiceOptions[0]?.id : 'custom'">用自己的菜谱替代 · AI 难度评估</button>
          <p v-if="!aiAvailable" class="kj-muted">配置 AI 接口后，可评估自己的菜谱；当前请选择内置菜。<button type="button" class="text-button" @click="briefing = null; emit('open-ai-settings')">打开 AI 设置</button></p>
          <section v-if="selectedChoice === 'custom'" class="kj-custom-form">
            <label>已有食谱<select v-model="customRecipeId" :disabled="assessing"><option value="">填写其他菜谱</option><option v-for="recipe in recipes" :key="recipe.id" :value="String(recipe.id)">{{ recipe.name }}</option></select></label>
            <template v-if="!customRecipeId"><label>菜名<input v-model="customName" maxlength="80" :disabled="assessing" placeholder="输入完整菜名" /></label><label>食材与用量<textarea v-model="customIngredients" rows="3" maxlength="12000" :disabled="assessing" placeholder="每行一种，例如：鸡蛋 | 2 个" /></label><label>具体做法<textarea v-model="customSteps" rows="4" maxlength="30000" :disabled="assessing" placeholder="每行一步，写清火候、时间与操作" /></label></template>
            <button type="button" class="kj-soft-btn" :disabled="assessing || (!customRecipeId && (!customName.trim() || !customIngredients.trim() || !customSteps.trim()))" @click="assessChoice">{{ assessing ? '正在评估难度…' : '评估这道菜' }}</button>
            <p v-if="assessment" class="kj-muted">AI 难度 {{ '★'.repeat(assessment.difficulty) }} · 本关要求 {{ '★'.repeat(briefing.difficulty) }}<br />{{ assessment.reason }}</p>
            <p v-if="assessmentError" role="alert" class="kj-assessment-error">{{ assessmentError }}</p>
          </section>
          <details v-else class="kj-choice-detail"><summary>{{ chosenDish?.name }} · 查看食材与步骤</summary><p>{{ chosenDish?.tip }}</p><ul><li v-for="item in chosenDish?.ingredients" :key="item.id">{{ item.name }} {{ item.amount }}</li></ul><ol><li v-for="step in chosenDish?.steps" :key="step.id">{{ step.text }}</li></ol></details>
          <div class="kj-brief-facts">
            <span><Clock :size="14" /> 约 {{ chosenDish?.minutes || briefing.minutes }} 分钟</span>
            <span><Star :size="14" /> 难度 {{ '★'.repeat(briefing.difficulty || 1) }}</span>
            <span><Trophy :size="14" /> 最高 {{ briefing.stars || 0 }}/3 星</span>
          </div>
          <h3>这一餐算作</h3>
          <div class="kj-slot-row is-compact" role="group" aria-label="选择这一餐的餐点">
            <button
              v-for="slot in MEAL_SLOTS"
              :key="slot.id"
              type="button"
              :class="['kj-slot-chip', { 'is-active': journal.mealSlot === slot.id, 'is-flash': slotFlash === slot.id }]"
              :aria-pressed="journal.mealSlot === slot.id"
              :title="slot.range"
              @click="chooseSlot(slot.id)"
            ><Check v-if="slotFlash === slot.id" :size="12" /> {{ slot.label }}</button>
          </div>
          <details class="kj-choice-detail"><summary>三星目标与秘籍</summary>
          <ul class="kj-goal-list">
            <li v-for="rule in QUEST_STAR_RULES" :key="rule.id">
              <span class="kj-goal-dot"></span>
              <span><b>{{ rule.title }}</b><small>{{ rule.detail }}</small></span>
            </li>
          </ul>
          <p v-if="briefing.secret_unlocked" class="kj-secret-hint"><BookOpen :size="14" /> 已解锁秘籍：{{ briefing.secret }}</p>
          <p v-else class="kj-muted">做到 3 星，会解锁本关秘籍。</p></details>
          <p class="kj-muted">开火后主动放弃扣 1 分，最低 0 分，可能降星降段；关闭此说明不扣分。</p>
          <p v-if="localError" class="kj-assessment-error" role="alert">{{ localError }}</p>
          <div class="kj-actions">
            <button type="button" @click="briefing = null">再想想</button>
            <button type="button" class="kj-primary" :disabled="journal.finalizing || assessing || (selectedChoice === 'custom' && (!aiAvailable || !assessment?.eligible))" @click="startBriefing"><Flame :size="15" /> 开火，开始闯关</button>
          </div>
        </article>
      </div>
    </Transition>

    <!-- Collectibles: secret recipes and hidden eggs -->
    <Transition name="kj-modal">
      <div v-if="showCollection" class="kj-modal" @click.self="showCollection = false">
        <article class="kj-card kj-collection" role="dialog" aria-modal="true" aria-labelledby="kj-collection-title">
          <button type="button" class="kj-icon-btn kj-modal-close" aria-label="关闭" @click="showCollection = false"><X :size="18" /></button>
          <span class="kj-tag"><BookOpen :size="14" /> 灶台图鉴</span>
          <h2 id="kj-collection-title">秘籍与彩蛋</h2>
          <p class="kj-muted">每关 3 星解锁一条秘籍；日常下厨里还藏着 8 枚彩蛋。</p>
          <div class="kj-spread">
            <h3><BookOpen :size="15" /> 秘籍 {{ totals.secrets }}/{{ totals.secrets_total }}</h3>
            <small class="kj-muted">做到 3 星即可点亮</small>
          </div>
          <div class="kj-secret-grid">
            <div v-for="secret in secrets" :key="secret.id" :class="['kj-secret', { 'is-locked': !secret.unlocked }]">
              <b>{{ secret.unlocked ? secret.title : '待解锁秘籍' }}</b>
              <p v-if="secret.unlocked">{{ secret.body }}</p>
              <small v-else><Lock :size="12" /> {{ secret.hint }}</small>
            </div>
          </div>
          <div class="kj-spread">
            <h3><Sparkles :size="15" /> 彩蛋 {{ unlockedEggs }}/{{ easterEggs.length }}</h3>
            <small class="kj-muted">真实做过才会亮起</small>
          </div>
          <div class="kj-egg-grid">
            <div v-for="egg in easterEggs" :key="egg.id" :class="['kj-egg', { 'is-unlocked': egg.unlocked }]">
              <b>{{ egg.unlocked ? egg.title : '???' }}</b>
              <small>{{ egg.unlocked ? egg.description : egg.hint }}</small>
            </div>
          </div>
        </article>
      </div>
    </Transition>

    <!-- Rank rules -->
    <Transition name="kj-modal">
      <div v-if="showRules" class="kj-modal" @click.self="showRules = false">
        <article class="kj-card kj-rules" role="dialog" aria-modal="true" aria-labelledby="kj-rules-title">
          <button type="button" class="kj-icon-btn kj-modal-close" aria-label="关闭" @click="showRules = false"><X :size="18" /></button>
          <span class="kj-tag"><Award :size="14" /> 段位赛</span>
          <h2 id="kj-rules-title">像打排位一样，慢慢变强</h2>
          <p class="kj-muted">{{ RANK_RULE }}</p>
          <div class="kj-tier-list">
            <div v-for="tier in rankTiers(rank)" :key="tier.id" :class="['kj-tier', { 'is-current': rank?.tier === tier.id }]">
              <b>{{ tier.title }}</b>
              <small>{{ tier.min }} 分起</small>
            </div>
          </div>
          <h3>星星怎么拿</h3>
          <ul class="kj-goal-list">
            <li v-for="rule in QUEST_STAR_RULES" :key="rule.id">
              <span class="kj-goal-dot"></span>
              <span><b>{{ rule.title }}</b><small>{{ rule.detail }}</small></span>
            </li>
          </ul>
          <p class="kj-muted">每章 3 关，每关 3 星。得到 3 星会解锁秘籍；章内拿满 3 星，下一章才会亮起。</p>
        </article>
      </div>
    </Transition>

    <Transition name="kj-toast">
      <div v-if="toast" class="kj-toast" role="status" aria-live="polite">{{ toast }}</div>
    </Transition>

    <CookingRecordDetail :journal="journal" :record="detail" @close="detail = null" @cook="detail = null" />
  </section>
</template>

<style scoped>
/* Keep the working surface independent of intrinsic text size and phase rails. */
.kj.kj-workspace .kj-cook-flow {
  --cook-stage-height: clamp(280px, 44dvh, 420px);
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  width: 100%;
  max-width: 1080px;
  min-width: 0;
  gap: 14px;
  margin-inline: auto;
}
.kj.kj-workspace .kj-cook-flow > * {
  min-width: 0;
  max-width: 100%;
  width: auto;
  float: none;
  margin-bottom: 0;
  box-sizing: border-box;
}
.kj.kj-workspace .kj-cook-flow > :is(.craft-cook-prep, .kj-quest-banner),
.kj.kj-workspace .kj-cook-flow:has(> :is(.craft-cook-prep, .kj-quest-banner)) > * {
  width: auto;
  float: none;
}
.kj-cook-flow :is(.kj-card, .kj-cook-main, .kj-finish, .kj-steps label > div) { min-width: 0; }
.kj-cook-flow :is(.kj-step-text, .kj-steps, .kj-photo-drop, h2, textarea) { overflow-wrap: anywhere; }
.kj.kj-workspace .kj-cook-topbar { flex-wrap: wrap; }
.kj.kj-workspace .kj-cook-title { flex: 1 1 180px; }
.kj.kj-workspace .kj-cook-topbar .kj-cook-switch { position: static; transform: none; }
.kj.kj-workspace .kj-cook-switch .kj-mode-btn { min-height: 44px !important; }
.kj.kj-workspace .kj-step-stage {
  height: var(--cook-stage-height);
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr) auto;
  gap: 14px;
  padding: 20px;
}
.kj-step-content {
  min-width: 0;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
  overscroll-behavior-y: contain;
  padding-inline-end: 6px;
}
.kj-step-content > :first-child { margin-top: 0; }
.kj-step-content:focus-visible { outline: 2px solid var(--kj-olive); outline-offset: -2px; }
.kj-step-content :is(.kj-timer-row, .kj-stage-imgs) { margin-top: 14px; }
.kj-stage-imgs img { max-width: 100%; }
.kj-process-cam { min-width: 0; max-height: 124px; overflow-y: auto; }
.kj-cam-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.kj-cook-flow :is(.kj-cam-btn, .kj-timer-pill) { max-width: 100%; white-space: normal; }
.kj.kj-workspace .craft-cook-prep[open] {
  height: var(--cook-stage-height);
  max-height: none;
  overflow-y: auto;
  scrollbar-gutter: stable;
}
.kj.kj-workspace .craft-cook-prep summary { min-height: 44px; flex-wrap: wrap; }
.kj.kj-workspace .craft-cook-prep li label { min-height: 44px; }
.kj.kj-workspace .kj-finish {
  grid-template-columns: minmax(0, 1fr);
}
.kj.kj-workspace .kj-finish > :is(article, .kj-session-head, .kj-finish-foot) { grid-area: auto; }
.kj.kj-workspace .kj-cook-main > .kj-card {
  max-height: max(320px, 65dvh);
  overflow-y: auto;
  scrollbar-gutter: stable;
}
@media (min-width: 768px) {
  .kj.kj-workspace .craft-cook-prep ul { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 24px; }
  .kj.kj-workspace .craft-cook-prep li { min-width: 0; }
  .kj.kj-workspace .kj-finish { grid-template-columns: minmax(0, 1fr) minmax(240px, .45fr); align-items: start; }
  .kj.kj-workspace .kj-finish > article { grid-column: 1; }
  .kj.kj-workspace .kj-finish > .kj-session-head { grid-column: 1 / -1; }
  .kj.kj-workspace .kj-finish > .kj-finish-foot { grid-area: 2 / 2; }
}
@media (max-width: 600px) {
  .kj.kj-workspace .kj-step-stage { padding: 16px; }
  .kj.kj-workspace .kj-cook-topbar { gap: 8px; }
  .kj.kj-workspace .kj-cook-topbar .kj-cook-switch { order: 3; width: 100%; justify-content: center; }
  .kj.kj-workspace .kj-cook-title { flex-basis: 120px; }
  .kj.kj-workspace .kj-finish .kj-form-row { grid-template-columns: minmax(0, 1fr); }
}

.kj-choice-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:18px 0 12px}.kj-choice{min-width:0;display:flex;align-items:center;flex-direction:column;gap:7px;padding:10px!important;border:1px solid var(--line,#e4dfd5)!important;border-radius:14px!important;background:var(--paper,#fffdf8)!important;color:inherit}.kj-choice.is-selected{border-color:#c6603d!important;box-shadow:0 0 0 2px #c6603d33}.kj-choice img{width:100%;height:76px;object-fit:cover;border-radius:9px}.kj-choice-emoji{height:76px;display:grid;place-items:center;font-size:36px}.kj-choice strong{font-size:14px;text-wrap:balance}.kj-choice small{font-size:12px;opacity:.7}.kj-custom-toggle{width:100%;padding:12px;border-radius:10px;border:1px solid #d9d6cb;background:#f5f2e9;color:inherit}.kj-custom-toggle[aria-pressed=true]{border-color:#c6603d}.kj-custom-toggle:disabled{opacity:.55;cursor:not-allowed}.kj-custom-form{display:grid;gap:12px;padding:16px 0}.kj-custom-form label{display:grid;gap:6px;font-size:13px}.kj-custom-form input,.kj-custom-form select,.kj-custom-form textarea{width:100%;min-width:0;padding:10px;border:1px solid #d9d6cb;border-radius:9px;background:#fff;color:#193d32;font:inherit;box-sizing:border-box}.kj-choice-detail{margin:14px 0;font-size:13px;line-height:1.7}.kj-choice-detail summary{cursor:pointer;font-weight:600}.kj-choice-detail ul{display:flex;gap:8px 20px;flex-wrap:wrap;padding-left:18px}.kj-choice-detail ol{padding-left:22px}.kj-assessment-error{color:#b0442b;font-size:13px;line-height:1.6}@media(max-width:480px){.kj-choice-grid{gap:7px}.kj-choice{padding:8px 5px!important}.kj-choice strong{font-size:12px}.kj-choice img,.kj-choice-emoji{height:58px}}

.craft-cook-rhythm {
  display: grid;
  grid-template-columns: clamp(54px, 16vw, 88px) minmax(0, 1fr);
  align-items: center;
  gap: 8px;
}

.kj-rhythm-content { min-width: 0; }
.kj-heat-art { display: block; width: 100%; height: auto; pointer-events: none; }
.kj-celebrate-art { display: block; width: min(100px, 26vw); height: auto; pointer-events: none; }
.kj-seal-preview { display: block; width: 100%; max-height: 104px; pointer-events: none; }

.kj-step-next-enter-active, .kj-step-prev-enter-active {
  transition: opacity var(--motion-ui-duration, 200ms) var(--spring-smooth), transform var(--motion-ui-duration, 200ms) var(--spring-smooth);
}

.kj-step-next-enter-from { transform: translateX(8px); }
.kj-step-prev-enter-from { transform: translateX(-8px); }
.kj-step-next-leave-to { transform: translateX(-8px); }
.kj-step-prev-leave-to { transform: translateX(8px); }

@media (prefers-reduced-motion: reduce) {
  .kj-step-next-enter-active, .kj-step-prev-enter-active,
  .kj-step-next-leave-active, .kj-step-prev-leave-active { transition: none; }
}
</style>

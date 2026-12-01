<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { ArrowUpRight, ArrowRight, CalendarDays, Clock3, Users, X, BookmarkPlus, ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { editions, shanghaiDate, dailyEditionFor, recentDailyHistory, editionDraft, diaryFor } from '../dailyContent'

const emit = defineEmits(['collect'])
const today = ref(shanghaiDate())
const archive = ref(false)
const opened = ref(null)
const archiveButton = ref(null)
const viewButton = ref(null)
const closeButton = ref(null)

const current = computed(() => dailyEditionFor(editions, today.value))
const diary = computed(() => diaryFor(today.value))
const isToday = computed(() => current.value?.date === today.value)
const history = computed(() => recentDailyHistory(editions, today.value))
const dateNumber = date => date.slice(8)
const dateMonth = date => `${date.slice(0, 4)} / ${date.slice(5, 7)}`

let ticker
function syncDate() { today.value = shanghaiDate() }
async function showArchive() { archive.value = true; await nextTick(); closeButton.value?.focus() }
async function showEdition(edition) { opened.value = edition; await nextTick(); closeButton.value?.focus() }
async function close() {
  const fromArchive = archive.value
  opened.value = null
  archive.value = false
  await nextTick()
  ;(fromArchive ? archiveButton.value : viewButton.value)?.focus()
}
function keys(event) {
  if (event.key === 'Escape' && (archive.value || opened.value)) { event.stopPropagation(); close() }
  if (event.key === 'Tab' && (archive.value || opened.value)) {
    const nodes = [...document.querySelectorAll('.daily-overlay button:not(:disabled), .daily-overlay a[href]')].filter(el => el.getClientRects().length)
    const first = nodes[0], last = nodes.at(-1)
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
  }
}
function collect() {
  const draft = editionDraft(opened.value)
  opened.value = null
  archive.value = false
  emit('collect', draft)
}
onMounted(() => {
  ticker = setInterval(syncDate, 1000)
  document.addEventListener('visibilitychange', syncDate)
  document.addEventListener('keydown', keys)
})
onBeforeUnmount(() => {
  clearInterval(ticker)
  document.removeEventListener('visibilitychange', syncDate)
  document.removeEventListener('keydown', keys)
})
</script>

<template>
  <div v-if="current" class="daily-slit daily-feature-card" :data-tour="$attrs['data-tour']" role="region" aria-label="今日节气与推荐">
    <button ref="viewButton" type="button" class="daily-slit-main" @click="showEdition(current)">
      <img v-if="current.image" class="daily-slit-photo" :src="current.image" :alt="current.imageAlt" />
      <span class="daily-slit-label">每日精选</span>
      <span class="daily-slit-badge">{{ diary?.term || (isToday ? '今日' : '精选') }}</span>
      <span class="daily-feature-copy"><strong>{{ current.name }}</strong><span>{{ current.headline }}</span><small>{{ current.minutes }} 分钟 · {{ current.servings }}</small></span>
      <span class="daily-slit-go">查看<ChevronRight :size="15" /></span>
    </button>
    <button ref="archiveButton" type="button" class="daily-slit-archive" aria-label="往期精选" title="往期精选" @click="showArchive">
      <CalendarDays :size="15" />
    </button>
  </div>

  <Teleport to="body">
    <Transition name="daily-dialog">
      <div v-if="archive || opened" class="overlay daily-overlay" @click.self="close">
        <section class="modal daily-modal" role="dialog" aria-modal="true" :aria-labelledby="opened ? 'edition-title' : 'archive-title'">
          <button ref="closeButton" class="close" aria-label="关闭精选" @click="close"><X /></button>
          <template v-if="opened">
            <button v-if="archive" class="text-button edition-back" @click="opened = null"><ChevronLeft :size="14" />返回往期</button>
            <div class="eyebrow">{{ opened.date || '每日精选' }}<template v-if="opened.issue"> · 第 {{ opened.issue }} 期</template></div>
            <h2 id="edition-title">{{ opened.name }}</h2>
            <p class="edition-lead">{{ opened.intro }}</p>
            <figure v-if="opened.image" class="edition-image"><img :src="opened.image" :alt="opened.imageAlt" /></figure>
            <div class="edition-meta"><span><Clock3 :size="15" />{{ opened.minutes }} 分钟</span><span><Users :size="15" />{{ opened.servings }}</span><span>{{ opened.tools }}</span></div>
            <section class="edition-reason"><span>为什么选这道</span><p>{{ opened.reason }}</p></section>
            <section v-if="opened.diary" class="edition-culture edition-diary">
              <span>节气日记 · {{ opened.diary.term }}</span>
              <h3>{{ opened.diary.title }}</h3>
              <p>{{ opened.diary.text }}</p>
              <p class="diary-background">{{ opened.diary.background }}</p>
              <a :href="opened.diary.reference.url" target="_blank" rel="noopener noreferrer">{{ opened.diary.reference.title }}<ArrowUpRight :size="13" /></a>
            </section>
            <h3>准备材料</h3>
            <div class="ingredient-line" v-for="[name, amount] in opened.ingredients" :key="name"><span>{{ name }}</span><strong>{{ amount }}</strong></div>
            <h3>一起做饭</h3>
            <ol class="edition-steps"><li v-for="step in opened.steps" :key="step">{{ step }}</li></ol>
            <section class="edition-pairing"><h3>这一餐，怎么搭</h3><p>{{ opened.pairing }}</p></section>
            <section class="edition-culture">
              <span>餐桌小记</span>
              <h3>{{ opened.cultureTitle }}</h3>
              <p>{{ opened.culture }}</p>
              <a v-for="source in opened.references" :key="source.url" :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.title }}<ArrowUpRight :size="13" /></a>
              <small v-if="!opened.references.length">掌勺计划原创餐桌随记</small>
            </section>
            <button class="primary wide" @click="collect"><BookmarkPlus :size="17" />编辑并收藏这道菜<ArrowRight :size="16" /></button>
          </template>
          <template v-else>
            <h2 id="archive-title">往期精选</h2>
            <p class="muted">挑一道合心意的，收进自己的菜谱库。</p>
            <button v-for="edition in history" :key="edition.date + '-' + edition.name" class="edition-archive-row" @click="showEdition(edition)">
              <img v-if="edition.image" class="archive-photo" :src="edition.image" :alt="edition.imageAlt" loading="lazy" />
              <span v-if="edition.date" class="archive-day"><strong>{{ dateNumber(edition.date) }}</strong><small>{{ dateMonth(edition.date) }}</small></span>
              <span v-else class="archive-day" aria-hidden="true"><strong>{{ edition.emoji }}</strong></span>
              <span class="archive-info"><small>{{ edition.theme }}</small><strong>{{ edition.name }}</strong><span>{{ edition.headline }}</span></span>
              <ArrowUpRight :size="19" />
            </button>
            <p v-if="!history.length" class="muted">这是第一期，往后的味道慢慢积攒。</p>
          </template>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.daily-slit-photo { width: 58px; height: 44px; flex: none; object-fit: cover; border-radius: 8px; }
.daily-feature-card { position: relative; display: block; padding: 0; margin-bottom: 24px; min-height: 220px; border-radius: 20px; overflow: hidden; background: #f1e7d5; }
.daily-feature-card .daily-slit-main { display: grid; grid-template-columns: minmax(220px, 42%) 1fr; grid-template-rows: auto auto 1fr auto; column-gap: 30px; row-gap: 10px; width: 100%; padding: 0 32px 0 0; min-height: 240px; text-align: left; white-space: normal; }
.daily-feature-card .daily-slit-photo { grid-row: 1 / 5; width: 100%; height: 260px; border-radius: 0; }
.daily-feature-card .daily-slit-label { padding-top: 24px; font-size: 12px; color: #845235; }
.daily-feature-card .daily-slit-badge { justify-self: start; }
.daily-feature-copy { display: grid; gap: 10px; align-self: start; color: #294d3e; }
.daily-feature-copy strong { font-family: var(--font-serif, serif); font-size: clamp(24px, 3vw, 34px); }
.daily-feature-copy > span { color: #70634f; font-size: 14px; }
.daily-feature-copy small { color: #70634f; font-size: 12px; }
.daily-feature-card .daily-slit-go { padding-bottom: 22px; justify-content: start; }
.daily-feature-card .daily-slit-archive { position: absolute; right: 18px; top: 16px; width: 40px; height: 40px; border-radius: 10px; background: #fff8e9; }
.archive-photo { width: 110px; height: 86px; flex: none; object-fit: cover; border-radius: 12px; }
@media (max-width: 600px) {
  .daily-feature-card { min-height: 0; margin-bottom: 16px; border: 1px solid #e7ddcb; border-radius: 16px; background: #fcf8ef; }
  .daily-feature-card .daily-slit-main { grid-template-columns: 44% minmax(0, 1fr); grid-template-rows: auto auto 44px; column-gap: 14px; row-gap: 7px; min-height: 0; padding: 14px 12px; align-items: center; }
  .daily-feature-card .daily-slit-photo { grid-column: 1; grid-row: 1 / 4; align-self: center; width: 100%; max-width: 100%; height: auto; min-height: 0; margin: 0; border-radius: 11px; object-fit: contain; background: transparent; box-shadow: 0 2px 8px #59452912; }
  .daily-feature-card .daily-slit-label { grid-column: 2; grid-row: 1; justify-self: start; padding: 0 42px 0 0; font-size: 10px; line-height: 1.5; letter-spacing: .04em; }
  .daily-feature-card .daily-slit-badge { grid-column: 2; grid-row: 1; justify-self: end; font-size: 10px; }
  .daily-feature-copy { grid-column: 2; grid-row: 2; align-self: center; min-width: 0; gap: 5px; }
  .daily-feature-copy strong { font-size: 20px; line-height: 1.3; letter-spacing: .02em; }
  .daily-feature-copy > span { display: none; }
  .daily-feature-copy small { font-size: 11px; line-height: 1.4; }
  .daily-feature-card .daily-slit-go { grid-column: 2; grid-row: 3; align-self: center; justify-self: start; min-height: 44px; padding: 0 44px 0 0; color: #51684f; font-size: 11px; }
  .daily-feature-card .daily-slit-archive { top: auto; bottom: 14px; right: 12px; width: 44px; height: 44px; border-radius: 12px; background: #efe8d9; color: #6d725c; }
  .archive-photo { width: 76px; height: 76px; }
  .edition-archive-row { flex-wrap: wrap; gap: 12px; }
  .archive-info { flex: 1; min-width: 140px; }
  .archive-day { order: 3; width: 100%; display: flex; align-items: baseline; gap: 8px; }
  .daily-slit-main { flex-wrap: wrap; }
}
</style>

<script setup>
import { computed, ref, watch } from 'vue'
import { AlertCircle, Check, Globe2, Images, ListChecks } from 'lucide-vue-next'

const props = defineProps({ stage: { type: String, default: '' } })

const stages = [
  { id: 'reading', label: '读取页面', title: '正在读取原文', detail: '连接豆果或小红书，读取菜谱正文。', icon: Globe2 },
  { id: 'extracting', label: '提取结构', title: '正在识别食谱', detail: '辨认菜名、食材与制作步骤。', icon: ListChecks },
  { id: 'images', label: '保存配图', title: '正在保存配图', detail: '下载图片并保存在本地食谱中。', icon: Images }
]
const MIN_STAGE_MS = 560
const RESULT_MS = 420
const stageOrder = stages.map(item => item.id)
const visibleStage = ref('')
const resultState = ref('working')
const activeIndex = computed(() => stageOrder.indexOf(visibleStage.value))
const activeStage = computed(() => stages[activeIndex.value] || stages[0])
const statusTitle = computed(() => resultState.value === 'success'
  ? '采集完成'
  : resultState.value === 'error'
    ? '这次没有采集成功'
    : activeStage.value.title)
const statusDetail = computed(() => resultState.value === 'success'
  ? '正在打开食谱核对页…'
  : resultState.value === 'error'
    ? '正在保留链接，并准备备用提取方式。'
    : activeStage.value.detail)
const icon = computed(() => resultState.value === 'success'
  ? Check
  : resultState.value === 'error'
    ? AlertCircle
    : activeStage.value.icon)

let queue = []
let running = false
let successRequested = false
let failureRequested = false
let resolvers = []

function delay(ms) {
  return new Promise(resolve => window.setTimeout(resolve, ms))
}

function enqueue(stage) {
  if (!stageOrder.includes(stage)) return
  const known = new Set([visibleStage.value, ...queue])
  const latestIndex = Math.max(-1, ...[...known].map(item => stageOrder.indexOf(item)))
  if (!known.has(stage) && stageOrder.indexOf(stage) > latestIndex) queue.push(stage)
  play()
}

function settle() {
  const pending = resolvers
  resolvers = []
  pending.forEach(resolve => resolve())
}

async function play() {
  if (running) return
  running = true
  while (queue.length) {
    const next = queue.shift()
    if (stageOrder.indexOf(next) <= activeIndex.value) continue
    resultState.value = 'working'
    visibleStage.value = next
    await delay(MIN_STAGE_MS)
  }

  if (successRequested) {
    resultState.value = 'success'
    await delay(RESULT_MS)
    settle()
  } else if (failureRequested) {
    resultState.value = 'error'
    await delay(RESULT_MS)
    settle()
  }
  running = false
  if (queue.length) play()
}

function finish() {
  successRequested = true
  const known = new Set([visibleStage.value, ...queue])
  for (const stage of stageOrder) {
    if (!known.has(stage)) queue.push(stage)
  }
  const settled = new Promise(resolve => resolvers.push(resolve))
  play()
  return settled
}

function fail() {
  failureRequested = true
  const settled = new Promise(resolve => resolvers.push(resolve))
  play()
  return settled
}

watch(() => props.stage, stage => {
  if (!stage) {
    visibleStage.value = ''
    queue = []
    resultState.value = 'working'
    successRequested = false
    failureRequested = false
    return
  }
  enqueue(stage)
}, { immediate: true, flush: 'sync' })

defineExpose({ finish, fail })
</script>

<template>
  <section class="import-progress-panel" :class="`is-${resultState}`" role="status" aria-live="polite" aria-atomic="true">
    <div class="import-progress-main">
      <div class="import-progress-emblem" :class="`is-${visibleStage || 'reading'}`">
        <span class="import-progress-ring"></span>
        <Transition name="import-progress-icon" mode="out-in">
          <component :is="icon" :key="resultState + visibleStage" :size="25" :stroke-width="1.8" class="import-progress-icon" />
        </Transition>
      </div>
      <div class="import-progress-copy">
        <div class="import-progress-kicker">
          <span class="import-live-dot" v-if="resultState === 'working'"></span>
          <span>{{ resultState === 'success' ? '✓ 已完成' : resultState === 'error' ? '采集受阻' : '正在采集' }}</span>
          <span v-if="resultState === 'working'" class="import-progress-count">{{ String(activeIndex + 1).padStart(2, '0') }} / 03</span>
        </div>
        <Transition name="import-stage-copy" mode="out-in">
          <div :key="resultState + visibleStage" class="import-progress-message">
            <h3>{{ statusTitle }}</h3>
            <p>{{ statusDetail }}</p>
          </div>
        </Transition>
      </div>
    </div>

    <div class="import-progress-steps" :class="{ 'has-result': resultState !== 'working' }" :aria-valuenow="resultState === 'success' ? 3 : activeIndex + 1" aria-valuemin="1" aria-valuemax="3" role="progressbar" :aria-label="`采集阶段：${statusTitle}`">
      <span class="import-progress-track"><span :style="{ width: resultState === 'success' ? '100%' : `${Math.max(0, activeIndex) * 50}%` }"></span></span>
      <div v-for="(item, index) in stages" :key="item.id" class="import-progress-step" :class="{ current: resultState === 'working' && index === activeIndex, complete: resultState === 'success' || index < activeIndex, failed: resultState === 'error' && index === activeIndex }">
        <span class="import-progress-marker">
          <Check v-if="resultState === 'success' || index < activeIndex" :size="13" :stroke-width="2.5" />
          <span v-else>{{ String(index + 1).padStart(2, '0') }}</span>
        </span>
        <span class="import-progress-label">{{ item.label }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.import-progress-panel {
  --progress-ink: #2e5945;
  --progress-muted: #7e897d;
  --progress-line: #dce3d7;
  margin: 14px 0 2px;
  padding: 20px 20px 17px;
  border: 1px solid #dfe5d8;
  border-radius: 10px;
  background: #f7f8f2;
  color: var(--progress-ink);
  overflow: hidden;
}
.import-progress-main {
  display: flex;
  align-items: center;
  gap: 15px;
  min-height: 70px;
}
.import-progress-emblem {
  position: relative;
  display: grid;
  place-items: center;
  flex: 0 0 58px;
  width: 58px;
  height: 58px;
  border-radius: 50%;
  background: #e8eee3;
  color: #416d50;
}
.import-progress-ring {
  position: absolute;
  inset: -5px;
  border: 1px solid #cbd7c5;
  border-top-color: #4f7d58;
  border-radius: 50%;
  animation: import-ring 2.8s linear infinite;
}
.import-progress-icon { position: relative; z-index: 1; }
.import-progress-copy { flex: 1; min-width: 0; }
.import-progress-kicker {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 4px;
  color: #728073;
  font-size: 10px;
  font-weight: 650;
}
.import-live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #bf7951;
  box-shadow: 0 0 0 3px #bf79511c;
  animation: import-pulse 1.5s ease-in-out infinite;
}
.import-progress-count {
  margin-left: auto;
  color: #8a9588;
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}
.import-progress-message h3 {
  margin: 0;
  color: #283d31;
  font-size: 16px;
  line-height: 1.45;
}
.import-progress-message p {
  margin: 3px 0 0;
  color: var(--progress-muted);
  font-size: 11px;
  line-height: 1.55;
}
.import-progress-steps {
  position: relative;
  display: flex;
  justify-content: space-between;
  margin: 17px 0 0;
  padding: 0 5px;
}
.import-progress-track {
  position: absolute;
  top: 12px;
  right: 16.6667%;
  left: 16.6667%;
  height: 2px;
  background: var(--progress-line);
}
.import-progress-track span {
  display: block;
  height: 100%;
  background: #6e9165;
  transition: width .5s ease;
}
.import-progress-step {
  position: relative;
  z-index: 1;
  display: grid;
  justify-items: center;
  gap: 6px;
  width: 33.333%;
  color: #929c90;
  font-size: 10px;
  transition: color .25s ease;
}
.import-progress-marker {
  display: grid;
  place-items: center;
  width: 25px;
  height: 25px;
  border: 1px solid #d7dfd2;
  border-radius: 50%;
  background: #f7f8f2;
  color: #899487;
  font-size: 9px;
  font-variant-numeric: tabular-nums;
  transition: background .3s ease, border-color .3s ease, color .3s ease, transform .3s ease;
}
.import-progress-step.current { color: #355b41; font-weight: 700; }
.import-progress-step.current .import-progress-marker {
  border-color: #64865d;
  background: #e6ede0;
  color: #355b41;
  box-shadow: 0 0 0 4px #6e91651c;
  transform: scale(1.05);
  animation: import-marker-pulse 1.5s ease-in-out infinite;
}
.import-progress-step.complete { color: #64805b; }
.import-progress-step.complete .import-progress-marker { border-color: #6e9165; background: #6e9165; color: #fff; }
.import-progress-panel.is-success { border-color: #cdddc7; background: #f4f8f0; }
.import-progress-panel.is-success .import-progress-emblem { background: #e1eddc; color: #3d7045; }
.import-progress-panel.is-success .import-progress-ring { animation: none; border-color: #9eb695; }
.import-progress-panel.is-success .import-progress-track span { background: #668c5d; }
.import-progress-panel.is-error { border-color: #ead8ce; background: #fbf5f0; }
.import-progress-panel.is-error .import-progress-emblem { background: #f5e8df; color: #a75a3e; }
.import-progress-panel.is-error .import-progress-ring { animation: none; border-color: #d9ad9c; }
.import-progress-panel.is-error .import-progress-step.failed { color: #a75a3e; }
.import-progress-panel.is-error .import-progress-step.failed .import-progress-marker { border-color: #d6a78f; background: #f6e8df; color: #a75a3e; }
.import-progress-icon-enter-active, .import-progress-icon-leave-active { transition: opacity .16s ease, transform .16s ease; }
.import-progress-icon-enter-from { opacity: 0; transform: scale(.8); }
.import-progress-icon-leave-to { opacity: 0; transform: scale(1.1); }
.import-stage-copy-enter-active, .import-stage-copy-leave-active { transition: opacity .18s ease, transform .18s ease; }
.import-stage-copy-enter-from { opacity: 0; transform: translateY(5px); }
.import-stage-copy-leave-to { opacity: 0; transform: translateY(-4px); }
@keyframes import-ring { to { transform: rotate(360deg); } }
@keyframes import-pulse { 50% { opacity: .45; transform: scale(.83); } }
@keyframes import-marker-pulse { 50% { box-shadow: 0 0 0 6px #6e916510; } }
@media (max-width: 650px) {
  .import-progress-panel { margin-top: 10px; padding: 17px 15px 15px; }
  .import-progress-main { gap: 12px; min-height: 64px; }
  .import-progress-emblem { flex-basis: 50px; width: 50px; height: 50px; }
  .import-progress-message h3 { font-size: 15px; }
  .import-progress-message p { font-size: 10px; }
  .import-progress-step { gap: 5px; font-size: 9px; }
}
</style>

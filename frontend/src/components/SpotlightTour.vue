<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { SPOTLIGHT_STEPS } from '../onboarding'

const props = defineProps({ page: { type: String, required: true } })
const emit = defineEmits(['dismiss', 'mute-all'])

const steps = ref([])
const index = ref(0)
const dismissed = ref(false)
const card = ref(null)
const ringStyle = ref(null)
const cardStyle = ref({})
const active = computed(() => steps.value[index.value])
let target
let frame
let discoveryTimer
let mutations
let sizes
let previousFocus

function visibleTarget(selector) {
  return [...document.querySelectorAll(selector)].find(element => {
    if (element.closest('[hidden], [inert], [aria-hidden="true"]')) return false
    if (element.checkVisibility && !element.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return false
    const { width, height } = element.getBoundingClientRect()
    const style = getComputedStyle(element)
    return width > 0 && height > 0 && style.visibility === 'visible'
  })
}

function position() {
  if (!target?.isConnected) return
  const rect = target.getBoundingClientRect()
  const viewportWidth = document.documentElement.clientWidth
  const viewportHeight = window.innerHeight
  const gap = 12
  const padding = 6
  const left = Math.max(0, rect.left - padding)
  const top = Math.max(0, rect.top - padding)
  const right = Math.min(viewportWidth, rect.right + padding)
  const bottom = Math.min(viewportHeight, rect.bottom + padding)
  ringStyle.value = right > left && bottom > top
    ? { left: left + 'px', top: top + 'px', width: right - left + 'px', height: bottom - top + 'px' }
    : null

  const width = Math.min(360, viewportWidth - gap * 2)
  const above = Math.min(viewportHeight, top) - gap * 2
  const below = viewportHeight - Math.max(0, bottom) - gap * 2
  const measuredHeight = card.value?.scrollHeight || 210
  const placeBelow = below >= measuredHeight || below >= above
  const space = placeBelow ? below : above
  const maxHeight = Math.min(viewportHeight - gap * 2, Math.max(136, space))
  const height = Math.min(measuredHeight, maxHeight)
  const x = Math.max(gap, Math.min((rect.left + rect.right - width) / 2, viewportWidth - width - gap))
  const y = placeBelow ? bottom + gap : top - gap - height
  if (viewportWidth <= 480) {
    cardStyle.value = {}
    return
  }
  cardStyle.value = {
    width: width + 'px', maxHeight: maxHeight + 'px', left: x + 'px',
    top: Math.max(gap, Math.min(y, viewportHeight - height - gap)) + 'px',
  }
}

function refresh() {
  frame = undefined
  if (dismissed.value) return
  const current = active.value?.selector
  const configured = Object.hasOwn(SPOTLIGHT_STEPS, props.page) ? SPOTLIGHT_STEPS[props.page] : []
  const available = configured.flatMap(step => {
    const element = visibleTarget(step.selector)
    return element ? [{ ...step, element }] : []
  })
  const currentIndex = available.findIndex(step => step.selector === current)
  index.value = currentIndex < 0 ? Math.min(index.value, Math.max(0, available.length - 1)) : currentIndex
  steps.value = available
  showTarget()
}

function scheduleRefresh() {
  if (discoveryTimer === undefined && frame === undefined) frame = requestAnimationFrame(refresh)
}

function showTarget() {
  const element = active.value?.element
  if (element !== target) {
    sizes.disconnect()
    target = element
    if (!target) {
      ringStyle.value = null
      return
    }
    sizes.observe(target)
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'center' })
    const stepTarget = target
    nextTick(() => {
      if (target !== stepTarget || dismissed.value || !card.value) return
      sizes.observe(card.value)
      position()
      card.value.focus({ preventScroll: true })
    })
  }
  position()
}

function move(offset) {
  index.value += offset
  showTarget()
}

function close(eventName = 'dismiss') {
  dismissed.value = true
  steps.value = []
  showTarget()
  if (previousFocus?.isConnected) previousFocus.focus({ preventScroll: true })
  emit(eventName)
}

function handleKeydown(event) {
  if (!active.value || dismissed.value) return
  if (event.key === 'Escape') {
    event.preventDefault()
    close()
  }
  if (event.key !== 'Tab' || !card.value) return
  const buttons = [...card.value.querySelectorAll('button')]
  const first = buttons[0]
  const last = buttons.at(-1)
  const focused = document.activeElement
  if (event.shiftKey ? focused === first || !buttons.includes(focused) : focused === last || !card.value.contains(focused)) {
    event.preventDefault()
    const next = event.shiftKey ? last : first
    next?.focus()
  }
}

function discoverPage() {
  clearTimeout(discoveryTimer)
  if (frame !== undefined) cancelAnimationFrame(frame)
  frame = undefined
  discoveryTimer = setTimeout(() => {
    discoveryTimer = undefined
    refresh()
  }, 120)
}

watch(() => props.page, () => {
  dismissed.value = false
  steps.value = []
  index.value = 0
  showTarget()
  discoverPage()
}, { flush: 'post' })

onMounted(() => {
  previousFocus = document.activeElement
  sizes = new ResizeObserver(scheduleRefresh)
  mutations = new MutationObserver(records => {
    if (records.some(record => !record.target.closest?.('.spotlight-layer'))) scheduleRefresh()
  })
  mutations.observe(document.body, { subtree: true, childList: true, attributes: true,
    attributeFilter: ['class', 'style', 'hidden', 'aria-hidden', 'inert', 'data-tour'] })
  window.addEventListener('resize', scheduleRefresh)
  window.addEventListener('scroll', scheduleRefresh, true)
  window.addEventListener('keydown', handleKeydown)
  nextTick(discoverPage)
})

onBeforeUnmount(() => {
  clearTimeout(discoveryTimer)
  mutations.disconnect()
  sizes.disconnect()
  if (frame !== undefined) cancelAnimationFrame(frame)
  window.removeEventListener('resize', scheduleRefresh)
  window.removeEventListener('scroll', scheduleRefresh, true)
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <Teleport to="body">
    <div v-if="active && !dismissed" class="spotlight-layer">
      <div v-if="ringStyle" class="spotlight-ring" :style="ringStyle" aria-hidden="true"></div>
      <div v-else class="spotlight-shade" aria-hidden="true"></div>
      <section ref="card" class="spotlight-card" :style="cardStyle" role="dialog" aria-modal="true"
        :aria-label="active.title" tabindex="-1">
        <div :key="active.selector" class="spotlight-step">
          <span class="spotlight-count" :aria-label="`第 ${index + 1} 步，共 ${steps.length} 步`">{{ index + 1 }} / {{ steps.length }}</span>
          <h2>{{ active.title }}</h2>
          <p>{{ active.body }}</p>
        </div>
        <footer class="spotlight-actions">
          <button type="button" class="text-button spotlight-mute" @click="close('mute-all')">不再提示</button>
          <button type="button" class="text-button" @click="close()">跳过</button>
          <button v-if="index > 0" type="button" class="secondary" @click="move(-1)">上一步</button>
          <button v-if="index < steps.length - 1" type="button" class="primary" @click="move(1)">下一步</button>
          <button v-else type="button" class="primary" @click="close()">完成本页</button>
        </footer>
      </section>
    </div>
  </Teleport>
</template>

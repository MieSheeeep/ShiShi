<script setup>
import { computed } from 'vue'
import { Compass, X } from 'lucide-vue-next'
import { PAGE_GUIDES } from '../onboarding'

const props = defineProps({
  page: { type: String, required: true },
})
const emit = defineEmits(['dismiss', 'mute-all'])

const guide = computed(() => PAGE_GUIDES[props.page] || null)
</script>

<template>
  <aside v-if="guide" class="page-guide-banner" role="region" :aria-label="guide.title">
    <div class="page-guide-head">
      <div class="page-guide-title">
        <span class="page-guide-badge"><Compass :size="13" /> 首次来到此页 · 新手讲解</span>
        <h2>{{ guide.title }}</h2>
        <p>{{ guide.subtitle }}</p>
      </div>
      <button type="button" class="page-guide-close" aria-label="收起本页讲解" @click="emit('dismiss')">
        <X :size="16" />
      </button>
    </div>
    <ul class="page-guide-tips">
      <li v-for="(tip, idx) in guide.tips" :key="idx">{{ tip }}</li>
    </ul>
    <div class="page-guide-actions">
      <button type="button" class="primary page-guide-ok" @click="emit('dismiss')">知道了</button>
      <button type="button" class="text-button" @click="emit('mute-all')">不再提示所有讲解</button>
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { buildKeepsakePreface, keepsakeHeroSubtitle } from '../keepsakeNarrative.js'

const props = defineProps({
  meals: { type: Number, default: 0 },
  dishes: { type: Number, default: 0 },
  cookedDays: { type: Number, default: 0 },
  monthLabel: String,
  levelTitle: String,
  stars: { type: Number, default: 0 },
  posterBusy: Boolean,
  hasMonthRecords: Boolean,
})
defineEmits(['poster', 'cook'])

const preface = computed(() => buildKeepsakePreface(props))
</script>

<template>
  <section class="keepsake-hero" data-tour="keepsake-hero">
    <div class="keepsake-copy">
      <p class="keepsake-eyebrow">味觉手账</p>
      <h2>{{ preface.headline }}</h2>
      <p class="keepsake-body">{{ keepsakeHeroSubtitle(meals) }}</p>
    </div>
    <div class="keepsake-side">
      <div class="keepsake-metrics">
        <div><strong>{{ meals }}</strong><span>累计餐次</span></div>
        <div><strong>{{ dishes }}</strong><span>尝试菜品</span></div>
        <div><strong>{{ cookedDays }}</strong><span>本月开火</span></div>
      </div>
      <div class="keepsake-bar">
        <span class="keepsake-seal">{{ levelTitle || preface.sealText }} · {{ stars }} 星</span>
        <button v-if="hasMonthRecords" type="button" class="kj-primary keepsake-action" :disabled="posterBusy" @click="$emit('poster')">
          {{ posterBusy ? '生成中…' : '生成本月食光海报' }}
        </button>
        <button v-else-if="meals === 0" type="button" class="kj-primary keepsake-action" @click="$emit('cook')">
          去厨房做第一顿饭
        </button>
      </div>
    </div>
  </section>
</template>

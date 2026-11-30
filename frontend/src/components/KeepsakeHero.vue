<script setup>
import { computed } from 'vue'
import { buildKeepsakePreface, keepsakeHeroSubtitle } from '../keepsakeNarrative.js'
import KitchenArtwork from './KitchenArtwork.vue'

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
      <p class="keepsake-eyebrow">{{ preface.eyebrow }}</p>
      <h2>{{ preface.headline }}</h2>
      <p class="keepsake-body">{{ keepsakeHeroSubtitle(meals) }}</p>
    </div>
    <div class="keepsake-details">
      <div class="keepsake-summary">
        <div class="keepsake-meta">
          <span class="keepsake-seal">{{ levelTitle || preface.sealText }} · {{ stars }} 星</span>
          <p class="keepsake-stats">{{ meals }} 餐 · {{ dishes }} 道菜 · {{ cookedDays }} 天</p>
        </div>
        <button v-if="hasMonthRecords" type="button" class="kj-primary keepsake-action" :disabled="posterBusy" @click="$emit('poster')">
          {{ posterBusy ? '生成中…' : '生成本月食光海报' }}
        </button>
        <button v-else-if="meals === 0" type="button" class="kj-primary keepsake-action" @click="$emit('cook')">
          去厨房做第一顿饭
        </button>
      </div>
      <KitchenArtwork class="keepsake-art" :scene="meals > 0 ? 'pot' : 'journal'" :state="meals > 0 ? 'warming' : 'invite'" />
    </div>
  </section>
</template>

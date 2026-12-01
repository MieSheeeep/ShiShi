<script setup>
import { computed } from 'vue'
import { Download } from 'lucide-vue-next'
import { buildKeepsakePreface, keepsakeHeroSubtitle } from '../keepsakeNarrative.js'
import KeepsakeStillLife from './KeepsakeStillLife.vue'

const props = defineProps({
  meals: { type: Number, default: 0 },
  dishes: { type: Number, default: 0 },
  cookedDays: { type: Number, default: 0 },
  monthLabel: String,
  levelTitle: String,
  stars: { type: Number, default: 0 },
  posterBusy: Boolean,
  hasMonthRecords: Boolean,
  photos: { type: Array, default: () => [] },
})
defineEmits(['poster', 'cook'])

const preface = computed(() => buildKeepsakePreface(props))
</script>

<template>
  <section class="keepsake-hero" data-tour="keepsake-hero">
    <div class="keepsake-copy">
      <p class="keepsake-eyebrow">味觉手账</p>
      <p class="keepsake-month">{{ monthLabel }}</p>
      <h2>{{ meals ? '这一月的厨房记忆' : '从第一顿饭开始记录' }}</h2>
      <p class="keepsake-body">{{ keepsakeHeroSubtitle(meals) }}</p>
    </div>
    <div class="keepsake-visual">
      <div v-if="photos.length" class="keepsake-photo-grid">
        <img v-for="photo in photos.slice(0, 3)" :key="photo.url" :src="photo.url" :alt="photo.name + '下厨照片'" />
      </div>
      <KeepsakeStillLife v-else />
      <span class="keepsake-visual-caption">{{ photos.length ? '这一月，亲手做过的味道' : '把平常的一餐，留成自己的回忆' }}</span>
    </div>
    <div class="keepsake-side">
      <div class="keepsake-metrics">
        <div><strong>{{ meals }}</strong><span>累计餐次</span></div>
        <div><strong>{{ dishes }}</strong><span>尝试菜品</span></div>
        <div><strong>{{ cookedDays }}</strong><span>本月开火</span></div>
      </div>
      <div class="keepsake-bar">
        <span class="keepsake-seal">{{ levelTitle || preface.sealText }} · {{ stars }} 星</span>
        <button type="button" class="secondary keepsake-export" :disabled="posterBusy" title="导出当前所选月份的食光卡片" @click="$emit('poster')">
          <Download :size="16" />{{ posterBusy ? '生成中…' : '导出食光卡片' }}
        </button>
        <button v-if="meals === 0" type="button" class="kj-primary keepsake-action" @click="$emit('cook')">
          去厨房做第一顿饭
        </button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.keepsake-hero { position: relative; display: grid; grid-template-columns: 1.05fr 1fr; gap: 22px 38px; padding: clamp(24px, 4vw, 48px); overflow: hidden; background: #f6eddd; border: 1px solid #e1d4bd; border-radius: 24px; }
.keepsake-copy { align-self: center; min-width: 0; }
.keepsake-month { margin: 0 0 14px; color: #786e5c; font-size: 13px; letter-spacing: .08em; }
.keepsake-hero h2 { max-width: 13em; font-size: clamp(28px, 3vw, 42px); line-height: 1.35; color: #234737; }
.keepsake-hero .keepsake-body { max-width: 32em; color: #726653; font-size: 14px; }
.keepsake-visual { grid-column: 2; grid-row: 1 / 3; position: relative; display: flex; flex-direction: column; justify-content: center; min-width: 0; padding: 15px; border-radius: 120px 120px 20px 20px; background: #294d3e; }
.keepsake-visual > svg { width: 100%; max-height: 300px; }
.keepsake-visual-caption { display: block; padding: 10px 6px 4px; color: #eddfbf; text-align: center; font-size: 12px; letter-spacing: .08em; }
.keepsake-photo-grid { display: grid; grid-template-columns: 1.25fr 1fr; gap: 8px; height: 280px; overflow: hidden; border-radius: 110px 110px 9px 9px; }
.keepsake-photo-grid img { width: 100%; height: 100%; min-height: 0; object-fit: cover; }
.keepsake-photo-grid img:first-child { grid-row: span 2; }
.keepsake-photo-grid img:nth-child(2):last-child { grid-row: span 2; }
.keepsake-photo-grid img:only-child { grid-column: span 2; }
.keepsake-hero .keepsake-side { min-width: 0; border: 0; padding: 0; }
.keepsake-metrics { display: grid; grid-template-columns: repeat(3, 1fr); padding: 17px 0; border-top: 1px solid #daccb4; border-bottom: 1px solid #daccb4; }
.keepsake-metrics div { display: grid; gap: 5px; }
.keepsake-metrics strong { color: #234737; font-family: Georgia, serif; font-size: 30px; font-weight: 400; }
.keepsake-metrics span { color: #796c59; font-size: 12px; }
.keepsake-bar { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; padding-top: 17px; }
.keepsake-export { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; padding: 10px 14px; border: 1px solid #d4d8cc; border-radius: 10px; background: #fffdf7; color: #294d3e; font-size: 13px; font-weight: 600; box-shadow: none; }
.keepsake-hero .keepsake-bar .keepsake-seal { padding: 6px 10px; border: 1px solid #d8c6a7; background: #eee0c6; color: #5e4933; box-shadow: none; font-size: 12px; }
@media (max-width: 700px) {
  .keepsake-hero { grid-template-columns: minmax(0, 1fr); gap: 20px; border-radius: 18px; }
  .keepsake-visual { grid-column: 1; grid-row: 2; border-radius: 70px 70px 14px 14px; }
  .keepsake-visual > svg { max-height: 210px; }
  .keepsake-photo-grid { height: 220px; border-radius: 60px 60px 8px 8px; }
}
</style>

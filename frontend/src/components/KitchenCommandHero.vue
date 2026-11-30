<script setup>
import { ChefHat, Flame, Plus, Sparkles } from 'lucide-vue-next'
import KitchenArtwork from './KitchenArtwork.vue'

const props = defineProps({
  nickname: { type: String, required: true },
  levelTitle: { type: String, required: true },
  stars: { type: Number, required: true },
  meals: { type: Number, required: true },
  pantryCount: { type: Number, required: true },
  recipeCount: { type: Number, required: true },
  recipeCue: { type: Number, default: 0 },
  draftDishName: { type: String, default: '' },
})
const emit = defineEmits(['import', 'tonight', 'quest', 'resume-cooking', 'starter'])
const hour = new Date().getHours()
const greeting = hour < 11 ? '早安' : hour < 18 ? '午安' : '晚上好'

function pickTonight() {
  emit(props.recipeCount < 2 ? 'starter' : 'tonight')
}
</script>

<template>
  <section class="kitchen-command-hero art-sample" data-tour="command-hero" aria-labelledby="command-title">
    <div class="kitchen-command-main">
      <h1 id="command-title">今日掌勺台</h1>
      <p class="kitchen-command-greeting">{{ greeting }}，{{ nickname }}，今天想掌什么勺？</p>
      <ul class="kitchen-command-stats">
        <li>{{ levelTitle }} · {{ stars }} 星</li>
        <li>累计 {{ meals }} 餐</li>
        <li>冰箱 {{ pantryCount }} 种食材</li>
      </ul>
      <div class="kitchen-command-actions">
        <button type="button" class="primary" data-tour="import-btn" @click="emit('import')">
          <Plus :size="17" aria-hidden="true" /> 导入食谱
        </button>
        <button v-if="draftDishName" type="button" class="secondary kitchen-command-resume" @click="emit('resume-cooking')">
          <Flame :size="16" aria-hidden="true" /> <span>继续掌勺：{{ draftDishName }}</span>
        </button>
        <button v-else type="button" class="secondary" data-tour="tonight-btn" @click="pickTonight">
          <Sparkles :size="16" aria-hidden="true" /> 今晚吃什么
        </button>
        <button type="button" class="secondary" @click="emit('quest')">
          <ChefHat :size="16" aria-hidden="true" /> 去厨房闯关
        </button>
      </div>
    </div>
    <div class="kitchen-command-art" aria-hidden="true">
      <KitchenArtwork :key="recipeCue" class="home-command-art" :cue="recipeCue ? 'drop' : ''" />
    </div>
  </section>
</template>

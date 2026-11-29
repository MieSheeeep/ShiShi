<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  ingredients: { type: Array, default: () => [] },
  stepDoneCount: { type: Number, default: 0 },
  stepTotalCount: { type: Number, default: 0 },
  hasNoteOrPhoto: Boolean,
})

const stages = ['① 备料核对', '② 沉浸掌勺', '③ 出锅封存']
const checkedIds = ref([])
watch(() => JSON.stringify(props.ingredients.map(item => item.id)), () => {
  checkedIds.value = []
})

const prepProgress = computed(() => props.ingredients.length
  ? checkedIds.value.length / props.ingredients.length
  : 1)
const stepProgress = computed(() => props.stepTotalCount > 0
  ? Math.min(1, Math.max(0, props.stepDoneCount / props.stepTotalCount))
  : 1)
const currentStage = computed(() => {
  const cookingStarted = prepProgress.value === 1 || props.stepDoneCount > 0
  if (stepProgress.value === 1 && (cookingStarted || props.hasNoteOrPhoto)) return 2
  if (cookingStarted) return 1
  return 0
})
const progress = computed(() => {
  if (currentStage.value === 2) return props.hasNoteOrPhoto ? 100 : 67
  if (currentStage.value === 1) return Math.round((1 + stepProgress.value) * 100 / 3)
  return Math.round(prepProgress.value * 100 / 3)
})
</script>

<template>
  <section class="prep-check" aria-label="做饭节奏">
    <ol class="rhythm">
      <li
        v-for="(stage, index) in stages"
        :key="stage"
        :aria-current="index === currentStage ? 'step' : undefined"
      >{{ stage }}</li>
    </ol>
    <progress :value="progress" max="100" aria-label="做饭进度" />
    <details v-if="ingredients.length" open>
      <summary>备料核对 <span>{{ checkedIds.length }}/{{ ingredients.length }}</span></summary>
      <ul class="ingredients">
        <li v-for="ingredient in ingredients" :key="ingredient.id">
          <label>
            <input v-model="checkedIds" type="checkbox" :value="ingredient.id">
            <span>{{ ingredient.name }} <small>{{ ingredient.amount }}</small></span>
          </label>
        </li>
      </ul>
      <div aria-live="polite">
        <span v-if="prepProgress === 1" class="ready">材料齐备，可以开火</span>
      </div>
    </details>
  </section>
</template>

<style scoped>
.prep-check { color: #563a2b; }
.rhythm {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 0;
  padding: 0;
  list-style: none;
  text-align: center;
  font-size: clamp(.75rem, 3.3vw, .95rem);
}
.rhythm li { padding: .45rem .15rem; border-radius: .55rem; }
.rhythm [aria-current="step"] { background: #f6e3cd; color: #793b24; font-weight: 700; }
progress { width: 100%; height: .4rem; accent-color: #a04b33; }
summary { min-height: 44px; padding-block: .65rem; cursor: pointer; }
summary span { margin-inline-start: .4rem; }
.ingredients { list-style: none; margin: 0; padding: 0; }
.ingredients label { display: flex; align-items: center; gap: .6rem; min-height: 44px; cursor: pointer; }
.ingredients input { width: 1.15rem; height: 1.15rem; accent-color: #8f452d; }
.ingredients input:checked + span { text-decoration: line-through; animation: check-pop 260ms ease-out; }
.ingredients small { margin-inline-start: .25rem; }
.ready { display: inline-block; margin-top: .5rem; padding: .35rem .65rem; border-radius: 999px; background: #f5e5bd; }
@keyframes check-pop {
  45% { transform: scale(1.09); }
  75% { transform: scale(.98); }
}
@media (prefers-reduced-motion: reduce) {
  .ingredients input:checked + span { animation: none; }
}
</style>

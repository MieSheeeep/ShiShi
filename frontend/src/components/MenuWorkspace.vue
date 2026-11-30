<script setup>
import { computed, ref, watch } from 'vue'
import MenuReview from './MenuReview.vue'
import { menuRecipes } from '../menuSelection'
const props = defineProps({ recipes: Array, selected: Array, busy: Boolean, hasList: Boolean, initialTab: { type: String, default: 'choose' } })
const emit = defineEmits(['toggle', 'remove', 'generate', 'detail', 'shopping', 'browse', 'match'])
const tab = ref(props.initialTab)
watch(() => props.initialTab, value => { tab.value = value })
const query = ref('')
const page = ref(1)
const filtered = computed(() => props.recipes.filter(recipe => recipe.name.includes(query.value.trim())))
const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / 6)))
const visible = computed(() => filtered.value.slice((page.value - 1) * 6, page.value * 6))
const chosen = computed(() => menuRecipes(props.recipes, props.selected))
watch(query, () => { page.value = 1 })
watch(pages, count => { page.value = Math.min(page.value, count) })
</script>
<template>
  <section class="menu-workspace">
    <header class="menu-workspace-heading"><h1>菜单与采购</h1><button v-if="hasList" class="secondary" @click="emit('shopping')">查看采购清单</button></header>
    <div class="menu-workspace-tabs" role="group" aria-label="采购步骤">
      <button :aria-pressed="tab === 'choose'" @click="tab = 'choose'">1 选择食谱</button>
      <button :aria-pressed="tab === 'review'" @click="tab = 'review'">2 确认菜单（{{ chosen.length }}）</button>
    </div>
    <template v-if="tab === 'choose'">
      <label class="menu-search">搜索要做的菜<input v-model="query" placeholder="搜索菜名" /></label>
      <div class="menu-picker-grid">
        <article v-for="recipe in visible" :key="recipe.id" class="menu-picker-card">
          <button class="menu-picker-info" @click="emit('detail', recipe)"><img v-if="recipe.cover" :src="recipe.cover" :alt="recipe.name" /><span v-else class="menu-picker-emoji">{{ recipe.emoji || '🍲' }}</span><strong>{{ recipe.name }}</strong><small>{{ recipe.ingredients.length }} 项食材 · {{ recipe.minutes || '未注明' }} 分钟</small></button>
          <button class="secondary" :aria-pressed="selected.includes(recipe.id)" @click="emit('toggle', recipe.id)">{{ selected.includes(recipe.id) ? '✓ 已选，点击移除' : '选入菜单' }}</button>
        </article>
      </div>
      <p v-if="!filtered.length">没有匹配的食谱。<button class="text-button" @click="emit('browse')">去首页导入食谱</button></p>
      <div v-if="pages > 1" class="menu-picker-pages"><button class="secondary" :disabled="page === 1" @click="page--">上一页</button><span>{{ page }} / {{ pages }}</span><button class="secondary" :disabled="page === pages" @click="page++">下一页</button></div>
      <footer class="menu-picker-footer"><span>已选 {{ chosen.length }} 道菜</span><button class="primary" :disabled="!chosen.length" @click="tab = 'review'">确认本次菜单</button></footer>
    </template>
    <MenuReview v-else :recipes="chosen" :busy="busy" :has-list="hasList" @remove="emit('remove', $event)" @browse="tab = 'choose'" @match="emit('match')" @generate="emit('generate')" @detail="emit('detail', $event)" @shopping="emit('shopping')" />
  </section>
</template>
<style scoped>
.menu-workspace-heading, .menu-picker-footer, .menu-picker-pages { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.menu-workspace-heading h1 { font-size: 28px; margin: 0; }
.menu-workspace-tabs { display: flex; gap: 8px; margin: 20px 0; }
.menu-workspace-tabs button { padding: 10px 14px; border-radius: 10px; background: #eee9df; }
.menu-workspace-tabs button[aria-pressed=true] { background: #294d3e; color: #fff8e7; }
.menu-search { display: grid; gap: 8px; margin-bottom: 18px; font-size: 12px; color: var(--muted); }
.menu-picker-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.menu-picker-card { display: grid; gap: 12px; padding: 12px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.menu-picker-info { display: grid; text-align: left; gap: 8px; min-width: 0; }
.menu-picker-info img, .menu-picker-emoji { width: 100%; height: 125px; object-fit: cover; border-radius: 9px; }
.menu-picker-emoji { display: grid; place-items: center; background: #f1eadc; font-size: 44px; }
.menu-picker-info small { color: var(--muted); font-size: 11px; }
.menu-picker-info strong { overflow-wrap: anywhere; }
.menu-picker-card .secondary { white-space: normal; font-size: 12px; }
.menu-picker-pages { justify-content: center; margin-top: 20px; font-size: 12px; }
.menu-picker-footer { margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--border); }
@media (max-width: 700px) { .menu-picker-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; } .menu-picker-info img, .menu-picker-emoji { height: 100px; } }
</style>

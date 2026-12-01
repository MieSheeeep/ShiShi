<script setup>
import { nextTick, ref, watch } from 'vue'
import { ArrowLeft, ArrowRight, FileText, Link, Pencil, Search, Settings2, Sparkles } from 'lucide-vue-next'
import ImportProgress from './ImportProgress.vue'

const props = defineProps({
  busy: Boolean,
  compact: Boolean,
  stage: { type: String, default: '' },
  error: { type: String, default: '' },
  fallback: Boolean,
  captureActive: Boolean,
})
const url = defineModel('url', { type: String, default: '' })
const keyword = defineModel('keyword', { type: String, default: '' })
const aiPrompt = defineModel('aiPrompt', { type: String, default: '' })
const fallbackText = defineModel('fallbackText', { type: String, default: '' })
const emit = defineEmits(['import-link', 'search', 'generate', 'extract', 'open-ai-settings', 'back', 'manual'])
const method = ref('link')
const progress = ref(null)
const tabs = [
  { id: 'link', label: '链接采集', icon: Link },
  { id: 'search', label: '菜名搜索', icon: Search },
  { id: 'ai', label: 'AI 生成', icon: Sparkles },
  { id: 'text', label: '粘贴正文', icon: FileText },
]

watch(() => props.fallback, fallback => {
  if (fallback) method.value = 'text'
}, { immediate: true })

async function moveTab(event, index) {
  const offset = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0
  if (!offset || props.busy) return
  event.preventDefault()
  const tablist = event.currentTarget.parentElement
  method.value = tabs[(index + offset + tabs.length) % tabs.length].id
  await nextTick()
  tablist.querySelector('[aria-selected="true"]')?.focus()
}

async function finish() { await progress.value?.finish() }
async function fail() { await progress.value?.fail() }
defineExpose({ finish, fail })
</script>

<template>
  <section class="import-workspace" :class="{ 'is-compact': compact }" aria-labelledby="import-workspace-title" :aria-busy="busy">
    <header class="workspace-heading">
      <div>
        <div class="eyebrow">SAVE YOUR NEXT FAVORITE</div>
        <h1 id="import-workspace-title">留住一道好味道<span>。</span></h1>
        <p>收藏看到的食谱，或从一个想法开始。整理成草稿后，再核对保存。</p>
      </div>
      <button v-if="!compact" class="secondary workspace-back" type="button" :disabled="busy" @click="emit('back')"><ArrowLeft :size="15" />返回食谱</button>
    </header>

    <div class="workspace-layout">
      <section class="workspace-card">
        <ImportProgress v-show="captureActive" ref="progress" :stage="stage" />
        <div v-show="!captureActive">
          <div class="workspace-tabs" role="tablist" aria-label="选择食谱导入方式">
            <button v-for="(tab, index) in tabs" :id="`import-tab-${tab.id}`" :key="tab.id" type="button" role="tab" :aria-selected="method === tab.id" :aria-controls="`import-panel-${tab.id}`" :tabindex="method === tab.id ? 0 : -1" :disabled="busy" @click="method = tab.id" @keydown="moveTab($event, index)">
              <component :is="tab.icon" :size="17" /><span>{{ tab.label }}</span>
            </button>
          </div>

          <div class="workspace-form-body">
            <slot name="queue" />
            <section v-if="fallback" class="workspace-fallback">
              <strong>换一种方式，继续整理</strong>
              <p>可以粘贴网页或笔记正文，让 AI 按原文整理；也可以按菜名生成一份待核对草稿。</p>
              <div class="fallback-actions">
                <button type="button" class="text-button" :disabled="busy" @click="method = 'text'">粘贴正文</button>
                <button type="button" class="text-button" :disabled="busy" @click="method = 'ai'">改用 AI 生成</button>
              </div>
            </section>
            <div v-if="error" class="alert workspace-error" role="alert">{{ error }}</div>
            <div class="workspace-panels">
            <form :class="{ 'is-active': method === 'link' }" :inert="method !== 'link'" :aria-hidden="method !== 'link'" id="import-panel-link" role="tabpanel" aria-labelledby="import-tab-link" @submit.prevent="!busy && emit('import-link')">
              <h2>把喜欢的食谱带回来</h2>
              <p class="method-hint">支持豆果菜谱链接、小红书完整分享链接与 xhslink.com 短链。</p>
              <label for="import-url">链接或分享文案</label>
              <textarea id="import-url" v-model="url" :disabled="busy" required rows="4" placeholder="粘贴链接，也可以直接粘贴完整分享文案" />
              <p class="field-note">小红书采集可能受登录状态或访问限制影响；失败后可粘贴正文继续。</p>
              <button class="primary wide" :disabled="busy || !url.trim()">{{ busy ? '正在提取…' : '提取食谱' }}<ArrowRight :size="17" /></button>
            </form>
            <form :class="{ 'is-active': method === 'search' }" :inert="method !== 'search'" :aria-hidden="method !== 'search'" id="import-panel-search" role="tabpanel" aria-labelledby="import-tab-search" @submit.prevent="!busy && emit('search')">
              <h2>想做什么，搜一道看看</h2>
              <p class="method-hint">按菜名在豆果搜索，打开一份待核对的食谱草稿。</p>
              <label for="import-keyword">菜名</label>
              <input id="import-keyword" v-model="keyword" :disabled="busy" required maxlength="30" placeholder="例如：番茄炒蛋" />
              <p class="field-note">仅搜索豆果；已收藏的结果会自动跳过，可在核对页换一道。</p>
              <button class="primary wide" :disabled="busy || !keyword.trim()">{{ busy ? '正在搜索…' : '搜索豆果' }}<Search :size="17" /></button>
            </form>
            <form :class="{ 'is-active': method === 'ai' }" :inert="method !== 'ai'" :aria-hidden="method !== 'ai'" id="import-panel-ai" class="import-ai" role="tabpanel" aria-labelledby="import-tab-ai" @submit.prevent="!busy && emit('generate')">
              <h2>让一个想法，变成一道菜</h2>
              <p class="method-hint">描述口味、人数或手边食材，让 AI 写一份食谱草稿。</p>
              <label for="import-ai-prompt">想吃点什么</label>
              <textarea id="import-ai-prompt" v-model="aiPrompt" :disabled="busy" required maxlength="120" rows="4" placeholder="例如：30 分钟能做完的两人份下饭菜" />
              <p class="field-note">需先配置 AI 接口。生成内容需要核对食材用量、时间与步骤后保存。</p>
              <button class="primary wide" :disabled="busy || !aiPrompt.trim()">{{ busy ? '正在生成…' : 'AI 生成食谱' }}<Sparkles :size="17" /></button>
            </form>
            <form :class="{ 'is-active': method === 'text' }" :inert="method !== 'text'" :aria-hidden="method !== 'text'" id="import-panel-text" role="tabpanel" aria-labelledby="import-tab-text" @submit.prevent="!busy && emit('extract')">
              <h2>把原文，整理成好用的食谱</h2>
              <p class="method-hint">复制网页或笔记里的菜名、食材与做法，AI 会按原文提取。</p>
              <label for="import-pasted-text">食谱正文</label>
              <textarea id="import-pasted-text" v-model="fallbackText" :disabled="busy" required maxlength="50000" rows="4" placeholder="粘贴菜名、食材和做法正文，可包含多道菜" />
              <p class="field-note">需配置 AI 接口；多道菜会逐道核对保存。这里只处理粘贴的文字。</p>
              <button class="primary wide" :disabled="busy || !fallbackText.trim()">{{ busy ? '正在整理正文…' : '用 AI 整理正文' }}<Sparkles :size="17" /></button>
            </form>
            </div>
            <button class="text-button workspace-settings" type="button" :disabled="busy" @click="emit('open-ai-settings')"><Settings2 :size="14" />打开 AI 设置</button>
          </div>
        </div>
      </section>

      <aside class="workspace-aside">
        <span class="workspace-emblem"><Link :size="23" :stroke-width="1.6" /></span>
        <h2>先留住，再慢慢完善</h2>
        <p>导入和生成的内容会先打开核对页。确认菜名、食材和步骤后，才会加入你的食谱。</p>
        <div class="workspace-aside-rule"></div>
        <p>有自己的拿手菜？也可以直接记下来。</p>
        <button class="secondary wide" type="button" :disabled="busy" @click="emit('manual')"><Pencil :size="15" />手动录入一道菜</button>
      </aside>
    </div>
  </section>
</template>

<style scoped>
.import-workspace{max-width:1120px;margin:0 auto;color:#293d33}
.workspace-heading{display:flex;justify-content:space-between;align-items:center;gap:24px;margin-bottom:26px}
.workspace-heading h1{font-size:30px;font-weight:600;letter-spacing:1px;margin:0 0 12px}
.workspace-heading h1 span{color:#c5a66a}
.workspace-heading p{font-size:12px;line-height:1.8;color:var(--muted);margin:0}
.workspace-back{flex-shrink:0}
.workspace-layout{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:22px;align-items:start}
.workspace-card{min-width:0;background:#fff;border:1px solid var(--border);border-radius:13px;overflow:hidden}
.workspace-card> :deep(.import-progress-panel){margin:24px}
.workspace-tabs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));padding:9px;border-bottom:1px solid var(--border);gap:4px}
.workspace-tabs button{padding:14px 7px;border-radius:8px;color:#7d877c;font-size:12px;white-space:nowrap}
.workspace-tabs button[aria-selected="true"]{background:#eaf0e7;color:var(--green);font-weight:600}
.workspace-form-body{padding:30px}
.workspace-form-body h2{font-size:21px;font-weight:600;line-height:1.5;margin:0 0 9px}
.method-hint{font-size:12px;line-height:1.8;color:var(--muted);margin-bottom:24px}
/* Inactive panels keep their intrinsic size in shared tracks so tabs do not
   move the card or submit action. Inert also removes hidden form controls from
   keyboard focus and native form validation interactions. */
.workspace-panels{display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:auto auto auto minmax(128px,auto) auto auto}
.workspace-panels form{display:grid;grid-template-rows:subgrid;grid-column:1;grid-row:1 / span 6;min-width:0;visibility:hidden;pointer-events:none}
.workspace-panels form.is-active{visibility:visible;pointer-events:auto}
.workspace-panels input{align-self:start}
.workspace-panels textarea{height:128px;min-height:128px}
.workspace-form-body label{display:block;font-size:12px;font-weight:600;margin-bottom:10px}
.workspace-form-body textarea,.workspace-form-body input{width:100%;font-size:13px;line-height:1.8}
.field-note{font-size:11px;line-height:1.8;color:var(--muted);margin:11px 0 23px}
.workspace-settings{margin:15px auto 0;display:flex;font-size:11px}
.workspace-fallback{padding:16px;background:#faf6ee;border:1px solid #eee2ce;border-radius:8px;margin-bottom:20px}
.workspace-fallback strong{font-size:13px;color:#8c6d43}
.workspace-fallback p{font-size:11px;color:#8c7a61;line-height:1.8;margin:7px 0}
.fallback-actions{display:flex;gap:18px;flex-wrap:wrap}
.fallback-actions button{font-size:11px;padding:3px 0}
.workspace-error{margin-bottom:20px;white-space:pre-wrap;overflow-wrap:anywhere}
.workspace-aside{padding:25px 22px;background:#f0f2e9;border:1px solid #e6e9dc;border-radius:12px}
.workspace-emblem{display:inline-flex;color:var(--green);padding:11px;background:#e3e9db;border-radius:10px;margin-bottom:20px}
.workspace-aside h2{font-size:17px;margin-bottom:12px;line-height:1.6}
.workspace-aside p{font-size:11px;line-height:1.9;color:#87907d;margin-bottom:17px}
.workspace-aside-rule{height:1px;background:#e0e5d7;margin:23px 0}
.workspace-aside button{font-size:11px;background:#fff}
.is-compact .workspace-heading{margin-bottom:20px;padding-right:28px}
.is-compact .workspace-heading h1{font-size:25px}
.is-compact .workspace-layout{grid-template-columns:minmax(0,1fr);gap:14px}
.is-compact .workspace-aside{padding:0;background:none;border:0;display:block}
.is-compact .workspace-aside>:not(button){display:none}
.is-compact .workspace-aside button{width:100%;background:none}
.is-compact .workspace-form-body{padding:22px}
@media(max-width:1000px){.workspace-layout{grid-template-columns:minmax(0,1fr)}.workspace-aside{display:grid;grid-template-columns:1fr auto;gap:0 24px;align-items:center}.workspace-emblem,.workspace-aside-rule,.workspace-aside>p{display:none}.workspace-aside h2{font-size:15px;margin:0}.workspace-aside button{width:auto}}
@media(max-width:650px){.workspace-heading{align-items:flex-start;gap:12px;margin-bottom:20px}.workspace-heading h1{font-size:24px}.workspace-heading p{font-size:11px}.workspace-heading .eyebrow{font-size:8px;letter-spacing:1.3px}.workspace-back{font-size:10px;padding:9px;gap:4px}.workspace-tabs{padding:7px;gap:2px}.workspace-tabs button{font-size:10px;padding:12px 4px;flex-direction:column;gap:7px}.workspace-form-body{padding:23px 18px}.workspace-form-body h2{font-size:18px}.workspace-form-body textarea,.workspace-form-body input{font-size:16px}.method-hint{font-size:11px;margin-bottom:20px}.workspace-aside{padding:17px}.workspace-aside h2{font-size:13px}.workspace-aside button{font-size:10px;padding:10px}.workspace-card> :deep(.import-progress-panel){margin:16px}.is-compact .workspace-form-body{padding:20px 16px}.is-compact .workspace-heading h1{font-size:23px}}
</style>

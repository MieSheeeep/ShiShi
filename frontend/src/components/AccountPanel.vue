<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Check, Compass, NotebookPen, Search, ShieldAlert, SlidersHorizontal, Sparkles, Trophy, UserRound, X } from 'lucide-vue-next'
import { api, clearToken } from '../recipeEditing'
import { AI_PROVIDERS } from '../aiProviders'
import { RANK_RULE, rankTiers } from '../kitchenQuest'
import { notify } from '../toast'
import XhsLogin from './XhsLogin.vue'

const props = defineProps({ username: String, nickname: String, avatar: String, level: Object, meals: Number, initialTab: { type: String, default: 'account' }, navPrefs: { type: Object, default: () => ({ stove: true, pantry: true, 'meal-plan': true, today: true, records: true, dailyFeature: true }) } })
const emit = defineEmits(['close', 'logout', 'avatar-changed', 'nickname-changed', 'replay-onboarding', 'toggle-nav-pref', 'reset-nav-prefs'])

const base = ref(''), model = ref(''), key = ref(''), hint = ref(''), picked = ref('')
const aiBusy = ref(false), testing = ref(false), aiError = ref(''), aiOk = ref('')

const oldPassword = ref(''), newPassword = ref(''), confirmPassword = ref('')
const passwordBusy = ref(false), passwordError = ref('')

const deletePassword = ref(''), deleteBusy = ref(false), deleteError = ref(''), deleteConfirm = ref(false)

const settingsPages = [
  { id: 'account', label: '账户', title: '账户与资料', icon: UserRound, keywords: '头像 昵称 用户名 修改密码 退出登录 删除账户 注销' },
  { id: 'features', label: '功能', title: '功能与栏目', icon: SlidersHorizontal, keywords: '灶台 开火 按食材搜菜 冰箱 饮食计划 每周饮食计划 厨房闯关 下厨记录 每日精选 侧栏 导航 显示 隐藏 功能 栏目 页面 开关' },
  { id: 'rank', label: '段位与成长', icon: Trophy, keywords: '段位 星级 进度 积分 餐次 阶梯' },
  { id: 'ai', label: 'AI 助手', title: 'AI 食谱助手', icon: Sparkles, keywords: '服务商 模型 Base URL API Key 保存 测试 配置' },
  { id: 'xhs', label: '小红书导入', icon: NotebookPen, keywords: '小红书 登录态 Cookie 笔记 导入' },
  { id: 'guide', label: '新手引导', icon: Compass, keywords: '注册向导 重播 高亮 指引 教程' },
]
const dialog = ref(null), content = ref(null), search = ref('')
const tab = ref('account')
watch(() => props.initialTab, initial => {
  if (initial === 'settings') tab.value = 'ai'
  else tab.value = settingsPages.find(page => page.id === initial)?.id || 'account'
}, { immediate: true })
watch(tab, () => { if (content.value) content.value.scrollTop = 0 })
const activePage = computed(() => settingsPages.find(page => page.id === tab.value))
const hasHiddenNavPrefs = computed(() => Object.values(props.navPrefs).some(value => value === false))
const visiblePages = computed(() => {
  const terms = search.value.toLowerCase().trim().split(/\s+/)
  return settingsPages.filter(page => {
    const searchable = [page.label, page.title, page.keywords].join(' ').toLowerCase()
    return terms.every(term => searchable.includes(term))
  })
})

function closeFromBackdrop(event) {
  const { left, right, top, bottom } = dialog.value.getBoundingClientRect()
  if (event.clientX < left || event.clientX > right || event.clientY < top || event.clientY > bottom) emit('close')
}
const LEVEL_CHARS = { bronze: '青', silver: '银', gold: '金', platinum: '铂', diamond: '钻', star: '耀', king: '王' }
const ladder = computed(() => rankTiers(props.level))
const tier = computed(() => {
  const found = ladder.value.find(item => item.id === (props.level?.tier || 'bronze')) || ladder.value[0]
  return { ...found, char: LEVEL_CHARS[found.id] || found.title.slice(0, 1) }
})
const stars = computed(() => props.level?.stars || 1)
const badgeStars = computed(() => stars.value > 5 ? '★' + stars.value : '★'.repeat(stars.value))
const points = computed(() => props.level?.points || 0)
const progress = computed(() => ({
  percent: props.level?.progress ?? 0,
  text: props.level?.next_title ? `再 ${props.level.remaining} 分升到「${props.level.next_title}」` : '王者星数不封顶，继续累积'
}))
const levelRule = computed(() => props.level?.rule || RANK_RULE)

const nickname = ref(props.nickname || '')
const nicknameBusy = ref(false), nicknameError = ref('')
const nicknameSaved = ref(false), avatarSaved = ref(false), aiSaved = ref(false), passwordSaved = ref(false)
const savedTimers = []
function markSaved(flag) {
  flag.value = true
  savedTimers.push(setTimeout(() => { flag.value = false }, 1500))
}
onBeforeUnmount(() => savedTimers.forEach(clearTimeout))

async function saveNickname() {
  nicknameBusy.value = true; nicknameError.value = ''
  try {
    const data = await api('/profile/nickname', 'PUT', { nickname: nickname.value })
    nickname.value = data.nickname
    emit('nickname-changed', data.nickname)
    markSaved(nicknameSaved)
    notify(data.nickname ? '✓ 昵称已保存' : '✓ 已恢复为用户名')
  } catch (e) { nicknameError.value = e.message } finally { nicknameBusy.value = false }
}
const avatarUrl = ref(props.avatar || ''), avatarBusy = ref(false), avatarError = ref(''), avatarInput = ref(null)

async function uploadAvatar(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  avatarBusy.value = true; avatarError.value = ''
  try {
    const form = new FormData()
    form.append('file', file)
    const uploaded = await api('/media', 'POST', form)
    const saved = await api('/profile/avatar', 'PUT', { url: uploaded.url })
    avatarUrl.value = saved.url
    emit('avatar-changed', saved.url)
    markSaved(avatarSaved)
    notify('✓ 头像已更新')
  } catch (e) { avatarError.value = e.message } finally { avatarBusy.value = false }
}

async function resetAvatar() {
  avatarBusy.value = true; avatarError.value = ''
  try {
    await api('/profile/avatar', 'PUT', { url: '' })
    avatarUrl.value = ''
    emit('avatar-changed', '')
    notify('✓ 已恢复首字母头像')
  } catch (e) { avatarError.value = e.message } finally { avatarBusy.value = false }
}

onMounted(async () => {
  dialog.value.showModal()
  try {
    const data = await api('/ai/settings')
    base.value = data.base
    model.value = data.model
    hint.value = data.key_hint
  } catch {}
})
onBeforeUnmount(() => dialog.value?.close())

function choose(provider) {
  picked.value = provider.id
  base.value = provider.base
  model.value = provider.model
  aiOk.value = ''
}

function payload() {
  return { base: base.value, model: model.value, key: key.value }
}

async function saveAi() {
  aiBusy.value = true; aiError.value = ''; aiOk.value = ''
  try {
    const data = await api('/ai/settings', 'PUT', payload())
    hint.value = data.key_hint
    key.value = ''
    markSaved(aiSaved)
    notify('✓ AI 配置已保存')
  } catch (e) { aiError.value = e.message } finally { aiBusy.value = false }
}

async function verifyAi() {
  testing.value = true; aiError.value = ''; aiOk.value = ''
  try {
    await api('/ai/verify', 'POST', payload())
    aiOk.value = 'Key 可用'
  } catch (e) { aiError.value = e.message } finally { testing.value = false }
}

async function changePassword() {
  if (newPassword.value !== confirmPassword.value) { passwordError.value = '两次输入的新密码不一致'; return }
  passwordBusy.value = true; passwordError.value = ''
  try {
    await api('/auth/password', 'PATCH', { old_password: oldPassword.value, new_password: newPassword.value })
    oldPassword.value = newPassword.value = confirmPassword.value = ''
    markSaved(passwordSaved)
    notify('✓ 密码已更新，其他设备的登录已失效')
  } catch (e) { passwordError.value = e.message } finally { passwordBusy.value = false }
}

async function deleteAccount() {
  deleteBusy.value = true; deleteError.value = ''
  try {
    await api('/auth/account', 'DELETE', { password: deletePassword.value })
    clearToken()
    emit('logout')
  } catch (e) { deleteError.value = e.message; deleteConfirm.value = false } finally { deleteBusy.value = false }
}
</script>

<template>
  <dialog ref="dialog" class="claude-settings-modal" aria-labelledby="settings-title"
    @cancel.prevent="emit('close')" @click.self="closeFromBackdrop">
    <header class="settings-header">
      <h2 id="settings-title">设置</h2>
      <button class="settings-close" type="button" aria-label="关闭设置" autofocus @click="emit('close')">
        <X :size="20" aria-hidden="true" />
      </button>
    </header>

    <aside class="settings-sidebar">
      <label class="settings-search">
        <Search :size="16" aria-hidden="true" />
        <input v-model="search" type="search" aria-label="搜索设置" placeholder="搜索设置" />
      </label>
      <nav class="settings-nav" aria-label="设置分组">
        <template v-for="item in visiblePages" :key="item.id">
          <span v-if="item.id === 'ai' && !search.trim()" class="settings-nav-divider" aria-hidden="true"></span>
          <button type="button" aria-controls="settings-content" :aria-current="tab === item.id ? 'page' : undefined" @click="tab = item.id">
            <component :is="item.icon" :size="17" aria-hidden="true" />
            {{ item.label }}
          </button>
        </template>
        <p v-if="!visiblePages.length" class="settings-no-results" role="status">没有找到相关设置</p>
      </nav>
    </aside>

    <section id="settings-content" ref="content" class="settings-content" aria-labelledby="settings-page-title">
      <h3 id="settings-page-title" class="settings-page-title">{{ activePage.title }}</h3>

      <template v-if="tab === 'account'">
        <section class="settings-row settings-row-inline">
          <div>
            <h4>头像</h4>
            <p>支持 JPG、PNG、WEBP，最大 5 MB。</p>
          </div>
          <div class="settings-actions">
            <span class="settings-avatar">
              <img v-if="avatarUrl" :src="avatarUrl" alt="当前头像" />
              <template v-else>{{ props.username?.slice(0, 1) }}</template>
            </span>
            <button type="button" :class="{ 'is-saved': avatarSaved }" :disabled="avatarBusy" @click="avatarInput?.click()">{{ avatarBusy ? '上传中…' : avatarSaved ? '已更换' : '更换头像' }}</button>
            <button v-if="avatarUrl" type="button" :disabled="avatarBusy" @click="resetAvatar">使用首字母</button>
            <input ref="avatarInput" hidden type="file" accept="image/jpeg,image/png,image/webp" @change="uploadAvatar" />
          </div>
          <div v-if="avatarError" class="settings-error" role="alert">{{ avatarError }}</div>
        </section>

        <section class="settings-row">
          <h4>昵称</h4>
          <p>用户名为 {{ props.username }}。昵称留空时显示用户名。</p>
          <form class="settings-inline-form" @submit.prevent="saveNickname">
            <input v-model="nickname" aria-label="昵称" maxlength="24" placeholder="输入昵称" />
            <button type="submit" class="settings-primary" :class="{ 'is-saved': nicknameSaved }" :disabled="nicknameBusy || nickname === (props.nickname || '')">{{ nicknameBusy ? '保存中…' : nicknameSaved ? '已保存' : '保存昵称' }}</button>
          </form>
          <div v-if="nicknameError" class="settings-error" role="alert">{{ nicknameError }}</div>
        </section>

        <form class="settings-row" @submit.prevent="changePassword">
          <h4>修改密码</h4>
          <p>更新密码后，其他设备需要重新登录。</p>
          <div class="settings-fields">
            <label>当前密码<input v-model="oldPassword" type="password" autocomplete="current-password" required /></label>
            <label>新密码<input v-model="newPassword" type="password" autocomplete="new-password" placeholder="至少 6 位" required /></label>
            <label>确认新密码<input v-model="confirmPassword" type="password" autocomplete="new-password" required /></label>
          </div>
          <div v-if="passwordError" class="settings-error" role="alert">{{ passwordError }}</div>
          <div class="settings-actions">
            <button type="submit" class="settings-primary" :class="{ 'is-saved': passwordSaved }" :disabled="passwordBusy || !oldPassword || !newPassword || !confirmPassword">{{ passwordBusy ? '更新中…' : passwordSaved ? '已更新' : '更新密码' }}</button>
          </div>
        </form>

        <section class="settings-row settings-row-inline">
          <div>
            <h4>登录状态</h4>
            <p>退出后需要重新输入用户名和密码。</p>
          </div>
          <div class="settings-actions"><button type="button" @click="emit('logout')">退出登录</button></div>
        </section>

        <section class="settings-row settings-danger">
          <div class="settings-row-inline">
            <div>
              <h4><ShieldAlert :size="16" aria-hidden="true" /> 删除账户</h4>
              <p>永久移除本账户的食谱、标签、采购清单和设置。</p>
            </div>
            <div v-if="!deleteConfirm" class="settings-actions">
              <button type="button" class="settings-danger-button" @click="deleteConfirm = true">删除账户</button>
            </div>
          </div>
          <form v-if="deleteConfirm" class="settings-fields" @submit.prevent="deleteAccount">
            <label>输入密码确认<input v-model="deletePassword" type="password" autocomplete="current-password" required /></label>
            <div class="settings-actions">
              <button type="button" :disabled="deleteBusy" @click="deleteConfirm = false; deleteError = ''; deletePassword = ''">取消</button>
              <button type="submit" class="settings-danger-button" :disabled="deleteBusy || !deletePassword">{{ deleteBusy ? '删除中…' : '确认永久删除' }}</button>
            </div>
          </form>
          <div v-if="deleteError" class="settings-error" role="alert">{{ deleteError }}</div>
        </section>
      </template>

      <template v-else-if="tab === 'features'">
        <section v-for="item in [
          { key: 'stove', title: '灶台', desc: '在侧栏与手机底栏显示独立灶台入口，随时回到正在做的菜或直接开火。' },
          { key: 'pantry', title: '按食材搜菜', desc: '在侧栏与手机底栏显示冰箱库存与按食材匹配菜谱。' },
          { key: 'meal-plan', title: '每周饮食计划', desc: '在侧栏与手机底栏显示每周三餐规划与采购汇总。' },
          { key: 'stove', title: '灶台', desc: '在侧栏与手机底栏显示独立灶台入口，随时回到正在做的菜或直接开火' },
          { key: 'today', title: '厨房闯关', desc: '在侧栏与手机底栏显示段位排位、新手闯关与今日盲盒。' },
          { key: 'records', title: '下厨记录', desc: '在侧栏与手机底栏显示月历手账、成品照与累计餐次。' },
          { key: 'dailyFeature', title: '首页「每日精选」', desc: '在首页搜索栏旁显示每日节气推荐条，关闭后首页更精简。' },
        ]" :key="item.key" class="settings-row settings-row-inline">
          <div>
            <h4>{{ item.title }}</h4>
            <p>{{ item.desc }}</p>
          </div>
          <div class="settings-actions">
            <button type="button" class="settings-switch" role="switch"
              :aria-checked="props.navPrefs[item.key] !== false" :aria-label="item.title"
              @click="emit('toggle-nav-pref', item.key, props.navPrefs[item.key] === false)">
              <span class="settings-switch-thumb" aria-hidden="true"></span>
            </button>
          </div>
        </section>

        <section class="settings-row settings-row-inline">
          <div>
            <h4>恢复默认栏目</h4>
            <p>重新显示所有侧栏与首页推荐栏目。</p>
          </div>
          <div class="settings-actions">
            <button type="button" :disabled="!hasHiddenNavPrefs" @click="emit('reset-nav-prefs')">全部恢复开启</button>
          </div>
        </section>
      </template>

      <template v-else-if="tab === 'rank'">
        <section class="settings-row">
          <div class="settings-rank-main">
            <span :class="['level-badge', 'is-' + tier.id]" aria-hidden="true">{{ tier.char }}<em>{{ badgeStars }}</em></span>
            <div>
              <h4>{{ props.level?.title || tier.title }} · {{ stars }} 星</h4>
              <p>{{ props.meals || 0 }} 餐已记录 · 当前 {{ points }} 分</p>
            </div>
          </div>
          <progress class="settings-rank-progress" :value="progress.percent" max="100" aria-label="段位成长进度" />
          <p>{{ progress.text }}</p>
        </section>
        <section class="settings-row">
          <h4>段位阶梯</h4>
          <ol class="settings-rank-ladder">
            <li v-for="item in ladder" :key="item.id" :aria-current="item.id === tier.id ? 'step' : undefined">
              <span :class="['level-badge', 'is-' + item.id]" aria-hidden="true">{{ LEVEL_CHARS[item.id] || item.title.slice(0, 1) }}</span>
              <strong>{{ item.title }}</strong>
              <span>{{ item.min ? '累计 ' + item.min + ' 分' : '起始段位' }}</span>
            </li>
          </ol>
          <p>{{ levelRule }}</p>
        </section>
      </template>

      <template v-else-if="tab === 'ai'">
        <section class="settings-row">
          <h4>服务商</h4>
          <div class="settings-providers">
            <button v-for="provider in AI_PROVIDERS" :key="provider.id" type="button"
              :aria-pressed="picked === provider.id" @click="choose(provider)">
              {{ provider.name }} <Check v-if="picked === provider.id" :size="14" aria-hidden="true" />
            </button>
          </div>
        </section>
        <form class="settings-row" @submit.prevent="saveAi">
          <h4>连接配置</h4>
          <p v-if="hint">当前 Key：{{ hint }}</p>
          <div class="settings-fields">
            <label>Base URL<input v-model="base" placeholder="https://api.deepseek.com/v1" /></label>
            <label>模型名称<input v-model="model" placeholder="deepseek-chat" /></label>
            <label>API Key<input v-model="key" type="password" autocomplete="off" :placeholder="hint ? '留空则沿用当前 Key' : 'sk-…'" /></label>
          </div>
          <div v-if="aiError" class="settings-error" role="alert">{{ aiError }}</div>
          <p v-if="aiOk" class="settings-success" role="status">{{ aiOk }}</p>
          <div class="settings-actions">
            <button type="button" :disabled="testing || aiBusy" @click="verifyAi">{{ testing ? '测试中…' : '测试 API Key' }}</button>
            <button type="submit" class="settings-primary" :class="{ 'is-saved': aiSaved }" :disabled="testing || aiBusy || !base.trim() || !model.trim()">{{ aiBusy ? '保存中…' : aiSaved ? '已保存' : '保存 AI 配置' }}</button>
          </div>
        </form>
      </template>

      <div v-show="tab === 'xhs'" class="settings-row">
        <KeepAlive><XhsLogin v-if="tab === 'xhs'" /></KeepAlive>
      </div>

      <section v-if="tab === 'guide'" class="settings-row settings-row-inline">
        <div>
          <h4>重播新手引导</h4>
          <p>重新体验 4 步注册向导，并恢复各页面的 24 步交互高亮指引。</p>
        </div>
        <div class="settings-actions"><button type="button" @click="emit('replay-onboarding')">重播新手引导</button></div>
      </section>
    </section>
  </dialog>
</template>

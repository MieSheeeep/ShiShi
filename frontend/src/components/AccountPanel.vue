<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, Compass, KeyRound, LogOut, ShieldAlert, UserRound, X } from 'lucide-vue-next'
import { api, clearToken } from '../recipeEditing'
import { AI_PROVIDERS } from '../aiProviders'
import { RANK_RULE, rankTiers } from '../kitchenQuest'
import { notify } from '../toast'
import XhsLogin from './XhsLogin.vue'

const props = defineProps({ username: String, nickname: String, avatar: String, level: Object, meals: Number, initialTab: { type: String, default: 'account' } })
const emit = defineEmits(['close', 'logout', 'avatar-changed', 'nickname-changed', 'replay-onboarding'])

const base = ref(''), model = ref(''), key = ref(''), hint = ref(''), picked = ref('')
const aiBusy = ref(false), testing = ref(false), aiError = ref(''), aiOk = ref('')

const oldPassword = ref(''), newPassword = ref(''), confirmPassword = ref('')
const passwordBusy = ref(false), passwordError = ref('')

const deletePassword = ref(''), deleteBusy = ref(false), deleteError = ref(''), deleteConfirm = ref(false)

const tab = ref(props.initialTab === 'settings' ? 'settings' : 'account')
const levelOpen = ref(false)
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
  try {
    const data = await api('/ai/settings')
    base.value = data.base
    model.value = data.model
    hint.value = data.key_hint
  } catch {}
})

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
  <div class="overlay" @click.self="emit('close')">
    <section class="modal account-panel">
      <button class="close" aria-label="关闭" @click="emit('close')"><X /></button>
      <div class="account-head">
        <span class="modal-icon"><UserRound /></span>
        <div class="account-head-text">
          <div class="eyebrow">YOUR KITCHEN ACCOUNT</div>
          <h2>账号管理</h2>
          <p class="muted">{{ props.nickname || props.username }} · 数据只保存在这台电脑</p>
        </div>
      </div>

      <div class="account-tabs" role="tablist" aria-label="账号面板">
        <button type="button" role="tab" :aria-selected="tab === 'account'" :class="{ chosen: tab === 'account' }" @click="tab = 'account'">账号管理</button>
        <button type="button" role="tab" :aria-selected="tab === 'settings'" :class="{ chosen: tab === 'settings' }" @click="tab = 'settings'">设置</button>
      </div>

      <section v-if="tab === 'account'" class="account-block">
        <h3><UserRound :size="16" /> 基础信息</h3>
        <div class="avatar-editor">
          <span class="avatar avatar-preview">
            <img v-if="avatarUrl" :src="avatarUrl" alt="当前头像" />
            <template v-else>{{ props.username?.slice(0, 1) }}</template>
          </span>
          <div class="avatar-actions">
            <div class="base-line">
              <button class="secondary" :class="{ 'is-saved': avatarSaved }" :disabled="avatarBusy" @click="avatarInput?.click()">{{ avatarBusy ? '上传中…' : avatarSaved ? '✓ 已更换' : '更换头像' }}</button>
              <button v-if="avatarUrl" class="text-button" :disabled="avatarBusy" @click="resetAvatar">使用首字母</button>
            </div>
            <div class="nickname-line">
              <label>昵称<input v-model="nickname" maxlength="24" placeholder="留空则显示用户名" /></label>
              <button class="primary" :class="{ 'is-saved': nicknameSaved }" :disabled="nicknameBusy || nickname === (props.nickname || '')" @click="saveNickname">{{ nicknameBusy ? '保存中…' : nicknameSaved ? '✓ 已保存' : '保存昵称' }}</button>
            </div>
            <p class="avatar-hint">头像支持 JPG、PNG、WEBP，不超过 5 MB。</p>
            <div v-if="nicknameError" class="alert" role="alert">{{ nicknameError }}</div>
          </div>
        </div>
        <input ref="avatarInput" class="avatar-file" type="file" accept="image/jpeg,image/png,image/webp" @change="uploadAvatar" />
        <div v-if="avatarError" class="alert" role="alert">{{ avatarError }}</div>
      </section>

      <section v-if="tab === 'account'" class="account-block level-block">
        <div class="level-head">
          <div class="level-main">
            <span :class="['level-badge', 'is-' + tier.id]">{{ tier.char }}<em>{{ badgeStars }}</em></span>
            <div class="level-text">
              <span class="level-label">我的段位</span>
              <strong class="level-title">{{ props.level?.title || tier.title }} · {{ stars }} 星</strong>
              <p class="level-hint">{{ props.meals || 0 }} 餐已记录 · 当前 {{ points }} 分 · {{ progress.text }}</p>
            </div>
          </div>
          <button class="secondary" @click="levelOpen = !levelOpen">{{ levelOpen ? '收起总览' : '段位总览' }}</button>
        </div>
        <div class="level-bar" aria-hidden="true"><span :style="{ width: progress.percent + '%' }"></span></div>
        <ol v-if="levelOpen" class="level-ladder">
          <li v-for="item in ladder" :key="item.id" :class="{ current: item.id === tier.id }">
            <span :class="['level-badge', 'is-' + item.id]">{{ LEVEL_CHARS[item.id] || item.title.slice(0, 1) }}</span>
            <div>
              <strong>{{ item.title }}</strong>
              <p>{{ item.min ? '累计 ' + item.min + ' 分' : '起始段位' }}</p>
            </div>
          </li>
        </ol>
        <p class="level-rule">{{ levelRule }}</p>
      </section>

      <section v-if="tab === 'settings'" class="account-block">
        <h3><KeyRound :size="16" /> AI 接口</h3>
        <p v-if="hint" class="muted small">当前 Key：{{ hint }}</p>
        <div class="provider-picks">
          <button v-for="provider in AI_PROVIDERS" :key="provider.id" type="button"
            :class="['provider-pick', { picked: picked === provider.id }]" @click="choose(provider)">
            {{ provider.name }}<Check v-if="picked === provider.id" :size="14" />
          </button>
        </div>
        <label>API 地址<input v-model="base" placeholder="https://api.deepseek.com/v1" /></label>
        <label>模型名<input v-model="model" placeholder="deepseek-chat" /></label>
        <label>新的 API Key<input v-model="key" type="password" autocomplete="off" :placeholder="hint ? '留空则沿用当前 Key' : 'sk-…'"/></label>
        <div v-if="aiError" class="alert" role="alert">{{ aiError }}</div>
        <p v-if="aiOk" class="ai-ok">{{ aiOk }}</p>
        <div class="ai-actions">
          <button class="secondary" :disabled="testing || aiBusy" @click="verifyAi">{{ testing ? '验证中…' : '验证 Key' }}</button>
          <button class="primary" :class="{ 'is-saved': aiSaved }" :disabled="aiBusy || !base.trim() || !model.trim()" @click="saveAi">{{ aiBusy ? '保存中…' : aiSaved ? '✓ 已保存' : '保存 AI 配置' }}</button>
        </div>
      </section>

      <XhsLogin v-if="tab === 'settings'" />

      <section v-if="tab === 'account'" class="account-block">
        <h3>修改密码</h3>
        <p class="account-username">当前用户名：{{ props.username }}（不可修改）</p>
        <label>当前密码<input v-model="oldPassword" type="password" autocomplete="current-password" /></label>
        <label>新密码<input v-model="newPassword" type="password" autocomplete="new-password" placeholder="至少 6 位" /></label>
        <label>确认新密码<input v-model="confirmPassword" type="password" autocomplete="new-password" /></label>
        <div v-if="passwordError" class="alert" role="alert">{{ passwordError }}</div>
        <button class="primary wide" :class="{ 'is-saved': passwordSaved }" :disabled="passwordBusy || !oldPassword || !newPassword" @click="changePassword">{{ passwordBusy ? '更新中…' : passwordSaved ? '✓ 已更新' : '更新密码' }}</button>
      </section>

      <section v-if="tab === 'account'" class="account-block">
        <h3><Compass :size="16" /> 新手引导</h3>
        <p class="muted small">重新开启首次进入各页面的讲解卡片，并可再次挑选新手推荐菜谱。</p>
        <button class="secondary wide" @click="emit('replay-onboarding')">重播新手引导</button>
      </section>

      <section v-if="tab === 'account'" class="account-block">
        <h3><LogOut :size="16" /> 登录状态</h3>
        <p class="muted small">退出后需要重新输入用户名和密码，数据仍保存在本机。</p>
        <button class="secondary wide" @click="emit('logout')">退出登录</button>
      </section>

      <section v-if="tab === 'account'" class="account-block danger-block">
        <h3><ShieldAlert :size="16" /> 注销账号</h3>
        <p class="muted small">删除后，食谱、标签、采购清单与设置都会从本机永久移除，无法恢复。</p>
        <template v-if="!deleteConfirm">
          <button class="danger-outline wide" @click="deleteConfirm=true">注销账号</button>
        </template>
        <template v-else>
          <label>输入密码确认<input v-model="deletePassword" type="password" autocomplete="current-password" /></label>
          <div v-if="deleteError" class="alert" role="alert">{{ deleteError }}</div>
          <div class="ai-actions">
            <button class="secondary" @click="deleteConfirm=false;deleteError='';deletePassword=''">再想想</button>
            <button class="danger-solid" :disabled="deleteBusy || !deletePassword" @click="deleteAccount">{{ deleteBusy ? '删除中…' : '确认永久删除' }}</button>
          </div>
        </template>
      </section>
    </section>
  </div>
</template>

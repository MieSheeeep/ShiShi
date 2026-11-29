export const INTEREST_GROUPS = ['全部推荐', '快手菜', '家常菜', '早餐', '轻食']

export const PAGE_GUIDES = {
  recipes: {
    title: '这里是你的食谱库',
    subtitle: '把散落各处的好做法收进自己的小厨房。',
    tips: [
      '点右上角「导入食谱」可粘贴豆果/小红书链接、按菜名搜索或让 AI 生成草稿，也能随时手写录入。',
      '勾选想做的几道菜，底部会浮出菜单栏，一键确认菜单或生成采购清单。',
      '还没有菜谱时，点「挑几道新手推荐菜」就能按口味自选起步。',
    ],
  },
  pantry: {
    title: '冰箱库存与按食材搜菜',
    subtitle: '看看家里有什么，决定下一顿做什么。',
    tips: [
      '先在冰箱里录入现有食材与常用调料，系统会自动按食材匹配能做的菜。',
      '也可以直接搜菜名，或让 AI 结合冰箱库存推荐 4 道灵感菜式。',
    ],
  },
  today: {
    title: '厨房闯关与沉浸做菜',
    subtitle: '从第一次开火开始，一步步练出自己的拿手菜。',
    tips: [
      '既可以按「三章九关」挑战内置新手菜，也可以直接开做你在食谱库选好的菜。',
      '开火后可按步骤勾选、开启倒计时并随手记下火候与调味心得。',
    ],
  },
  records: {
    title: '下厨记录与食光月报',
    subtitle: '每一顿认真做完的饭，都会在这里留下足迹。',
    tips: [
      '通过月历回看每日下厨照片与心得，漏记的日子也能点「补记这一天」。',
      '同一道菜做过多次后可查看首末对比，还能一键生成本月食光海报。',
    ],
  },
  menu: {
    title: '确认本次菜单',
    subtitle: '开火或买菜前，先核对好这一顿要做的菜。',
    tips: [
      '确认无误后可一键合并所有用料生成采购清单，重复食材会自动汇总。',
      '材料齐备的话，也可以直接点「开始做菜」进入沉浸步骤。',
    ],
  },
  shopping: {
    title: '智能采购清单',
    subtitle: '把多道菜的用料合在一张清单里，买菜不漏项。',
    tips: [
      '勾选「家里已有」会自动移到已备区，点数量可直接微调采购分量。',
      '支持一键导出文本清单，买齐后点「完成本次采购」清空。',
    ],
  },
}

const DEFAULTS = Object.freeze({ welcomeDone: false, seenPages: [], guidesMuted: false })

function keyFor(accountId) {
  return `shishi-onboarding:${accountId}`
}

function defaultStorage() {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage
  } catch {
    return null
  }
}

function cloneDefaults() {
  return { welcomeDone: false, seenPages: [], guidesMuted: false }
}

function sanitize(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return cloneDefaults()
  const seen = Array.isArray(raw.seenPages)
    ? [...new Set(raw.seenPages.filter(p => typeof p === 'string' && Object.prototype.hasOwnProperty.call(PAGE_GUIDES, p)))]
    : []
  return {
    welcomeDone: raw.welcomeDone === true,
    seenPages: seen,
    guidesMuted: raw.guidesMuted === true,
  }
}

export function loadOnboarding(accountId, storage = defaultStorage()) {
  if (accountId == null || !storage) return cloneDefaults()
  try {
    const raw = storage.getItem(keyFor(accountId))
    if (!raw) return cloneDefaults()
    return sanitize(JSON.parse(raw))
  } catch {
    return cloneDefaults()
  }
}

export function saveOnboarding(accountId, state, storage = defaultStorage()) {
  const clean = sanitize(state)
  if (accountId == null || !storage) return clean
  try {
    storage.setItem(keyFor(accountId), JSON.stringify(clean))
  } catch {
    // Ignore quota/privacy-mode errors gracefully.
  }
  return clean
}

export function markWelcomeDone(state) {
  const clean = sanitize(state)
  return { ...clean, welcomeDone: true }
}

export function shouldShowPageGuide(state, page) {
  if (!state || state.guidesMuted) return false
  if (!Object.prototype.hasOwnProperty.call(PAGE_GUIDES, page)) return false
  return !Array.isArray(state.seenPages) || !state.seenPages.includes(page)
}

export function markPageSeen(state, page) {
  const clean = sanitize(state)
  if (!Object.prototype.hasOwnProperty.call(PAGE_GUIDES, page)) return clean
  if (clean.seenPages.includes(page)) return clean
  return { ...clean, seenPages: [...clean.seenPages, page] }
}

export function muteAllGuides(state) {
  const clean = sanitize(state)
  return { ...clean, guidesMuted: true }
}

export function resetOnboarding(accountId, storage = defaultStorage()) {
  const clean = cloneDefaults()
  saveOnboarding(accountId, clean, storage)
  return clean
}

export function filterStartersByInterest(items, interest) {
  if (!Array.isArray(items)) return []
  if (!interest || interest === '全部推荐') return items
  return items.filter(item =>
    Array.isArray(item?.tags) && item.tags.some(tag => (typeof tag === 'string' ? tag : tag?.name) === interest),
  )
}

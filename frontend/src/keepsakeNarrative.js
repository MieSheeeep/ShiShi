export const FLAVOR_QUICK_NOTES = [
  '火候刚好，出锅很香',
  '偏咸，下次少放一点盐',
  '偏淡，下次可以多加生抽',
  '汤汁浓郁很下饭',
  '提前备好料顺手很多',
  '家里人都说好吃',
]

export function appendQuickNote(currentNote, chip) {
  const original = currentNote ?? ''
  const note = original.trim()
  const quickNote = chip?.trim()
  if (!quickNote || note.split(/[。.!！?？\r\n]+/).some(line => line.trim() === quickNote)) {
    return original
  }
  if (!note) return quickNote
  if (/[\r\n][ \t]*$/.test(original) || /[\r\n]/.test(note)) {
    return `${note}\n${quickNote}`
  }
  const separator = /[。.!！?？]$/.test(note) ? '' : '。'
  return `${note}${separator}${quickNote}`
}

export function buildKeepsakePreface({
  meals = 0, dishes = 0, cookedDays = 0, monthLabel = '这个月', levelTitle,
} = {}) {
  const eyebrow = 'KITCHEN KEEPSAKE · 味觉手账'
  if (!meals) {
    return {
      eyebrow,
      headline: '第一页手账，正等你开火落款',
      body: '每一顿亲手做完的饭，都会变成日后翻看时的暖意。挑一道想吃的菜，盖下你的第一枚掌勺印章吧。',
      sealText: '初启',
    }
  }
  const month = monthLabel || '这个月'
  const sealText = levelTitle || '掌勺'
  return {
    eyebrow,
    headline: cookedDays
      ? `${month}，你在厨房留住了 ${cookedDays} 份烟火气`
      : `${month}，翻翻手账里攒下的 ${meals} 餐暖意`,
    body: `从第一次开火到现在，你做了 ${meals} 餐饭，试过 ${dishes} 道菜。如今手账上盖着「${sealText}」的印章，翻到哪一页，都能想起那顿饭的香气。`,
    sealText,
  }
}

export function keepsakeHeroSubtitle(meals) {
  return meals > 0 ? '翻开手账，回味亲手做过的饭。' : '从第一顿饭，记下厨房里的烟火气。'
}

export function formatStampDate(isoString) {
  const date = /^(\d{4})-(\d{2})-(\d{2})(?:$|T)/.exec(isoString)
  if (!date || !Number.isFinite(Date.parse(isoString))) return ''
  const [, year, month, day] = date
  const calendarDate = new Date(`${year}-${month}-${day}T00:00:00Z`)
  if (calendarDate.getUTCDate() !== Number(day)) return ''
  return `${month}·${day}`
}

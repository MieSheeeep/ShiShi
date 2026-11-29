import assert from 'node:assert/strict'
import test from 'node:test'
import {
  appendQuickNote,
  buildKeepsakePreface,
  formatStampDate,
} from '../frontend/src/keepsakeNarrative.js'

test('从空白笔记开始记录', () => {
  assert.equal(appendQuickNote('  ', '出锅很香'), '出锅很香')
})

test('已有笔记按原来的换行或句号风格追加', () => {
  assert.equal(appendQuickNote('今天做了鱼。  ', '出锅很香'), '今天做了鱼。出锅很香')
  assert.equal(appendQuickNote('今天做了鱼\n', '出锅很香'), '今天做了鱼\n出锅很香')
  assert.equal(appendQuickNote('今天做了鱼', '出锅很香'), '今天做了鱼。出锅很香')
})

test('已有同一句时不重复追加', () => {
  const note = '今天做了鱼。出锅很香\n明天试试蒸蛋'
  assert.equal(appendQuickNote(note, '出锅很香'), note)
})

test('空白手账邀请用户开火', () => {
  assert.deepEqual(buildKeepsakePreface({ meals: 0, levelTitle: '初次开火' }), {
    eyebrow: 'KITCHEN KEEPSAKE · 味觉手账',
    headline: '第一页手账，正等你开火落款',
    body: '每一顿亲手做完的饭，都会变成日后翻看时的暖意。挑一道想吃的菜，盖下你的第一枚掌勺印章吧。',
    sealText: '初启',
  })
})

test('有记录的卷首语使用当月下厨数据与段位', () => {
  const preface = buildKeepsakePreface({
    meals: 5, dishes: 8, cookedDays: 3, monthLabel: '11月', levelTitle: '掌勺新秀',
  })
  assert.equal(preface.headline, '11月，你在厨房留住了 3 份烟火气')
  assert.match(preface.body, /5 餐.*8 道.*掌勺新秀/)
  assert.equal(preface.sealText, '掌勺新秀')
})

test('没有本月记录时仍可翻看累计餐次', () => {
  const preface = buildKeepsakePreface({ meals: 2, monthLabel: '12月' })
  assert.match(preface.headline, /12月.*2/)
  assert.equal(preface.sealText, '掌勺')
})

test('日期印章保留原日期和前导零', () => {
  assert.equal(formatStampDate('2026-11-29'), '11·29')
  assert.equal(formatStampDate('2026-01-02T23:30:00-08:00'), '01·02')
  assert.equal(formatStampDate('2026-02-30'), '')
  assert.equal(formatStampDate(''), '')
})

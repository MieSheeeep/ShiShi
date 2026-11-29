// 本月「食光海报」：用 Canvas 拼出开火天数、餐次、段位徽章与成品九宫格。

const loadImage = src => new Promise(resolve => {
  const img = new Image()
  img.onload = () => resolve(img)
  img.onerror = () => resolve(null)
  img.src = src
})

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.arcTo(x + w, y, x + w, y + h, r)
  ctx.arcTo(x + w, y + h, x, y + h, r)
  ctx.arcTo(x, y + h, x, y, r)
  ctx.arcTo(x, y, x + w, y, r)
  ctx.closePath()
}

function drawCover(ctx, img, x, y, w, h, r) {
  const scale = Math.max(w / img.width, h / img.height)
  const dw = img.width * scale
  const dh = img.height * scale
  ctx.save()
  roundRect(ctx, x, y, w, h, r)
  ctx.clip()
  ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)
  ctx.restore()
}

/** 从记录中挑出照片与菜名，按出现顺序去重。 */
export function posterSource(records) {
  const photos = []
  const names = []
  for (const record of records || []) {
    for (const dish of (record.dishes || []).filter(d => ['success', 'practice'].includes(d.outcome))) {
      const name = dish.snapshot?.name
      if (name && !names.includes(name)) names.push(name)
      for (const url of dish.photos || []) if (!photos.includes(url)) photos.push(url)
    }
  }
  return { photos, names }
}

export async function renderMonthlyPoster({ label = '', cookedDays = 0, meals = 0, level = {}, records = [] }) {
  const width = 720, height = 1000
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  const { photos, names } = posterSource(records)

  ctx.fillStyle = '#f2eee0'
  ctx.fillRect(0, 0, width, height)
  ctx.fillStyle = '#fffdf5'
  roundRect(ctx, 28, 28, width - 56, height - 56, 24)
  ctx.fill()

  ctx.fillStyle = '#6d7a5f'
  ctx.font = '600 18px "Noto Serif SC", Georgia, serif'
  ctx.fillText('CHEF PLAN · 掌勺计划', 56, 92)

  ctx.fillStyle = '#2b3327'
  ctx.font = '700 46px "Noto Serif SC", Georgia, serif'
  ctx.fillText('食光月报', 56, 152)

  ctx.fillStyle = '#8c8468'
  ctx.font = '400 20px "Noto Serif SC", Georgia, serif'
  ctx.fillText(label, 56, 188)

  // 段位徽章
  ctx.save()
  const badgeX = width - 118, badgeY = 132
  const grad = ctx.createLinearGradient(badgeX - 42, badgeY - 42, badgeX + 42, badgeY + 42)
  grad.addColorStop(0, '#c6a86a')
  grad.addColorStop(1, '#8a6a35')
  ctx.fillStyle = grad
  ctx.beginPath()
  ctx.arc(badgeX, badgeY, 44, 0, Math.PI * 2)
  ctx.fill()
  ctx.fillStyle = '#fff'
  ctx.font = '700 34px "Noto Serif SC", Georgia, serif'
  ctx.textAlign = 'center'
  ctx.fillText((level.title || '青').slice(0, 1), badgeX, badgeY + 6)
  ctx.font = '400 15px "Noto Serif SC", Georgia, serif'
  ctx.fillText(`${level.title || '青铜'} · ${level.stars || 1} 星`, badgeX, badgeY + 68)
  ctx.restore()

  // 统计
  const stats = [
    { value: cookedDays, label: '开火天数' },
    { value: meals, label: '本月餐次' },
    { value: names.length, label: '尝试菜品' }
  ]
  stats.forEach((item, index) => {
    const x = 56 + index * 200
    ctx.fillStyle = '#2b3327'
    ctx.font = '700 40px "Noto Serif SC", Georgia, serif'
    ctx.fillText(String(item.value), x, 268)
    ctx.fillStyle = '#8c8468'
    ctx.font = '400 16px "Noto Serif SC", Georgia, serif'
    ctx.fillText(item.label, x, 294)
  })

  // 九宫格：照片优先，不足用菜名卡片补齐
  const cell = 196, gap = 16, startX = 56, startY = 330
  const images = await Promise.all(photos.slice(0, 9).map(loadImage))
  const entries = []
  images.forEach((img, index) => { if (img) entries.push({ img, name: names[index] || '' }) })
  for (const name of names) {
    if (entries.length >= 9) break
    if (!entries.some(entry => entry.name === name && !entry.img)) entries.push({ img: null, name })
  }
  if (!entries.length) entries.push({ img: null, name: '这个月还没有下厨记录' })

  entries.slice(0, 9).forEach((entry, index) => {
    const col = index % 3, row = Math.floor(index / 3)
    const x = startX + col * (cell + gap), y = startY + row * (cell + gap)
    if (entry.img) {
      drawCover(ctx, entry.img, x, y, cell, cell, 16)
      return
    }
    ctx.fillStyle = '#f3efe2'
    roundRect(ctx, x, y, cell, cell, 16)
    ctx.fill()
    ctx.fillStyle = '#5c6553'
    ctx.font = '400 18px "Noto Serif SC", Georgia, serif'
    ctx.textAlign = 'center'
    const text = entry.name.length > 8 ? entry.name.slice(0, 8) + '…' : entry.name
    ctx.fillText(text, x + cell / 2, y + cell / 2 + 6)
    ctx.textAlign = 'start'
  })

  ctx.fillStyle = '#9a937e'
  ctx.font = '400 16px "Noto Serif SC", Georgia, serif'
  ctx.textAlign = 'center'
  ctx.fillText('一餐一饭，好好生活。', width / 2, height - 68)

  return canvas.toDataURL('image/png')
}

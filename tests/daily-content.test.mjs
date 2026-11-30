import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { shanghaiDate, selectEdition, publishedEditions, editionDraft, editions, dailyEditionFor, diaryFor, allCuratedEditions } from '../frontend/src/dailyContent.js'

test('every daily rotation dish includes a bundled image and descriptive alt text', () => {
  for (const edition of allCuratedEditions(editions)) {
    assert.match(edition.image || '', /^\/editorial\/[a-z0-9-]+\.(png|webp)$/u, edition.name)
    assert.ok(edition.imageAlt?.includes(edition.name), edition.name)
    assert.ok(existsSync(new URL('../frontend/public' + edition.image, import.meta.url)), edition.name)
  }
})

test('daily selection follows Shanghai midnight rather than UTC',()=>{
  assert.equal(shanghaiDate(new Date('2026-11-09T15:59:00Z')),'2026-11-09')
  assert.equal(shanghaiDate(new Date('2026-11-09T16:00:00Z')),'2026-11-10')
})
test('exact date wins; unscheduled days show the latest published edition honestly',()=>{
  const rows=[{date:'2026-11-10'},{date:'2026-11-08'},{date:'2026-11-09'}]
  assert.equal(selectEdition(rows,'2026-11-09').date,'2026-11-09')
  assert.equal(selectEdition(rows,'2026-11-11').date,'2026-11-10')
  assert.equal(selectEdition(rows,'2026-11-07'),null)
  assert.deepEqual(publishedEditions(rows,'2026-11-09').map(r=>r.date),['2026-11-09','2026-11-08'])
})
test('collecting a curated recipe creates an independent editable V2 document',()=>{
  const edition=editions.find(e=>e.date==='2026-11-10')
  const before=JSON.stringify(edition)
  const draft=editionDraft(edition)
  const second=editionDraft(edition)
  assert.equal(draft.schema_version,2)
  assert.deepEqual(draft.images,[edition.image])
  assert.ok(draft.ingredients.length&&draft.steps.length)
  assert.equal(new Set(draft.steps.map(s=>s.id)).size,draft.steps.length)
  assert.notEqual(draft.steps[0].id,second.steps[0].id)
  draft.steps.reverse();draft.ingredients[0].name='修改'
  assert.equal(JSON.stringify(edition),before)
  assert.equal(draft.source.url,'')
  assert.ok(draft.notes.includes('掌勺计划'))
})

test('each published edition carries its own sourced solar-term diary into the collection',()=>{
  for(const edition of editions){
    assert.equal(edition.diary.term,'立冬')
    assert.ok(edition.diary.title&&edition.diary.text)
    assert.match(edition.diary.reference.url,/^https:\/\//)
    const draft=editionDraft(edition)
    assert.ok(draft.notes.includes('节气日记'))
    assert.ok(draft.notes.includes(edition.diary.text))
    assert.ok(draft.notes.includes(edition.diary.reference.url))
    assert.ok(draft.source.original_text.includes(edition.diary.text))
  }
  assert.equal(new Set(editions.map(e=>e.diary.text)).size,editions.length)
})

test('the daily rotation changes recipes across month boundaries and collects the current diary',()=>{
  const names=['2026-11-30','2026-12-01','2026-12-02'].map(date=>{
    const edition=dailyEditionFor(editions,date)
    assert.equal(edition.date,date)
    assert.deepEqual(edition.diary,diaryFor(date))
    assert.equal(edition.diary.date,date)
    assert.equal(edition.diary.term,'小雪')
    assert.match(edition.diary.reference.url,/^https:\/\//)

    const draft=editionDraft(edition)
    assert.equal(draft.schema_version,2)
    assert.equal(draft.name,edition.name)
    assert.ok(draft.ingredients.length&&draft.steps.length)
    assert.ok(draft.notes.includes(date))
    assert.ok(draft.source.original_text.includes(edition.diary.reference.url))
    return edition.name
  })
  assert.equal(new Set(names).size,names.length)
})

test('the rotation uses every curated recipe and gives dated editions priority',()=>{
  const curated=allCuratedEditions(editions)
  assert.equal(curated.length,7)
  assert.deepEqual(curated.slice(0,editions.length),editions)
  for(const edition of editions) assert.equal(dailyEditionFor(editions,edition.date),edition)

  const rotation=Array.from({length:curated.length+1},(_,index)=>{
    const date=`2026-12-${String(index+1).padStart(2,'0')}`
    return dailyEditionFor(editions,date).name
  })
  assert.deepEqual(new Set(rotation.slice(0,-1)),new Set(curated.map(edition=>edition.name)))
  assert.equal(rotation.at(-1),rotation[0])

  for(const edition of curated){
    const draft=editionDraft(edition)
    assert.equal(draft.name,edition.name)
    assert.ok(draft.ingredients.length&&draft.steps.length)
    assert.ok(!draft.notes.includes('undefined'))
  }
})

import assert from 'node:assert/strict'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { chromium, expect as playwrightExpect } from '@playwright/test'

const site = new URL(process.env.CLARITY_QUALIFICATION_ORIGIN)
if (site.protocol !== 'https:' || site.username || site.password || site.pathname !== '/' || site.search || site.hash) {
  throw new Error('Use the verified HTTPS application origin without a path or credentials.')
}
const origin = site.origin
const local = site.hostname === 'localhost'
const output = process.env.CLARITY_QUALIFICATION_DIR
const model = process.env.CLARITY_QUALIFICATION_MODEL ?? 'gpt-chat-latest'
const expect = playwrightExpect.configure({ timeout: 25000 })
if (!output) throw new Error('Set CLARITY_QUALIFICATION_DIR to an evidence directory.')
await mkdir(output, { recursive: true })

const browser = await chromium.launch({ executablePath: process.env.CLARITY_BROWSER })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, ignoreHTTPSErrors: local, colorScheme: 'light' })
const separate = await browser.newContext({ ignoreHTTPSErrors: local })
const page = await context.newPage()
page.setDefaultTimeout(30000)
const issues = []
const results = []
const headers = { Origin: origin }
page.on('request', request => {
  if (!request.url().startsWith(`${origin}/`)) issues.push('External browser request')
  if ('authorization' in request.headers() || 'api-key' in request.headers()) issues.push('Unexpected credential header')
})
page.on('pageerror', () => issues.push('Browser exception'))

async function shot(name) {
  await page.evaluate(() => document.fonts.ready)
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({ path: join(output, `${name}-live-${local ? 'local' : 'hosted'}.png`), fullPage: true, animations: 'disabled' })
}

const samples = [
  ['Product sync — 22 Dec', '01-product-meeting.txt'],
  ['Course outline voice note', '02-voice-transcript.txt'],
  ['Personal brain dump', '03-personal-brain-dump.txt'],
]

try {
  const started = performance.now()
  await page.goto(origin, { timeout: 120000 })
  await expect(page.getByRole('heading', { name: /Good .*You/ })).toBeVisible({ timeout: 120000 })
  const readyMs = Math.round(performance.now() - started)
  const cookie = (await context.cookies()).find(item => item.name === '__Host-clarity')
  assert(cookie?.httpOnly && cookie.secure)
  const notes = await (await context.request.get(`${origin}/api/notes`)).json()
  assert.equal(notes.length, 3)

  const other = await separate.newPage()
  await other.goto(origin)
  await expect(other.getByRole('heading', { name: /Good .*You/ })).toBeVisible()
  assert.equal((await separate.request.get(`${origin}/api/notes/${notes[0].id}`)).status(), 404)
  const projectResponse = await context.request.post(`${origin}/api/projects`, { headers, data: { name: 'Review workspace', colour: 'sage' } })
  assert.equal(projectResponse.status(), 201)
  const project = await projectResponse.json()

  for (const [title, filename] of samples) {
    const note = notes.find(item => item.title === title)
    assert(note)
    await page.goto(`${origin}/notes/${note.id}`)
    await expect(page.getByLabel('Note text')).toHaveValue(await readFile(new URL(`../../samples/${filename}`, import.meta.url), 'utf8'))
    await page.getByLabel('Project', { exact: true }).selectOption({ label: project.name })
    const reply = page.waitForResponse(response => response.url().endsWith(`/notes/${note.id}/analyze`) && response.request().method() === 'POST', { timeout: 65000 })
    await page.getByRole('button', { name: 'Process with AI', exact: true }).click()
    const response = await reply
    const review = await response.json()
    assert.equal(response.status(), 200, review.error?.code)
    assert.equal(review.analysis.model, model)
    assert(review.analysis.candidates.every(candidate => review.body.includes(candidate.sourceQuote)))
    results.push({ sample: filename, analysis: review.analysis })
    await writeFile(join(output, 'live-results.json'), JSON.stringify({ local, model, readyMs, results }, null, 2), { mode: 0o600 })
    await expect(page.getByRole('heading', { name: 'AI Review' })).toBeVisible()

    if (filename.startsWith('02')) {
      await page.locator('.toast').waitFor({ state: 'hidden' })
      await shot('review-desktop-1440')
      await page.setViewportSize({ width: 390, height: 844 })
      await shot('review-mobile-390')
      await page.setViewportSize({ width: 1440, height: 900 })
    }
    if (filename.startsWith('01')) {
      const candidate = review.analysis.candidates.find(item => /announcement/i.test(item.title))
      assert(candidate)
      await page.getByRole('button', { name: `Edit ${candidate.title}`, exact: true }).click()
      const dialog = page.getByRole('dialog')
      const title = `${candidate.title} for review`
      await dialog.getByLabel('Action title').fill(title)
      if (!candidate.owner) await dialog.getByLabel('Owner').fill('Marketing')
      await dialog.getByRole('button', { name: 'Apply edits' }).click()
      const selected = page.getByRole('checkbox', { name: `Include ${title}`, exact: true })
      await selected.uncheck()
      await selected.check()
    }
    await page.getByRole('button', { name: 'Save to Tasks', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Linked actions' })).toBeVisible()
  }

  await page.goto(`${origin}/actions?status=all&project=${project.id}`)
  const tasks = await (await context.request.get(`${origin}/api/tasks`)).json()
  assert(tasks.length >= 8 && tasks.every(task => task.projectId === project.id))
  await expect(page.getByText(`${tasks.length} actions`, { exact: true })).toBeVisible()
  const first = tasks[0]
  await page.getByRole('checkbox', { name: `Complete ${first.title}`, exact: true }).click()
  const reopen = page.getByRole('checkbox', { name: `Reopen ${first.title}`, exact: true })
  await expect(reopen).toBeEnabled()
  await reopen.click()
  const complete = page.getByRole('checkbox', { name: `Complete ${first.title}`, exact: true })
  await expect(complete).toBeEnabled()
  await complete.click()
  assert.equal((await separate.request.get(`${origin}/api/tasks/${first.id}`)).status(), 404)
  assert.deepEqual((await (await separate.request.get(`${origin}/api/search?q=Review%20workspace`)).json()).projects, [])
  await page.goto(origin)
  await expect(page.getByRole('link', { name: /Completed 1/ })).toBeVisible()
  await shot('today-desktop-1440')
  await page.setViewportSize({ width: 390, height: 844 })
  await shot('today-mobile-390')
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390)
  assert.deepEqual(issues, [])
  if (process.env.CLARITY_QUALIFICATION_STATE) {
    const state = await context.storageState()
    await writeFile(process.env.CLARITY_QUALIFICATION_STATE, JSON.stringify(state), { mode: 0o600, flag: 'wx' })
  }
  console.log(`Browser qualification: ${results.length} live extractions, ${tasks.length} persisted actions, separate reviewer isolated, page ready in ${readyMs} ms.`)
} finally {
  await browser.close()
}

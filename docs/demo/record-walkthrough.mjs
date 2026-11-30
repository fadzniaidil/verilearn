// Records the VERILEARN student -> supervisor -> student walkthrough video.
//
// Usage (needs the dev servers on :5173/:8000 and the signed-in AI CLI):
//   node record-walkthrough.mjs <repo-root> <out-dir> <student-username>
// Playwright must be resolvable from where this file runs (it is not a
// frontend dependency). Credentials come from the Git-ignored
// NALI-thesis/pilot-credentials.json; they are never printed.
//
// Writes <out-dir>/raw.webm and <out-dir>/marks.json (seconds from video start
// for each caption and for the AI-verification wait, used by build-video.sh).

import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const [repo, outDir, studentUser] = process.argv.slice(2)
const creds = JSON.parse(fs.readFileSync(path.join(repo, 'NALI-thesis/pilot-credentials.json'), 'utf8'))
const studentPw = creds.students[studentUser]
const supervisorUser = creds.supervisor_username
const supervisorPw = creds.supervisor_password
const thesisFile = path.join(repo, 'docs/demo/demo-thesis.md')
const TITLE = 'Human-in-the-Loop Review of AI-Assisted Academic Writing'
const APP = 'http://localhost:5173/'
const W = 1600
const H = 900

fs.mkdirSync(outDir, { recursive: true })
const browser = await chromium.launch()
const context = await browser.newContext({
  viewport: { width: W, height: H },
  recordVideo: { dir: outDir, size: { width: W, height: H } },
})

// Synthetic cursor, click ripple and caption bar drawn inside every page, so
// they land in the recording without any capture-side event logger.
await context.addInitScript(() => {
  const install = () => {
    if (document.getElementById('__demo-cursor')) return
    const style = document.createElement('style')
    style.textContent = `
      #__demo-cursor{position:fixed;left:0;top:0;width:22px;height:22px;z-index:2147483647;pointer-events:none;
        transition:transform .7s cubic-bezier(.22,.8,.26,1);transform:translate(800px,450px)}
      #__demo-cursor svg{filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))}
      .__demo-ripple{position:fixed;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;z-index:2147483646;
        pointer-events:none;border:3px solid #2563eb;animation:__r .55s ease-out forwards}
      @keyframes __r{from{transform:scale(.3);opacity:.9}to{transform:scale(1.4);opacity:0}}
      #__demo-caption{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:2147483645;pointer-events:none;
        max-width:1100px;padding:14px 26px;border-radius:14px;background:rgba(15,23,42,.88);color:#fff;
        font:600 22px/1.35 system-ui,-apple-system,sans-serif;text-align:center;opacity:0;transition:opacity .35s}
      #__demo-caption small{display:block;font-weight:500;font-size:15px;color:#93c5fd;letter-spacing:.06em;text-transform:uppercase;margin-bottom:4px}`
    document.head.appendChild(style)
    const c = document.createElement('div')
    c.id = '__demo-cursor'
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>'
    document.body.appendChild(c)
    const cap = document.createElement('div')
    cap.id = '__demo-caption'
    document.body.appendChild(cap)
    const last = window.__demoCursor
    if (last) c.style.transform = `translate(${last.x}px,${last.y}px)`
  }
  window.__demoMove = (x, y) => {
    install()
    window.__demoCursor = { x, y }
    document.getElementById('__demo-cursor').style.transform = `translate(${x}px,${y}px)`
  }
  window.__demoRipple = (x, y) => {
    const r = document.createElement('div')
    r.className = '__demo-ripple'
    r.style.left = `${x}px`
    r.style.top = `${y}px`
    document.body.appendChild(r)
    setTimeout(() => r.remove(), 700)
  }
  window.__demoCaption = (label, text) => {
    install()
    const cap = document.getElementById('__demo-caption')
    if (!text) { cap.style.opacity = '0'; return }
    cap.innerHTML = (label ? `<small>${label}</small>` : '') + text
    cap.style.opacity = '1'
  }
  document.addEventListener('DOMContentLoaded', install)
})

const page = await context.newPage()
const t0 = Date.now()
const now = () => (Date.now() - t0) / 1000
const marks = { captions: [], wait: null }
const pause = (ms) => page.waitForTimeout(ms)

async function caption(label, text, hold = 2600) {
  marks.captions.push({ t: now(), label, text })
  await page.evaluate(([l, t]) => window.__demoCaption(l, t), [label, text])
  await pause(hold)
}

async function pointAt(locator) {
  await locator.scrollIntoViewIfNeeded()
  const box = await locator.boundingBox()
  const x = Math.round(box.x + Math.min(box.width / 2, 120))
  const y = Math.round(box.y + box.height / 2)
  await page.evaluate(([px, py]) => window.__demoMove(px, py), [x, y])
  await pause(800)
  return { x, y }
}

async function click(locator) {
  const { x, y } = await pointAt(locator)
  await page.evaluate(([px, py]) => window.__demoRipple(px, py), [x, y])
  await locator.click()
  await pause(700)
}

async function type(locator, text) {
  await click(locator)
  await locator.fill('')
  await locator.pressSequentially(text, { delay: 28 })
  await pause(400)
}

async function scrollTo(locator) {
  await locator.evaluate((el) => el.scrollIntoView({ behavior: 'smooth', block: 'center' }))
  await pause(1300)
}

async function signIn(user, pw) {
  await page.goto(APP)
  await pause(1200)
  await type(page.locator('#login-username'), user)
  await click(page.locator('#login-password'))
  await page.locator('#login-password').fill(pw)
  await pause(400)
  await click(page.locator('button.auth-submit'))
  await page.waitForLoadState('networkidle')
  await pause(1500)
}

async function card(kicker, heading, sub, hold) {
  await page.setContent(`<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
    background:radial-gradient(circle at 30% 20%,#1e3a8a,#0f172a 70%);font-family:system-ui,-apple-system,sans-serif;color:#fff">
    <div style="text-align:center;max-width:1100px;padding:40px">
      <div style="font-size:20px;letter-spacing:.18em;color:#93c5fd;font-weight:600">${kicker}</div>
      <div style="font-size:64px;font-weight:800;margin:18px 0 14px;letter-spacing:-.02em">${heading}</div>
      <div style="font-size:26px;color:#cbd5e1;line-height:1.45">${sub}</div>
    </div></body></html>`)
  await pause(hold)
}

try {
// ---- Title -----------------------------------------------------------------
await card('VERILEARN · AI LEARNING CYCLE', 'Human-in-the-loop thesis verification',
  'A walkthrough from the student’s upload to the supervisor’s decision.<br>Demo data only — pilot test accounts and a synthetic thesis.', 4500)

// ---- Part 1: Student --------------------------------------------------------
await card('PART 1', 'The student', 'Upload a draft, let AI check the sources, wait for human review.', 2600)
await signIn(studentUser, studentPw)
await caption('Student · Stage 1', 'The student signs in and lands on their thesis workspace.')

await click(page.getByRole('button', { name: 'New submission' }).first())
await caption('Student · Stage 1', 'A new submission creates the record. Supervisor details are prefilled from the assignment.', 2200)
await type(page.locator('#submission-title'), TITLE)
await type(page.locator('#submission-programme'), 'BSc Computer Science')
await click(page.locator('button[type=submit]', { hasText: 'Create submission' }))
await page.waitForLoadState('networkidle')
await caption('Student · Stage 1', 'Next step: upload the first draft. Every upload becomes a new, auditable version.')

const fileInput = page.locator('#thesis-file-input')
await pointAt(fileInput)
await fileInput.setInputFiles(thesisFile)
await pause(800)
await click(page.getByRole('button', { name: /Submit first draft/ }))

// ---- AI verification wait (sped up in post) ---------------------------------
marks.wait = { start: now() }
await caption('AI verification · Stages 2–3', 'Claude checks every citation and claim — Crossref / DOI lookups, then an AI plausibility check.', 0)
await page.getByText('CHECK COMPLETE', { exact: false }).first().waitFor({ timeout: 8 * 60 * 1000 })
marks.wait.end = now()
await pause(1500)
await caption('Risk routing · Stage 4', 'Check complete. The draft is routed to the supervisor — a finished check is never an approval.', 3400)
await scrollTo(page.getByText('At a glance').first())
await caption('Student · waiting', 'The student can see the stage, the rubric state, and that the supervisor now decides.', 3000)

await click(page.getByRole('button', { name: 'Sign out' }))
await pause(1200)

// ---- Part 2: Supervisor -----------------------------------------------------
await card('PART 2', 'The supervisor', 'Review the routed case, check the evidence, decide.', 2600)
await signIn(supervisorUser, supervisorPw)
await caption('Supervisor · Stage 5', 'The review queue lists every case routed for human judgement, high risk first.', 3200)
await pointAt(page.getByText('WHY IT WAS ROUTED', { exact: false }).first())
await caption('Supervisor · Stage 5', 'Each row shows the risk band, rubric score out of 20, confidence, and why it was routed.', 3000)

await click(page.getByRole('button', { name: new RegExp(TITLE) }).first())
await page.waitForLoadState('networkidle')
await scrollTo(page.getByText('Evidence record').first())
await caption('Supervisor · Evidence record', 'Score, risk, confidence and priority sit together with the routing reason.', 3200)

const flagged = page.getByText('Citation fabrication rates in undergraduate theses').first()
await scrollTo(flagged)
await pointAt(flagged)
await caption('Supervisor · Evidence record', 'This reference could not be confirmed. The AI says so plainly — absence is not proof of fabrication.', 3800)
const matched = page.getByText('METADATA MATCHED', { exact: false }).first()
await scrollTo(matched)
await pointAt(matched)
await caption('Supervisor · Evidence record', 'Verified references show the Crossref match: DOI, title, author and year.', 3200)

const decisionBox = page.locator('textarea[placeholder*="Comments are required"]')
await scrollTo(decisionBox)
await caption('Supervisor · Decision', 'The supervisor makes the call — approve, request revision, or reject — with a comment.', 2600)
await type(decisionBox, 'Reference [3] (Hamid & Rahman, 2024) could not be found in Crossref and the DOI does not resolve. Please replace it with a verifiable source or remove the claim it supports, then resubmit.')
await click(page.getByRole('button', { name: 'Revision', exact: true }))
await page.waitForLoadState('networkidle')
await pause(1500)
await caption('Supervisor · Decision', 'The decision is stored with the comment, timestamp and an audit event.', 3000)

await click(page.getByRole('button', { name: 'Sign out' }))
await pause(1200)

// ---- Part 3: Back to the student ---------------------------------------------
await card('PART 3', 'Reflection and revision', 'The feedback returns to the student, who revises and resubmits.', 2600)
await signIn(studentUser, studentPw)
await click(page.getByText(TITLE).first())
await page.waitForLoadState('networkidle')
const feedback = page.getByText('Supervisor feedback').first()
await scrollTo(feedback)
await caption('Student · Stage 6', 'The supervisor’s feedback appears, explaining what to fix and why.', 3600)
await scrollTo(page.locator('#thesis-file-input'))
await caption('Student · Stage 6', 'The revised draft is uploaded as version 2 — earlier versions and analyses are never overwritten.', 3600)
await page.evaluate(() => window.__demoCaption('', ''))

// ---- Outro --------------------------------------------------------------------
await card('VERILEARN', 'AI supports review.<br>Academic judgement stays human.',
  'Submit → AI verification → reference check → risk routing → supervisor review → reflection & revision', 5000)

} catch (err) {
  await page.screenshot({ path: path.join(outDir, 'failure.png') }).catch(() => {})
  console.error(err.message.split('\n')[0])
  process.exitCode = 1
}

fs.writeFileSync(path.join(outDir, 'marks.json'), JSON.stringify(marks, null, 2))
const video = page.video()
await context.close()
await browser.close()
fs.renameSync(await video.path(), path.join(outDir, 'raw.webm'))
console.log('recorded', JSON.stringify(marks.wait))

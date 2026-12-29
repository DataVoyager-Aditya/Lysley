// The app: the home page, a course, a lesson, and the page that shows how a course is made.
//
// Every page has an address after the #, such as #/c/sewing.hi/3 for the third lesson. What a learner has done stays in this browser.

import { Bubbles, pack } from './bubbles.js'

// Our code for each language: [its own name, its first letter, the font for its letters]
const LANGUAGES = {
  hi: ['हिन्दी', 'अ', '"Anek Devanagari"'], bn: ['বাংলা', 'অ', '"Anek Bangla"'], ta: ['தமிழ்', 'அ', '"Anek Tamil"'],
  te: ['తెలుగు', 'అ', '"Anek Telugu"'], mr: ['मराठी', 'ळ', '"Anek Devanagari"'], gu: ['ગુજરાતી', 'અ', '"Anek Gujarati"'],
  kn: ['ಕನ್ನಡ', 'ಅ', '"Anek Kannada"'], ml: ['മലയാളം', 'അ', '"Anek Malayalam"'], pa: ['ਪੰਜਾਬੀ', 'ਅ', '"Anek Gurmukhi"'],
  od: ['ଓଡ଼ିଆ', 'ଅ', '"Anek Odia"'], en: ['English', 'A', 'Montreal'],
}
const WORLDS = ['rose', 'leaf', 'gold', 'iris'] // the colours of the courses, in app.css
const main = document.querySelector('#main')

// ---------- small helpers ----------

// Makes an element. Text always goes in as text, so nothing from YouTube or the AI can become code
function make(tag, about = {}, ...inside) {
  const element = document.createElement(tag)
  for (const [name, thing] of Object.entries(about)) {
    if (name.startsWith('on')) element.addEventListener(name.slice(2), thing)
    else if (thing !== undefined && thing !== false) element.setAttribute(name, thing === true ? '' : thing)
  }
  element.append(...inside.flat().filter(one => one || one === 0))
  return element
}

const ask = async address => {
  const answer = await fetch(address)
  if (!answer.ok) throw new Error(address)
  return answer.json()
}

const kept = {
  get: (name, otherwise) => { try { return JSON.parse(localStorage.getItem(`lysley.${name}`)) ?? otherwise } catch { return otherwise } },
  set: (name, thing) => { try { localStorage.setItem(`lysley.${name}`, JSON.stringify(thing)) } catch { /* a private window */ } },
}

let words = {}
const dictionaries = {}

// From here on, the app speaks this language
async function speak(language) {
  dictionaries[language] ??= Promise.all([ask('words/en.json'), language === 'en' ? {} : ask(`words/${language}.json`).catch(() => ({}))])
  const [english, own] = await dictionaries[language]
  words = { ...english, ...own }
  document.documentElement.lang = language === 'od' ? 'or' : language
}

const say = (name, things = {}) => words[name].replace(/\{(\w+)\}/g, (_, one) => things[one])
const mine = () => kept.get('language') || navigator.languages.map(one => one.split('-')[0]).map(one => one === 'or' ? 'od' : one).find(one => LANGUAGES[one]) || 'en'
const firstLetter = (text, language) => [...new Intl.Segmenter(language, { granularity: 'grapheme' }).segment(text.trim())][0].segment

async function letterOf(course) {
  const letter = firstLetter(course.name, course.language)
  return pack(letter, /^[\u0000-\u024f]/.test(letter) ? 'Montreal' : LANGUAGES[course.language][2])
}

// ---------- the courses, and what the learner has done ----------

let shelf
const courses = {}
const theShelf = async () => shelf = (await ask('courses').catch(() => ask('courses.json'))).map((one, number) => ({ ...one, world: WORLDS[number % WORLDS.length] }))

async function theCourse(id, refresh = false) {
  shelf ?? await theShelf()
  const cover = shelf.find(one => one.id === id)
  if (!cover) return null
  if (refresh || !courses[id]) {
    const previous = courses[id]
    courses[id] = ask(`courses/${id}`).catch(() => previous || ask(`courses/${id}.json`))
  }
  const { parts, in_progress, planned_parts, daily_minutes, study_days = [], minimum_clip_seconds, video_requested, outcome } = await courses[id]
  const goals = parts.flatMap(part => part.goals.map(goal => ({ ...goal, concept: part.id, module: part.name, subject: part.subject || part.name })))
  return { ...cover, in_progress, planned_parts, daily_minutes, study_days, minimum_clip_seconds, video_requested, outcome, completed_parts: parts.length, goals }
}

// Which questions of a goal the learner has answered. The goal itself is the name, because its number can change
const solved = (course, goal) => kept.get('solved', {})[course.id]?.[goal.goal] || []
const isDone = (course, goal) => solved(course, goal).length >= Math.max(goal.questions.length, 1)
const shareDone = course => course.goals.filter(goal => isDone(course, goal)).length / course.goals.length

function solve(course, goal, question) {
  const all = kept.get('solved', {})
  const those = (all[course.id] ??= {})[goal.goal] ??= []
  if (!those.includes(question)) those.push(question)
  kept.set('solved', all)
}

function recordPractice(goal, question, correct) {
  const mastery = kept.get('mastery', {})
  const concept = mastery[goal.concept] ??= { name: goal.module, subject: goal.subject, answers: {} }
  const key = JSON.stringify([goal.goal, question])
  const now = Date.now()
  concept.answers[key] ??= correct
  concept.answers = Object.fromEntries(Object.entries(concept.answers).slice(-40))
  concept.updated = now
  const reviews = concept.reviews ??= {}
  if (!correct) {
    reviews[key] = { goal: goal.goal, after: now + 86400000 }
  } else if (reviews[key] && now >= reviews[key].after) {
    concept.answers[key] = true
    delete reviews[key]
  }
  kept.set('mastery', mastery)
}

function masteryForPlanning() {
  return Object.values(kept.get('mastery', {})).sort((a, b) => b.updated - a.updated).slice(0, 24).flatMap(concept => {
    const attempts = Object.values(concept.answers)
    if (!attempts.length) return []
    if (attempts.length === 1 && attempts[0]) return []
    return [[concept.name.slice(0, 200), concept.subject.slice(0, 200), Math.round(attempts.filter(Boolean).length * 100 / attempts.length)]]
  })
}

// ---------- home ----------

async function home() {
  await Promise.all([speak(mine()), theShelf()])
  const canMake = await ask('maker').then(now => now, () => null)
  const language = mine()
  const picker = make('select', { class: 'language-select', 'aria-label': say('languages'), onchange: event => choose(event.target.value) },
    Object.entries(LANGUAGES).map(([code, [name]]) => make('option', { value: code, lang: code === 'od' ? 'or' : code, selected: code === language }, name)))
  const canvas = make('canvas', { 'aria-hidden': 'true' })
  const script = make('span', { class: 'hero-language' })
  const motion = make('button', { class: 'hero-motion', type: 'button', hidden: true })
  const headline = language === 'en' ? ['Learn in the language ', make('em', {}, 'you think in.')] : [say('headline')]
  const hero = make('section', { class: 'hero wrap' },
    make('div', { class: 'hero-copy' }, make('h1', {}, headline), make('p', {}, say('about'))),
    make('figure', { class: 'hero-art', 'data-room': true }, canvas, make('figcaption', {}, script, motion)))
  const page = [
    make('header', { class: 'top wrap' }, logo(), make('nav', { class: 'nav-chip' },
      canMake && make('a', { href: '#/new' }, say('new_course')),
      make('a', { href: '#/library' }, say('all_courses')),
      make('a', { href: '/landing/' }, say('landing_page'))), picker),
    hero,
    ...(canMake ? [make('section', { id: 'new', class: 'composer wrap' }, wishForm(canMake))] : []),
    make('section', { id: 'library', class: 'library wrap', 'aria-labelledby': 'library-title' },
      make('h2', { id: 'library-title' }, say('all_courses')),
      shelf.length ? make('div', { class: 'shelf' }, shelf.map(cover)) : make('p', { class: 'quiet' }, say('library_empty'))),
    footer(),
  ]
  return [page, () => animateScripts(canvas, script, motion, language)]
}

let brandShape

function animateScripts(canvas, script, motion, language) {
  const bubbles = new Bubbles(canvas, { some: .1 })
  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  const codes = Object.keys(LANGUAGES)
  let index = codes.indexOf(language), timer, playing = !calm.matches, pending = 0

  async function show(code, immediately = false) {
    const frame = ++pending
    const [name, letter, font] = LANGUAGES[code]
    const shape = await pack(letter, font)
    if (!canvas.isConnected || frame !== pending) return
    bubbles.show(shape, { at_once: immediately })
    script.textContent = name
    script.lang = code === 'od' ? 'or' : code
  }

  function tick() {
    if (!canvas.isConnected || !playing) return
    if (!document.hidden) {
      index = (index + 1) % codes.length
      void show(codes[index])
    }
    timer = setTimeout(tick, 2600)
  }

  function button() {
    const label = say(playing ? 'pause_animation' : 'play_animation')
    motion.setAttribute('aria-label', label)
    motion.title = label
    motion.textContent = playing ? 'Ⅱ' : '▶'
  }

  button()
  motion.hidden = false
  motion.addEventListener('click', () => {
    playing = !playing
    button()
    clearTimeout(timer)
    if (playing) tick()
  })

  if (calm.matches) {
    void show(language, true)
    return
  }
  brandShape ??= fetch('brand/lysley-mark.svg').then(response => response.text()).then(svg => {
    const drawing = new DOMParser().parseFromString(svg, 'image/svg+xml')
    return [...drawing.querySelectorAll('circle')].map(circle => ({
      x: Number(circle.getAttribute('cx')) / 640 + .026,
      y: Number(circle.getAttribute('cy')) / 640 - .006,
      r: Number(circle.getAttribute('r')) / 640,
    }))
  }).catch(() => [])
  brandShape.then(shape => {
    if (!canvas.isConnected || pending) return
    if (shape.length) bubbles.show(shape, { at_once: true })
    else void show(language, true)
    if (!playing) return
    timer = setTimeout(() => {
      void show(language)
      timer = setTimeout(tick, 2600)
    }, 850)
  })
}

async function choose(code) {
  kept.set('language', code)
  await open()
}

function wishForm(now) {
  if (now.state === 'working' || now.state === 'queued') {
    const status = now.state === 'queued' ? say('queue_position', { n: now.position }) : say('your_course_working')
    return make('div', { class: 'composer-busy' }, make('p', { class: 'busy' }, status),
      make('a', { class: 'pill', href: '#/making' }, now.wish, arrow()))
  }
  const input = make('input', { id: 'course-wish', name: 'wish', maxlength: 200, autocomplete: 'off', required: true, placeholder: say('wish_example') })
  const submit = make('button', { class: 'pill primary' }, say('make'), arrow())
  const problem = make('p', { class: 'busy', role: 'status', hidden: true })
  const diagnostic = make('div', { class: 'placement' })
  const saved = kept.get('preferences', {})
  const fields = {}
  const choice = (name, values, initial) => {
    const select = make('select', { name }, values.map(value => make('option', { value }, say(`learn_${value}`))))
    select.value = saved[name] ?? initial
    if (!select.value) select.value = initial
    fields[name] = select
    return make('label', {}, say(`learn_${name}`), select)
  }
  const field = (name, settings, initial = '') => {
    const control = make('input', { name, ...settings })
    control.value = saved[name] ?? initial
    fields[name] = control
    return make('label', {}, say(`learn_${name}`), control)
  }
  const core = make('div', { class: 'learner-fields' },
    choice('level', ['beginner', 'familiar', 'advanced'], 'beginner'),
    choice('scope', ['essentials', 'standard', 'deep'], 'standard'),
    field('minutes', { type: 'number', min: 5, max: 240, required: true }, 30),
    choice('pace', ['short', 'balanced', 'long'], 'balanced'))
  const extra = make('details', { class: 'learner-extra' }, make('summary', {}, say('learn_more')),
    make('div', { class: 'learner-fields' },
      choice('style', ['examples', 'practice', 'theory'], 'examples'),
      choice('sources', ['video', 'written'], 'video'),
      field('deadline', { type: 'date' }),
      field('reason', { maxlength: 160 }),
      field('background', { maxlength: 100 }),
      field('known', { maxlength: 200 })))
  input.value = kept.get('wish', '')
  const levelCheck = make('button', { type: 'button', class: 'secondary' }, say('learn_check'))
  const form = make('form', { class: 'learner-form' },
    make('div', { class: 'wish' }, make('label', { for: 'course-wish' }, say('wish')), input),
    core, extra, make('div', { class: 'form-actions' }, levelCheck, submit))
  let placement = kept.get('placement', null)
  const collect = () => {
    const preferences = Object.fromEntries(Object.entries(fields).map(([name, field]) => [name, field.value]))
    preferences.minutes = Number(preferences.minutes)
    kept.set('preferences', preferences)
    kept.set('wish', input.value.trim())
    const wish = input.value.trim(), language = mine()
    const signature = JSON.stringify([wish, language, preferences.background])
    const score = placement?.signature === signature ? placement.score : -1
    return { wish, language, signature, profile: { ...preferences, mastery: masteryForPlanning(), placement: score } }
  }
  const request = async (address, payload) => {
    submit.disabled = levelCheck.disabled = true
    problem.hidden = true
    try {
      const response = await fetch(address, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      const result = await response.json()
      if (response.ok) return result
      throw new Error(result.problem || say('failed'))
    } catch (error) {
      problem.textContent = error.message
      problem.hidden = false
    } finally {
      submit.disabled = levelCheck.disabled = false
    }
  }
  form.addEventListener('submit', async event => {
    event.preventDefault()
    if (!input.value.trim()) return input.focus()
    if (await request('maker', collect())) location.hash = '#/making'
  })
  levelCheck.addEventListener('click', async () => {
    if (!form.reportValidity() || !input.value.trim()) return input.focus()
    diagnostic.textContent = say('learn_check_loading')
    const payload = collect()
    const result = await request('placement', payload)
    if (!result) return diagnostic.replaceChildren()
    let correct = 0
    const show = index => {
      if (index === result.questions.length) {
        placement = { signature: payload.signature, score: correct }
        kept.set('placement', placement)
        diagnostic.replaceChildren(make('p', { role: 'status' }, say('learn_check_done', { n: correct })))
        return
      }
      const question = result.questions[index]
      const choose = answer => {
        if (answer === question.right) correct += 1
        show(index + 1)
      }
      const heading = make('h2', { tabindex: '-1' }, question.question)
      diagnostic.replaceChildren(make('p', {}, say('question', { n: index + 1, all: result.questions.length })), heading,
        make('div', { class: 'placement-choices' }, [...question.choices, say('learn_unsure')].map((text, answer) =>
          make('button', { type: 'button', onclick: () => choose(answer) }, text))))
      heading.focus({ preventScroll: true })
    }
    show(0)
  })
  return make('div', {}, form, problem, diagnostic)
}

function cover(course) {
  const canvas = make('canvas', { 'aria-hidden': 'true' })
  const panel = make('a', { class: `cover ${course.world}`, href: `#/c/${course.id}`, lang: course.language, 'data-room': true, 'data-course': course.id },
    make('div', { class: 'cover-art' }, canvas),
    make('div', { class: 'cover-copy' },
      make('p', { class: 'cover-language' }, LANGUAGES[course.language][0]),
      make('h3', {}, course.name),
      course.language !== mine() && course.in_english && make('p', { class: 'cover-english', lang: 'en' }, course.in_english),
      make('p', { class: 'facts', lang: document.documentElement.lang }, `${say('lessons', { n: course.lessons })} · ${say('with_video', { n: course.with_video })}`),
      arrow('↗')))
  letterOf(course).then(async letter => {
    const bubbles = new Bubbles(canvas)
    bubbles.share = shareDone(await theCourse(course.id))
    bubbles.show(letter, { at_once: true })
  })
  return panel
}

const logo = () => make('a', { class: 'logo', href: '#/', 'aria-label': 'Lysley' })
const arrow = (symbol = '→') => make('span', { class: 'arrow', 'aria-hidden': 'true' }, symbol)

const footer = () => make('footer', { class: 'foot' },
  make('div', { class: 'wrap foot-inner' }, logo(), make('p', {}, say('credit')),
    make('nav', {}, make('a', { class: 'link', href: '#/privacy' }, say('privacy')),
      make('a', { class: 'link', href: 'https://www.youtube.com/t/terms', target: '_blank', rel: 'noopener' }, say('youtube_terms')))))

// ---------- a course ----------

async function coursePage(id) {
  const course = await theCourse(id)
  if (!course) return gone()
  await speak(course.language)
  document.title = `${course.name} | Lysley`
  const canvas = make('canvas', { 'aria-hidden': 'true' })
  const next = course.goals.findIndex(goal => !isDone(course, goal))
  const begun = course.goals.some(goal => solved(course, goal).length)
  const label = next < 0 ? say('once_more') : begun ? say('go_on', { n: next + 1 }) : say('start')
  const mastery = kept.get('mastery', {})
  const review = course.goals.findIndex(goal => Object.values(mastery[goal.concept]?.reviews || {})
    .some(due => due.goal === goal.goal && Date.now() >= due.after))
  const completed = course.goals.filter(goal => isDone(course, goal)).length
  const progress = say('lessons_complete', { n: completed, all: course.goals.length })
  const modules = new Map()
  course.goals.forEach((goal, i) => {
    if (!modules.has(goal.concept)) modules.set(goal.concept, { name: goal.module, rows: [] })
    modules.get(goal.concept).rows.push(make('li', {}, make('a', { href: `#/c/${id}/${i + 1}` },
      bubble(course, goal, i), make('span', { class: 'lesson-name' }, nameOf(goal),
        goal.skills?.length && make('span', { class: 'lesson-coverage' }, goal.skills.join(' · '))),
      make('span', { class: 'length' }, goal.clips.length ? length(goal.clips[0]) : !goal.reading && say('steps_only'),
        goal.reading && make('span', { class: 'study-day' }, say('reading_badge')),
        course.study_days[i] && make('span', { class: 'study-day' }, say('learn_study_day', { n: course.study_days[i] }))), arrow())))
  })
  const page = [
    make('header', { class: 'top wrap' }, logo(), make('a', { class: 'back secondary', href: '#/library' }, arrow('←'), say('all_courses'))),
    make('section', { class: `course-top wrap ${course.world}`, 'data-room': true, 'data-course': course.id },
      make('div', { class: 'course-copy' },
        make('p', { class: 'meta' }, `${LANGUAGES[course.language][0]} · ${say('with_video', { n: course.with_video })}`),
        make('h1', {}, course.name),
        course.outcome && make('p', { class: 'course-outcome' }, course.outcome),
        make('div', { class: 'course-actions' },
          make('a', { class: 'pill primary', href: `#/c/${id}/${Math.max(next, 0) + 1}` }, label, arrow()),
          make('div', { class: 'course-progress' },
            make('progress', { value: completed, max: course.goals.length, 'aria-label': progress }),
            make('p', {}, progress))),
        course.in_progress && make('p', { class: 'quiet' }, say('parts_progress', { n: course.completed_parts, all: course.planned_parts })),
        course.daily_minutes && make('p', { class: 'quiet' }, say('learn_daily_plan', { n: course.daily_minutes })),
        review >= 0 && make('a', { class: 'link review-due', href: `#/c/${id}/${review + 1}` }, say('learn_review_due', { lesson: nameOf(course.goals[review]) }))),
      make('div', { class: 'course-art' }, canvas)),
    make('section', { class: 'lessons wrap', 'aria-labelledby': 'lessons-title' },
      make('h2', { id: 'lessons-title' }, say('all_lessons')),
      [...modules.values()].map(({ name, rows }) => make('div', { class: 'module' },
        modules.size > 1 && make('h3', {}, name), make('ol', {}, rows)))),
    footer(),
  ]
  return [page, async () => {
    const bubbles = new Bubbles(canvas)
    bubbles.show(await letterOf(course), { at_once: true })
    setTimeout(() => bubbles.fill(shareDone(course)), 500)
  }]
}

const nameOf = goal => goal.title || goal.goal
const bubble = (course, goal, i, more = {}) => make('span', { class: `bubble${isDone(course, goal) ? ' done' : ''}`, ...more }, String(i + 1))
const clock = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
const length = clip => clock(clip.ends - clip.starts)

// ---------- a lesson ----------

async function lessonPage(id, number) {
  const cached = Boolean(courses[id])
  let course = await theCourse(id), goal = course?.goals[number - 1]
  if (cached && goal && (missingReading(goal) || missingReading(goal.bridge))) {
    course = await theCourse(id, true)
    goal = course?.goals[number - 1]
  }
  if (!goal) return gone()
  await speak(course.language)
  document.title = `${nameOf(goal)} | Lysley`
  const dots = make('ol', {}, course.goals.map((one, i) => make('li', {}, make('a', {
    class: `bubble${isDone(course, one) ? ' done' : ''}`, href: `#/c/${id}/${i + 1}`, 'aria-label': `${say('lesson', { n: i + 1 })}: ${nameOf(one)}`,
    'aria-current': i === number - 1 && 'step', title: nameOf(one) }, String(i + 1)))))
  const steps = make('ol', { class: 'steps' }, goal.steps.map(step => make('li', {}, make('span', {}, inline(step)))))
  const next = course.goals[number]
  const previous = course.goals[number - 2]
  const primary = goal.clips[0]
  const shorterClip = primary && primary.ends - primary.starts < course.minimum_clip_seconds
  const reading = readingsFor(goal)
  const [player, startPlayer] = goal.clips.length ? video(goal.clips, course.language) : [null, () => {}]
  const needsReading = missingReading(goal)
  const [bridgePlayer, startBridge] = goal.bridge?.clip ? video([goal.bridge.clip], course.language) : [null, () => {}]
  const page = [
    make('header', { class: 'bar' }, make('div', { class: 'wrap bar-inner' },
      make('a', { href: `#/c/${id}` }, arrow('←'), make('span', {}, course.name)), dots)),
    make('section', { class: 'lesson-top wrap' },
      make('p', { class: 'meta' }, say('lesson', { n: number }),
        course.study_days[number - 1] && ` · ${say('learn_study_day', { n: course.study_days[number - 1] })}`),
      make('h1', {}, nameOf(goal)),
      shorterClip && make('p', { class: 'quiet' }, say('learn_shorter_fallback', { n: course.minimum_clip_seconds / 60 }))),
    goal.bridge ? bridgeCard(goal.bridge, bridgePlayer, id, number, goal.reading)
      : previous && goal.transition && make('aside', { class: 'transition wrap' },
        make('p', {}, say('written_transition', { previous: nameOf(previous) })),
        make('p', {}, inline(goal.transition))),
    make('section', { class: `teach wrap${player || reading ? '' : ' alone'}` },
      (player || reading) && make('div', { class: 'reading-stack' }, goal.primary_source === 'reading' ? [reading, player] : [player, reading]),
      reading && !player && !goal.reading_required
        ? make('details', { class: 'lesson-notes' }, make('summary', {}, say('written_steps')), steps)
        : make('div', { class: 'lesson-notes' }, make('h2', {}, say(player || reading ? 'written_steps' : 'lysley_explanation')),
          needsReading && automaticReading(id, number, 'lesson', goal.reading_required),
          !reading && !needsReading && goal.reading_required && make('p', { class: 'quiet' }, say('paper_not_found')), steps)),
    goal.questions.length ? quiz(course, goal, () => dots.children[number - 1].firstChild.classList.add('done')) : null,
    make('a', { class: `onward wrap ${course.world}`, href: next ? `#/c/${id}/${number + 1}` : `#/c/${id}`, onclick: () => goal.questions.length || solve(course, goal, 0) },
      make('div', {}, make('p', { class: 'meta' }, next ? say('next_lesson') : say('all_lessons')), make('h2', {}, next ? nameOf(next) : course.name)), arrow()),
    footer(),
  ].filter(Boolean)
  return [page, () => {
    startBridge()
    startPlayer()
    dots.children[number - 1].scrollIntoView({ block: 'nearest', inline: 'center' })
    resolveMissingReadings()
  }]
}

function bridgeCard(bridge, player, id, number, lessonReading) {
  const reading = readingsFor(bridge, lessonReading)
  const source = player || reading
  const showSteps = !source || bridge.reading_required
  return make('aside', { class: 'transition bridge wrap', 'aria-labelledby': 'bridge-title' },
    make('p', { class: 'meta' }, say('bridge_label')),
    make('h2', { id: 'bridge-title' }, bridge.title),
    bridge.primary_source === 'reading' ? [reading, player] : [player, reading],
    showSteps && make('p', {}, inline(bridge.explanation)),
    showSteps && make('ol', {}, bridge.steps.map(step => make('li', {}, inline(step)))),
    missingReading(bridge) && automaticReading(id, number, 'bridge', bridge.reading_required),
    !bridge.reading && !missingReading(bridge) && bridge.reading_required && make('p', { class: 'quiet' }, say('paper_not_found')),
    make('details', {}, make('summary', {}, inline(bridge.check)), make('p', {}, inline(bridge.answer))))
}

function readingsFor(item, shared) {
  const seen = new Set([shared, ...(shared?.related_readings || [])].filter(Boolean).map(source => source.url))
  const sources = [item.reading, ...(item.related_readings || []), ...(item.reading?.related_readings || [])]
  const cards = []
  for (const source of sources) {
    if (!source || seen.has(source.url)) continue
    const card = readingCard(source)
    if (card) {
      seen.add(source.url)
      cards.push(card)
    }
  }
  return cards.length ? make('div', { class: 'reading-stack' }, cards) : null
}

const missingReading = item => item && !item.reading && (item.reading_status === 'unavailable' ||
  (!item.reading_status && (item.reading_required || !(item.clip || item.clips?.length))))
const readingLookups = new Map()

function requestReading(key, kind) {
  if (!readingLookups.has(key)) {
    const route = key.slice(0, key.lastIndexOf('/'))
    const pending = fetch(`/courses/${route}/reading`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind }),
    }).then(async response => {
      const result = await response.json()
      if (!response.ok) throw new Error(result.problem || say('reading_failed'))
      return result.reading
    }).finally(() => readingLookups.delete(key))
    readingLookups.set(key, pending)
  }
  return readingLookups.get(key)
}

function automaticReading(id, number, kind, required) {
  const panel = make('p', { class: 'quiet', role: 'status', 'data-reading-kind': kind })
  const key = `${id}/${number}/${kind}`
  panel.resolveReading = async () => {
    if (!panel.isConnected) return
    const cooldownKey = 'reading-no-match-v2'
    if (Date.now() - (kept.get(cooldownKey, {})[key] || 0) < 30 * 60 * 1000) {
      if (required) panel.textContent = say('paper_not_found')
      return
    }
    panel.textContent = say('reading_searching')
    try {
      const reading = await requestReading(key, kind)
      if (reading) {
        delete courses[id]
        panel.replaceWith(readingsFor({ reading }))
        return
      }
      const recent = kept.get(cooldownKey, {})
      recent[key] = Date.now()
      kept.set(cooldownKey, Object.fromEntries(Object.entries(recent).slice(-64)))
    } catch {
      // A later visit can retry a temporary provider error.
    }
    panel.textContent = required ? say('paper_not_found') : ''
  }
  return panel
}

async function resolveMissingReadings() {
  for (const panel of main.querySelectorAll('[data-reading-kind]')) await panel.resolveReading()
}

function readingCard(reading) {
  if (!reading) return null
  let url
  try { url = new URL(reading.url) } catch { return null }
  if (url.protocol !== 'https:') return null
  const english = reading.language === 'en' && document.documentElement.lang !== 'en'
  return make('section', { class: 'reading-card' },
    make('p', { class: 'meta' }, say('read_section')),
    make('h2', { lang: reading.language }, reading.section),
    make('p', { class: 'reading-source', lang: reading.language }, reading.title, ' · ', reading.publisher),
    make('p', { class: 'reading-focus' }, say('reading_focus', { focus: reading.focus })),
    english && make('p', { class: 'quiet' }, say('reading_english')),
    make('a', { class: 'secondary', href: url.href, target: '_blank', rel: 'noopener noreferrer' }, say('reading_open'), arrow('↗')))
}

// The clip plays in YouTube's own player, and nothing lies on top of it. The title and the channel stay as YouTube gives them
let youtubeAPI
const activePlayers = new Set()

function youtube() {
  if (window.YT?.Player) return Promise.resolve(window.YT)
  youtubeAPI ??= new Promise(resolve => {
    window.onYouTubeIframeAPIReady = () => resolve(window.YT)
    document.head.append(make('script', { src: 'https://www.youtube.com/iframe_api', onerror: () => resolve(null) }))
  })
  return youtubeAPI
}

function video(clips, language) {
  const player = make('div', { class: 'player' }), source = make('div', { class: 'source' })
  const audioHint = make('div', { class: 'audio-hint', role: 'note', hidden: true },
    make('strong', {}, say('english_audio_title')),
    make('p', {}, say('hindi_audio_hint')))
  let currentPlayer
  clips = [...clips].sort((one, other) => Number(other.spoken === language) - Number(one.spoken === language))
  const show = clip => {
    if (currentPlayer) {
      currentPlayer.destroy()
      activePlayers.delete(currentPlayer)
      currentPlayer = null
    }
    const about = new URLSearchParams({ start: clip.starts, end: clip.ends, enablejsapi: 1, origin: location.origin, rel: 0, playsinline: 1, hl: language === 'od' ? 'or' : language })
    const foreign = clip.spoken !== language
    const englishInHindi = language === 'hi' && clip.spoken === 'en'
    audioHint.hidden = !englishInHindi
    if (foreign) { about.set('cc_load_policy', 1); about.set('cc_lang_pref', language === 'od' ? 'or' : language) } // subtitles, if YouTube has any
    const frame = make('iframe', { src: `https://www.youtube-nocookie.com/embed/${encodeURIComponent(clip.video)}?${about}`, title: clip.title,
      allow: 'autoplay; encrypted-media; fullscreen; picture-in-picture', referrerpolicy: 'strict-origin-when-cross-origin' })
    player.replaceChildren(frame)
    youtube().then(api => {
      if (!api || !frame.isConnected) return
      currentPlayer = new api.Player(frame, { events: { onReady: ({ target }) => {
        const state = target.getPlayerState()
        if (frame.isConnected && (state === -1 || state === 5)) {
          target.cueVideoById({ videoId: clip.video, startSeconds: clip.starts, endSeconds: clip.ends })
        }
      } } })
      activePlayers.add(currentPlayer)
    })
    const theirs = LANGUAGES[clip.spoken]?.[0] || clip.spoken
    source.replaceChildren(
      make('p', {}, clip.title, make('br'), make('span', { class: 'quiet' }, clip.channel, foreign && theirs && `. ${say('speaks', { language: theirs })}`),
        make('br'), make('span', {}, say('clip_range', { start: clock(clip.starts), end: clock(clip.ends) })),
        foreign && !englishInHindi && make('span', { class: 'quiet' }, make('br'), say('audio_options'))),
      make('a', { class: 'link', href: `https://www.youtube.com/watch?v=${encodeURIComponent(clip.video)}&t=${clip.starts}s`, target: '_blank', rel: 'noopener' }, say('whole_video')))
  }
  const teachers = clips.length > 1 && make('div', { class: 'teachers' }, clips.map((clip, i) => make('button', { type: 'button', 'aria-pressed': String(!i), onclick: event => {
    for (const one of teachers.children) one.setAttribute('aria-pressed', String(one === event.currentTarget))
    show(clip)
  } }, clip.channel)))
  return [make('div', {}, teachers, audioHint, player, source), () => show(clips[0])]
}

// ---------- the questions ----------

function quiz(course, goal, finished) {
  const box = make('section', { class: `quiz wrap ${course.world}` })
  const show = (number, moved) => {
    const one = goal.questions[number], last = number === goal.questions.length - 1
    let attempted = false
    const verdict = make('div', { class: 'verdict', role: 'status' })
    const buttons = one.choices.map((choice, i) => make('button', { type: 'button', onclick: event => {
      const button = event.currentTarget
      button.disabled = true
      if (!attempted) recordPractice(goal, one.question, i === one.right)
      attempted = true
      if (i !== one.right) {
        button.classList.add('wrong')
        return verdict.replaceChildren(make('div', {}, make('p', {}, make('strong', {}, say('wrong'))),
          make('p', {}, say(goal.clips.length > 1 ? 'learn_try_another_clip' : 'learn_review_steps'))))
      }
      button.classList.add('right')
      for (const other of buttons) other.disabled = true
      solve(course, goal, number)
      if (isDone(course, goal)) finished()
      verdict.replaceChildren(make('div', {}, make('p', {}, make('strong', {}, say('right'))), make('p', {}, inline(one.solution))),
        last ? '' : make('button', { type: 'button', class: 'pill', onclick: () => show(number + 1, true) }, say('next_question')))
    } }, make('i'), make('span', {}, inline(choice))))
    const question = make('div', { class: 'ask', tabindex: '-1' }, paragraphs(one.question))
    box.replaceChildren(make('p', { class: 'count' }, say('question', { n: number + 1, all: goal.questions.length })), question,
      make('div', { class: 'choices' }, buttons), verdict)
    if (moved) { question.focus({ preventScroll: true }); box.scrollIntoView({ block: 'start', behavior: 'smooth' }) }
  }
  const unanswered = goal.questions.findIndex((_, number) => !solved(course, goal).includes(number))
  if (unanswered >= 0) show(unanswered)
  else box.append(make('p', {}, say('done')), make('button', { type: 'button', class: 'pill', onclick: () => show(0, true) }, say('review_quiz')))
  return box
}

// `code` between two backticks
const inline = text => text.split(/`([^`]+)`/).map((piece, i) => i % 2 ? make('code', {}, piece) : piece)

// A question, with its lines of code as code: lines without any letter of an Indian script that belong together
function paragraphs(text) {
  return text.replace(/```\w*\n?/g, '\n\n').split(/\n{2,}/).filter(piece => piece.trim()).map(piece =>
    !/[\u0900-\u0dff]/.test(piece) && (piece.includes('\n') || /[=()[\]:]\s*$/.test(piece)) ? make('pre', {}, make('code', {}, piece.replace(/^\n+|\s+$/g, ''))) : make('p', {}, inline(piece)))
}

// ---------- while a course is being made ----------

async function makingPage() {
  let making = await ask('maker').catch(() => ({ state: 'idle' }))
  if (making.state === 'idle') { location.replace('#/'); return [[], () => {}] }
  await speak(making.language)
  const canvas = make('canvas', { 'aria-hidden': 'true' }), list = make('ol'), clock = make('span'), problem = make('div')
  const progress = make('p', { role: 'status' }), wait = make('span')
  const steps = [['making_lessons', 'lessons', 'lessons'], ['making_videos', 'videos', 'videos_found'], ['making_parts', 'parts', 'parts_chosen'], ['making_writing']]
  const page = [
    make('header', { class: 'top wrap' }, logo(), make('a', { class: 'back secondary', href: '#/library' }, arrow('←'), say('all_courses'))),
    make('section', { class: 'making wrap', 'data-room': true },
      make('div', { class: 'making-card' }, make('h1', {}, making.wish), progress, list,
        make('div', { class: 'patience' }, wait, clock), problem),
      make('div', { class: 'making-art' }, canvas)),
  ]
  return [page, async () => {
    const [, letter, font] = LANGUAGES[making.language]
    const all = await pack(letter, font), bubbles = new Bubbles(canvas, { some: 0.09 })
    const tell = () => {
      const queued = making.state === 'queued'
      list.hidden = queued
      wait.textContent = say(queued ? 'queue_wait' : 'course_wait')
      clock.textContent = `${Math.floor(making.seconds / 60)}:${String(making.seconds % 60).padStart(2, '0')}`
      if (queued) {
        const position = say('queue_position', { n: making.position })
        if (progress.textContent !== position) progress.textContent = position
        return
      }
      // It works on the first step that has no result yet
      const at = steps.findIndex(([, fact]) => !fact || making[fact] === undefined)
      list.replaceChildren(...steps.map(([what, fact, result], i) => make('li', { class: i <= at && 'on' }, say(what),
        making[fact] !== undefined && make('b', {}, say(result, { n: making[fact] })))))
      const count = making.total_parts ? say('parts_progress', { n: making.completed_parts, all: making.total_parts }) : ''
      const coverage = making.total_lessons ? say('learn_video_coverage', { n: making.lessons_with_video, all: making.total_lessons }) : ''
      const status = [count, coverage].filter(Boolean).join(' · ')
      if (progress.textContent !== status) progress.textContent = status
      bubbles.show(all.slice(0, Math.ceil(all.length * (1 - Math.exp(-(making.seconds + 6) / 75))))) // more and more bubbles, the big ones first
    }
    while (canvas.isConnected) {
      tell()
      if (making.state !== 'working' && making.state !== 'queued') break
      await new Promise(done => setTimeout(done, 1500))
      const status = await ask('maker').catch(() => null)
      if (status?.state === 'idle') {
        making = { ...making, state: 'failed', problem: say('course_interrupted') }
      } else if (status) making = status
    }
    if (!canvas.isConnected) return
    if (making.state === 'ready') {
      delete courses[making.course]
      await theShelf()
      kept.set('wish', '')
      location.replace(`#/c/${making.course}`)
    } else {
      list.remove()
      const partial = making.state === 'partial'
      const retryAt = making.video_retry_at && new Date(making.video_retry_at)
      const summary = retryAt
        ? say('learn_quota_paused', { time: new Intl.DateTimeFormat(document.documentElement.lang, { dateStyle: 'medium', timeStyle: 'short' }).format(retryAt) })
        : [say(partial ? 'partial' : 'failed'), ' ', make('span', { lang: 'en' }, making.problem || '')]
      page[1].querySelector('.patience').replaceWith(make('p', {}, summary))
      if (partial) {
        delete courses[making.course]
        await theShelf()
        problem.append(make('p', {}, make('a', { class: 'link', href: `#/c/${making.course}` }, say('open_partial'))))
      }
      problem.append(make('a', { class: 'pill primary', href: '#/new' }, say(retryAt ? 'learn_edit_plan' : 'try_again'), arrow()))
    }
  }]
}

// ---------- privacy, and a course that isn't there ----------

function privacy() {
  document.documentElement.lang = 'en'
  const part = (title, ...lines) => [make('h2', {}, title), ...lines.map(line => make('p', {}, line))]
  const link = (address, text) => make('a', { class: 'link', href: address, target: '_blank', rel: 'noopener' }, text)
  return [[make('header', { class: 'top wrap' }, logo()), make('article', { class: 'plain wrap' },
    make('h1', {}, 'Privacy'),
    make('p', {}, 'Lysley has no accounts, no advertising and no tracking of its own.'),
    part('What stays in your browser', 'Your preferences, most recent course request, level check result, quiz progress and review reminders. You can clear them by deleting this site’s browser data.'),
    part('What goes to Sarvam', 'Sarvam in India receives your course request, planning preferences and a summary of earlier quiz scores to plan the course. Generated courses appear in the shared library, so leave private details out of the form. Your raw preferences and quiz answers stay out of the course file.'),
    part('Written source search', 'Lysley looks up readings when building your course. Opening an older lesson or a lesson with an interrupted search can trigger another lookup. We send lesson topics to relevant public indexes, which can include Wikimedia, Crossref, Europe PMC, MedlinePlus and Brave Search if it is enabled. Reading links open the original publisher.'),
    part('What goes to YouTube and Google'),
    make('p', {}, 'Lysley uses the YouTube API Services to find videos, and shows them in YouTube\'s own player. When a lesson with a video opens, YouTube learns your internet address and what you play. For that, ',
      link('https://policies.google.com/privacy', 'Google\'s privacy policy'), ' and ', link('https://www.youtube.com/t/terms', 'YouTube\'s terms'), ' apply. The letters of the Indian scripts come from Google Fonts, so Google sees your internet address there too.'),
    part('How long we keep it', 'A course lasts 14 days. Then everything in it that came from YouTube is deleted or asked for again.'))], () => {}]
}

async function gone() {
  await speak(mine())
  return [[make('header', { class: 'top wrap' }, logo()), make('section', { class: 'plain wrap' }, make('h1', {}, say('gone')), make('a', { class: 'pill', href: '#/library' }, say('all_courses')))], () => {}]
}

// ---------- from page to page ----------

async function open() {
  document.title = 'Lysley'
  const [, kind, id, number] = location.hash.split('/').map(decodeURIComponent)
  const [page, after] = await (kind === 'c' && id ? number ? lessonPage(id, +number) : coursePage(id) : kind === 'making' ? makingPage() : kind === 'privacy' ? privacy() : home())
  const old = kind === 'c' && !number && main.querySelector(`.cover[data-course="${CSS.escape(id)}"]`)
  const moving = old && document.startViewTransition && !document.hidden && !matchMedia('(prefers-reduced-motion: reduce)').matches
  const change = () => {
    for (const player of activePlayers) player.destroy()
    activePlayers.clear()
    main.replaceChildren(...page.flat())
    scrollTo({ top: 0, behavior: 'instant' })
    if (kind === 'new' || kind === 'library') document.getElementById(kind)?.scrollIntoView({ block: 'start', behavior: 'instant' })
    if (moving) main.querySelector('.course-top').style.viewTransitionName = 'cover'
  }
  // Save the animation for opening a course cover. Notes and setup controls need to respond immediately.
  if (moving) {
    old.style.viewTransitionName = 'cover'
    const turn = document.startViewTransition(change)
    turn.ready.catch(() => {}) // a slow computer: then the page changes without moving
    await turn.updateCallbackDone
    turn.finished.catch(() => {}).then(() => main.querySelectorAll('[style*=view-transition]').forEach(one => one.style.viewTransitionName = ''))
  } else change()
  if (open.before) main.focus({ preventScroll: true })
  open.before = true
  after()
}

addEventListener('hashchange', open)
open()

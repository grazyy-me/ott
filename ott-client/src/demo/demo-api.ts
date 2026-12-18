/**
 * Website-only demo: answers every ott-server request inside the browser, so the client runs with no server
 * (GitHub Pages). Turned on by VITE_DEMO=true at build time. The catalog is invented (titles, people and artwork
 * were made for this demo); My List, progress and the session are kept in localStorage.
 */
import type { FetchArgs, FetchBaseQueryError } from '@reduxjs/toolkit/query/react'
import raw from './demo-data.json'

type Json = Record<string, unknown>
type Card = Json & {
  id: string
  slug: string
  title: string
  type: 'movie' | 'series' | 'reality'
  genres: { slug: string }[]
  countries: string[]
  languages: string[]
  year: number | null
  releaseDate: string | null
  rating: number
  voteCount: number
  popularity: number
  viewCount: number
  isFree: boolean
  hasVideo: boolean
  posterUrl: string
  backdropUrl: string
  runtime: number | null
  awards: string[]
  keywords: string
  videoUrl: string
}
type Ep = Json & {
  id: string
  seasonNumber: number
  episodeNumber: number
  name: string
  stillUrl: string
  runtime: number | null
  hasVideo: boolean
  isFree: boolean
  videoUrl: string
}

const BASE = import.meta.env.BASE_URL // e.g. "/ott/"
const abs = (u: string) => (u && !u.startsWith('http') ? BASE + u : u)
const fixImages = <T extends Json>(t: T): T => ({
  ...t,
  ...(typeof t.posterUrl === 'string' && { posterUrl: abs(t.posterUrl) }),
  ...(typeof t.backdropUrl === 'string' && { backdropUrl: abs(t.backdropUrl) }),
  ...(typeof t.stillUrl === 'string' && { stillUrl: abs(t.stillUrl) }),
})

const TODAY = new Date().toISOString()
const data = raw as unknown as {
  titles: Card[]
  details: Record<string, Json & { seasons: Json[] }>
  episodes: Record<string, { season: Json; episodes: Ep[] }>
  genres: (Json & { slug: string })[]
}
const TITLES: Card[] = data.titles.map((t) => fixImages(t))
const byId = new Map(TITLES.map((t) => [t.id, t]))
const released = (t: Card) => !t.releaseDate || t.releaseDate <= TODAY
const strip = ({ videoUrl: _v, keywords: _k, ...card }: Card) => card

// ---------------------------------------------------------------- storage (per browser)
const KEY = 'streamly-demo'
interface Store {
  user: Json | null
  list: { id: string; addedAt: string }[]
  progress: Record<string, { episodeId: string | null; positionSec: number; durationSec: number; updatedAt: string; hidden?: boolean }>
}
const load = (): Store => {
  try {
    return { user: null, list: [], progress: {}, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') }
  } catch {
    return { user: null, list: [], progress: {} }
  }
}
const save = (s: Store) => {
  try {
    localStorage.setItem(KEY, JSON.stringify(s))
  } catch {
    /* private mode: keep going without saving */
  }
}

// ---------------------------------------------------------------- helpers
const ok = (body: unknown, statusCode = 200) => ({
  data: { statusCode, data: body, message: 'Success', success: true },
})
const fail = (status: number, message: string, extra: Json = {}) => ({
  error: { status, data: { statusCode: status, message, success: false, ...extra } } as FetchBaseQueryError,
})
const paged = <T>(all: T[], page = 1, limit = 20) => ({
  results: all.slice((page - 1) * limit, page * limit),
  page,
  limit,
  totalPages: Math.max(1, Math.ceil(all.length / limit)),
  totalResults: all.length,
})
const num = (v: unknown, d: number) => (v === undefined || v === null || v === '' ? d : Number(v))

const SORTS: Record<string, (a: Card, b: Card) => number> = {
  latest: (a, b) => (b.releaseDate ?? '').localeCompare(a.releaseDate ?? ''),
  popular: (a, b) => b.popularity - a.popularity,
  trending: (a, b) => b.viewCount + b.popularity * 50 - (a.viewCount + a.popularity * 50),
  rating: (a, b) => b.rating - a.rating || b.voteCount - a.voteCount,
  soonest: (a, b) => (a.releaseDate ?? '').localeCompare(b.releaseDate ?? ''),
}

function filter(list: Card[], p: Json) {
  return list.filter(
    (t) =>
      (!p.type || t.type === p.type) &&
      (!p.genre || t.genres.some((g) => g.slug === p.genre)) &&
      (!p.country || t.countries.includes(String(p.country))) &&
      (!p.language || t.languages.includes(String(p.language))) &&
      (!p.year || t.year === Number(p.year)) &&
      (p.free === undefined || String(p.free) !== 'true' || t.isFree)
  )
}

const PLAN_LIST = [
  {
    code: 'monthly', name: 'Monthly', interval: 'monthly', amountPaise: 19900, currency: 'INR', available: true,
    features: ['Every movie, series and reality show in the catalogue', 'Pick up where you left off, on any device', 'Cancel anytime and keep access until the period ends'],
  },
  {
    code: 'yearly', name: 'Yearly', interval: 'yearly', amountPaise: 199900, currency: 'INR', available: true,
    features: ['Everything in Monthly', 'One payment a year, ₹389 less than paying monthly', 'Cancel anytime and keep access until the period ends'],
  },
]

// ---------------------------------------------------------------- rails
const RAIL_TITLES: Record<string, string> = {
  'continue-watching': 'Continue Watching', trending: 'Trending Now', latest: 'Latest Releases', 'most-watched': 'Most Watched',
  'because-you-watched': 'Because You Watched', 'because-you-watched-2': 'Because You Watched', 'top-rated': 'Top Rated',
  'award-winners': 'Award Winners', free: 'Free to Watch', 'binge-worthy': 'Binge-worthy Series', documentaries: 'Documentaries',
  'coming-soon': 'Coming Soon', competition: 'Competition', dating: 'Dating', 'docu-reality': 'Docu-reality', all: 'All titles',
}
const PAGES: Record<string, string[]> = {
  home: ['continue-watching', 'trending', 'latest', 'because-you-watched', 'top-rated', 'award-winners', 'free', 'binge-worthy', 'documentaries', 'coming-soon'],
  movie: ['continue-watching', 'trending', 'latest', 'top-rated', 'award-winners', 'free', 'documentaries', 'coming-soon'],
  series: ['continue-watching', 'trending', 'latest', 'top-rated', 'award-winners', 'binge-worthy', 'free', 'coming-soon'],
  reality: ['continue-watching', 'trending', 'latest', 'competition', 'dating', 'docu-reality', 'top-rated', 'free'],
}

function continueWatching(s: Store, type?: string) {
  return Object.entries(s.progress)
    .filter(([, p]) => !p.hidden)
    .sort((a, b) => b[1].updatedAt.localeCompare(a[1].updatedAt))
    .map(([id, p]) => {
      const t = byId.get(id)
      if (!t || (type && t.type !== type)) return null
      const ep = p.episodeId ? findEpisode(id, p.episodeId) : null
      return {
        ...strip(t),
        progress: {
          positionSec: p.positionSec, durationSec: p.durationSec, updatedAt: p.updatedAt,
          percent: p.durationSec ? Math.min(100, Math.round((p.positionSec / p.durationSec) * 100)) : 0,
          episode: ep ? { id: ep.id, seasonNumber: ep.seasonNumber, episodeNumber: ep.episodeNumber, name: ep.name } : null,
        },
      }
    })
    .filter(Boolean) as Json[]
}

function railItems(key: string, s: Store, type?: string): { items: Card[] | Json[]; source?: Json | null } {
  const pool = TITLES.filter((t) => !type || t.type === type)
  const rel = pool.filter(released)
  const sorted = (list: Card[], by: string) => [...list].sort(SORTS[by])
  switch (key) {
    case 'continue-watching':
      return { items: continueWatching(s, type) }
    case 'trending':
    case 'most-watched':
      return { items: sorted(rel, 'trending') }
    case 'latest':
      return { items: sorted(rel, 'latest') }
    case 'top-rated':
      return { items: sorted(rel.filter((t) => t.voteCount > 0), 'rating') }
    case 'award-winners':
      return { items: sorted(rel.filter((t) => t.awards.length), 'rating') }
    case 'free':
      return { items: sorted(rel.filter((t) => t.isFree), 'popular') }
    case 'binge-worthy':
      return { items: sorted(rel.filter((t) => t.type === 'series' && t.rating >= 7.5), 'popular') }
    case 'documentaries':
      return { items: sorted(rel.filter((t) => t.genres.some((g) => g.slug === 'documentary')), 'popular') }
    case 'coming-soon':
      return { items: sorted(pool.filter((t) => !released(t)), 'soonest') }
    case 'competition':
    case 'dating':
    case 'docu-reality':
      return { items: sorted(rel.filter((t) => t.type === 'reality' && t.keywords === key), 'popular') }
    case 'because-you-watched':
    case 'because-you-watched-2': {
      const recent = Object.entries(s.progress).sort((a, b) => b[1].updatedAt.localeCompare(a[1].updatedAt))
      const src = byId.get(recent[key.endsWith('2') ? 1 : 0]?.[0] ?? '')
      if (!src) return { items: [] }
      return { items: similar(src).filter((t) => released(t)), source: { id: src.id, title: src.title, slug: src.slug } }
    }
    default:
      return { items: sorted(pool, 'latest') }
  }
}

function similar(t: Card) {
  const g = new Set(t.genres.map((x) => x.slug))
  return TITLES.filter((x) => x.id !== t.id)
    .map((x) => ({ x, score: x.genres.filter((y) => g.has(y.slug)).length * 10 + (x.type === t.type ? 5 : 0) + x.popularity / 100 }))
    .sort((a, b) => b.score - a.score)
    .map((r) => r.x)
}

function rails(page: string, s: Store) {
  const type = page === 'home' ? undefined : page
  const out = []
  for (const key of PAGES[page] ?? PAGES.home) {
    const { items, source } = railItems(key, s, type)
    if (!items.length) continue
    const title = source ? `Because You Watched ${source.title}` : RAIL_TITLES[key]
    out.push({ key, title, source: source ?? null, items: (items as Card[]).slice(0, 16).map((t) => ('progress' in t ? t : strip(t))), total: items.length })
  }
  return { page, rails: out }
}

function findEpisode(titleId: string, episodeId: string) {
  for (const [k, v] of Object.entries(data.episodes)) {
    if (!k.startsWith(titleId + ':')) continue
    const e = v.episodes.find((x) => x.id === episodeId)
    if (e) return fixImages(e)
  }
  return null
}
function allEpisodes(titleId: string): Ep[] {
  return Object.entries(data.episodes)
    .filter(([k]) => k.startsWith(titleId + ':'))
    .sort((a, b) => Number(a[0].split(':')[1]) - Number(b[0].split(':')[1]))
    .flatMap(([, v]) => v.episodes.map((e) => fixImages(e)))
}
const epInfo = (e: Ep | null | undefined) =>
  e ? { id: e.id, seasonNumber: e.seasonNumber, episodeNumber: e.episodeNumber, name: e.name, stillUrl: e.stillUrl, runtime: e.runtime, hasVideo: e.hasVideo } : null

function demoUser(name: string, email: string) {
  const now = new Date().toISOString()
  return {
    id: '00000000000000000000d3m0', name: name || 'Demo Viewer', email: email || 'demo@streamly.app', role: 'user',
    isEmailVerified: true, hasPassword: true, avatar: { url: '' }, createdAt: now, updatedAt: now,
  }
}
const auth = (user: Json) => ({ user, accessToken: 'demo-token', accessTokenExpires: new Date(Date.now() + 864e5).toISOString() })

const billing = (s: Store) => {
  if (!s.user) return { entitled: false, subscription: null, payments: [] }
  const start = new Date(String(s.user.createdAt))
  const end = new Date(start.getTime() + 365 * 864e5)
  return {
    entitled: true,
    subscription: {
      plan: 'yearly', planName: 'Yearly', amountPaise: 199900, status: 'active', currentPeriodStart: start.toISOString(),
      currentPeriodEnd: end.toISOString(), cancelAtPeriodEnd: false, endedAt: null,
    },
    payments: [
      { id: 'demo-pay-1', razorpayPaymentId: 'pay_DEMO000001', amountPaise: 199900, currency: 'INR', status: 'captured', method: 'upi', paidAt: start.toISOString() },
    ],
  }
}

// ---------------------------------------------------------------- the router
export async function demoBaseQuery(args: string | FetchArgs) {
  const a = typeof args === 'string' ? { url: args } : args
  const method = (a.method ?? 'GET').toUpperCase()
  const [path, qs] = a.url.split('?')
  const p: Json = { ...Object.fromEntries(new URLSearchParams(qs ?? '')), ...((a.params as Json) ?? {}) }
  const body = (a.body ?? {}) as Json
  const s = load()
  await new Promise((r) => setTimeout(r, 120)) // feels like a network
  let m: RegExpMatchArray | null

  // ----- auth
  if (path === '/auth/refresh-tokens') return s.user ? ok(auth(s.user)) : fail(401, 'Please sign in')
  if (path === '/auth/login' || path === '/auth/register') {
    const email = String(body.email ?? '')
    s.user = demoUser(String(body.name ?? email.split('@')[0] ?? ''), email)
    save(s)
    return ok(auth(s.user), path === '/auth/register' ? 201 : 200)
  }
  if (path === '/auth/logout') {
    s.user = null
    save(s)
    return ok(null)
  }
  if (path.startsWith('/auth/')) return ok(null, 200)

  // ----- user
  if (path === '/users/me') {
    if (!s.user) return fail(401, 'Please sign in')
    if (method === 'PATCH') {
      s.user = { ...s.user, ...body, updatedAt: new Date().toISOString() }
      save(s)
    }
    return ok({ user: s.user })
  }
  if (path === '/users/me/avatar') return s.user ? ok({ user: s.user }) : fail(401, 'Please sign in')

  // ----- catalog
  if (path === '/titles' && method === 'GET') {
    const sort = String(p.sort ?? 'latest')
    const list = filter(TITLES, p).sort(SORTS[sort] ?? SORTS.latest).map(strip)
    return ok(paged(list, num(p.page, 1), num(p.limit, 20)))
  }
  if (path === '/titles/facets') {
    const list = filter(TITLES, p)
    const count = (vals: string[]) =>
      Object.entries(vals.reduce<Record<string, number>>((o, v) => ((o[v] = (o[v] ?? 0) + 1), o), {})).map(([code, c]) => ({ code, count: c }))
    const years = list.map((t) => t.year).filter((y): y is number => !!y)
    return ok({
      countries: count(list.flatMap((t) => t.countries)),
      languages: count(list.flatMap((t) => t.languages)),
      years: years.length ? { min: Math.min(...years), max: Math.max(...years) } : null,
    })
  }
  if ((m = path.match(/^\/titles\/([^/]+)\/similar$/))) {
    const t = byId.get(m[1])
    return ok({ results: t ? similar(t).slice(0, num(p.limit, 12)).map(strip) : [] })
  }
  if ((m = path.match(/^\/titles\/([^/]+)\/seasons\/(\d+)\/episodes$/))) {
    const e = data.episodes[`${m[1]}:${m[2]}`]
    if (!e) return fail(404, 'Season not found')
    return ok({ season: e.season, episodes: e.episodes.map(({ videoUrl: _v, ...x }) => fixImages(x)) })
  }
  if ((m = path.match(/^\/titles\/([^/]+)\/stream$/))) {
    const t = byId.get(m[1])
    if (!t) return fail(404, 'Title not found')
    const ep = p.episodeId ? allEpisodes(t.id).find((e) => e.id === p.episodeId) : null
    const free = ep ? ep.isFree : t.isFree
    if (!free && !s.user) {
      return fail(402, 'Sign in to watch this title', { code: 'SUBSCRIPTION_REQUIRED', requires: 'account', plans: PLAN_LIST })
    }
    if (!(ep ?? t).hasVideo) return fail(403, 'This title isn’t available to stream yet')
    return ok({ src: (ep ?? t).videoUrl, expiresAt: new Date(Date.now() + 36e5).toISOString() })
  }
  if ((m = path.match(/^\/titles\/([^/]+)$/))) {
    const d = data.details[m[1]] ?? data.details[byId.get(m[1])?.slug ?? '']
    if (!d) return fail(404, 'Title not found')
    const { videoUrl: _v, keywords: _k, ...rest } = d as Json
    return ok({
      title: {
        ...fixImages(rest),
        seasons: d.seasons.map((x) => fixImages(x)),
        inList: s.list.some((x) => x.id === d.id),
      },
    })
  }
  if (path === '/genres') {
    const list = filter(TITLES, p)
    return ok({
      genres: data.genres
        .map((g) => ({ ...g, count: list.filter((t) => t.genres.some((x) => x.slug === g.slug)).length }))
        .filter((g) => g.count > 0),
    })
  }
  if (path === '/search') {
    const q = String(p.q ?? '').toLowerCase().trim()
    const list = filter(TITLES, { type: p.type })
      .filter((t) => t.title.toLowerCase().includes(q) || String(t.overview).toLowerCase().includes(q))
      .sort((a, b) => Number(b.title.toLowerCase().startsWith(q)) - Number(a.title.toLowerCase().startsWith(q)) || b.popularity - a.popularity)
      .map(strip)
    return ok(paged(list, num(p.page, 1), num(p.limit, 20)))
  }

  // ----- rails
  if (path === '/recommendations/home') return ok(rails('home', s))
  if (path === '/rails') return ok(rails(String(p.page ?? 'home'), s))
  if ((m = path.match(/^\/rails\/([^/]+)\/titles$/))) {
    const key = m[1]
    const { items, source } = railItems(key, s, p.type as string | undefined)
    let list = (items as Card[]).filter((t) => ('progress' in t ? true : filter([t], { ...p, type: undefined }).length))
    if (p.sort && key === 'all') list = [...list].sort(SORTS[String(p.sort)] ?? SORTS.latest)
    const out = list.map((t) => ('progress' in t ? t : strip(t)))
    return ok({ ...paged(out, num(p.page, 1), num(p.limit, 24)), key, title: source ? `Because You Watched ${source.title}` : RAIL_TITLES[key] ?? key, source: source ?? null })
  }

  // ----- watchlist
  if (path === '/me/watchlist/ids') return ok({ ids: s.list.map((x) => x.id) })
  if (path === '/me/watchlist') {
    const list = s.list
      .map((x) => {
        const t = byId.get(x.id)
        return t ? { ...strip(t), addedAt: x.addedAt } : null
      })
      .filter(Boolean)
    return ok(paged(list, num(p.page, 1), num(p.limit, 20)))
  }
  if ((m = path.match(/^\/me\/watchlist\/([^/]+)$/))) {
    if (!s.user) return fail(401, 'Please sign in')
    s.list = s.list.filter((x) => x.id !== m![1])
    if (method === 'PUT') s.list.unshift({ id: m[1], addedAt: new Date().toISOString() })
    save(s)
    return ok(null)
  }

  // ----- playback and progress
  if ((m = path.match(/^\/playback\/([^/]+)\/view$/))) return ok({ counted: true })
  if ((m = path.match(/^\/playback\/([^/]+)$/))) {
    const t = byId.get(m[1])
    if (!t) return fail(404, 'Title not found')
    const eps = t.type === 'movie' ? [] : allEpisodes(t.id)
    const saved = s.user ? s.progress[t.id] : undefined
    const wantedId = (body.episodeId as string | null) ?? saved?.episodeId ?? eps[0]?.id ?? null
    const i = eps.findIndex((e) => e.id === wantedId)
    const ep = i >= 0 ? eps[i] : null
    const resumeAt = saved && (!ep || saved.episodeId === ep.id) && saved.positionSec < saved.durationSec - 30 ? saved.positionSec : 0
    return ok({
      resumeAt,
      isFree: ep ? ep.isFree : t.isFree,
      title: { id: t.id, slug: t.slug, title: t.title, type: t.type, backdropUrl: t.backdropUrl, posterUrl: t.posterUrl, runtime: t.runtime },
      episode: epInfo(ep),
      next: epInfo(i >= 0 ? eps[i + 1] : null),
    })
  }
  if (path === '/me/progress' && method === 'PUT') {
    if (!s.user) return ok(null)
    s.progress[String(body.titleId)] = {
      episodeId: (body.episodeId as string) ?? null, positionSec: Number(body.positionSec), durationSec: Number(body.durationSec),
      updatedAt: new Date().toISOString(),
    }
    save(s)
    return ok(null)
  }
  if ((m = path.match(/^\/me\/progress\/([^/]+)\/restore$/))) {
    if (s.progress[m[1]]) s.progress[m[1]].hidden = false
    save(s)
    return ok(null)
  }
  if ((m = path.match(/^\/me\/progress\/([^/]+)$/))) {
    if (s.progress[m[1]]) s.progress[m[1]].hidden = true
    save(s)
    return ok(null)
  }

  // ----- billing (the demo account comes with an active yearly plan; nothing is ever charged)
  if (path === '/billing/plans') return ok({ plans: PLAN_LIST, yearlySavingPercent: 16 })
  if (path === '/billing/me') return s.user ? ok(billing(s)) : fail(401, 'Please sign in')
  if (path.startsWith('/billing/')) return fail(400, 'Payments are switched off in this demo')

  return fail(404, `Not available in the demo: ${method} ${path}`)
}

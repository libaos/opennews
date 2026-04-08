/**
 * 分享工具 — 构造 /api/share/default 图片地址
 */
import type { TopicLang } from '@/types'

export interface ShareApiParams {
  hours: number
  page: number
  scoreLo: number
  scoreHi: number
  lang: TopicLang
  limit?: number
  cache?: boolean
  refresh?: boolean
}

/**
 * 构造 /api/share/default 请求地址。
 */
export function buildShareDefaultUrl(params: ShareApiParams): string {
  const qs = new URLSearchParams({
    hours: String(params.hours),
    page: String(params.page),
    score_lo: String(params.scoreLo),
    score_hi: String(params.scoreHi),
    lang: params.lang,
    cache: String(params.cache ?? false),
    refresh: String(params.refresh ?? true),
    t: String(Date.now()), // 强制规避浏览器 URL 级缓存
  })

  if (typeof params.limit === 'number') {
    qs.set('limit', String(params.limit))
  }

  return `/api/share/default?${qs.toString()}`
}

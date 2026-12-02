/**
 * Requests list: what «Показать» and the sort icon offer. The server filters,
 * sorts and pages (group=all, sort, show); applyRequestFilter is kept for
 * lists already loaded in full.
 */
import type { RequestResponse, SubscriptionResponse } from '../types/api.ts'

export type RequestShow = 'all' | 'new' | 'waiting' | 'draft'
export type RequestSort =
	| 'activity'
	| 'created_desc'
	| 'created_asc'
	| 'name_asc'
	| 'name_desc'
	| 'stage'

export interface RequestListFilter {
	show: RequestShow
	sort: RequestSort
}

export const DEFAULT_REQUEST_FILTER: RequestListFilter = { show: 'all', sort: 'activity' }

export const REQUEST_SHOW_OPTIONS: { value: RequestShow; label: string }[] = [
	{ value: 'all', label: 'Все' },
	{ value: 'new', label: 'С новыми ответами' },
	{ value: 'waiting', label: 'Ждут ответов' },
	{ value: 'draft', label: 'Не отправлены' },
]

export const REQUEST_SORT_OPTIONS: { value: RequestSort; label: string; icon: string }[] = [
	{ value: 'activity', label: 'По новым ответам', icon: 'i-lucide-inbox' },
	{ value: 'created_desc', label: 'Сначала новые', icon: 'i-lucide-calendar-arrow-down' },
	{ value: 'created_asc', label: 'Сначала старые', icon: 'i-lucide-calendar-arrow-up' },
	{ value: 'name_asc', label: 'По названию А→Я', icon: 'i-lucide-arrow-down-a-z' },
	{ value: 'name_desc', label: 'По названию Я→А', icon: 'i-lucide-arrow-up-z-a' },
	{ value: 'stage', label: 'По статусу', icon: 'i-lucide-list-checks' },
]

const NOT_SENT = new Set(['draft', 'searching', 'active'])

function sentCount(r: RequestResponse): number {
	return r.supplier_messages_sent ?? 0
}

function answered(r: RequestResponse): number {
	return r.supplier_messages_incoming_suppliers ?? 0
}

export function matchesShow(r: RequestResponse, show: RequestShow): boolean {
	switch (show) {
		case 'new': return (r.supplier_messages_unread ?? 0) > 0
		case 'waiting': return sentCount(r) > 0 && answered(r) < sentCount(r)
		case 'draft': return sentCount(r) === 0 && NOT_SENT.has(String(r.status))
		default: return true
	}
}

function activityTime(r: RequestResponse): number {
	return Date.parse(r.last_reply_at ?? r.created_at) || 0
}

/** Requests with new answers first, then the freshest answer or request. */
export function applyRequestFilter(items: RequestResponse[], f: RequestListFilter): RequestResponse[] {
	const kept = items.filter((r) => matchesShow(r, f.show))
	if (f.sort === 'created_desc') {
		return [...kept].sort((a, b) => (Date.parse(b.created_at) || 0) - (Date.parse(a.created_at) || 0))
	}
	return [...kept].sort((a, b) => {
		const unread = Number((b.supplier_messages_unread ?? 0) > 0) - Number((a.supplier_messages_unread ?? 0) > 0)
		return unread || activityTime(b) - activityTime(a)
	})
}

export function isFilterChanged(f: RequestListFilter): boolean {
	return f.show !== DEFAULT_REQUEST_FILTER.show || f.sort !== DEFAULT_REQUEST_FILTER.sort
}

/** «Письма через …» → supplier name for the list row: the domain of the address. */
export function replySender(address: string | null | undefined): string {
	const at = (address ?? '').split('@')
	return (at[1] || at[0] || '').trim()
}

/** «Писем в этом месяце: 154 из 2 000 · пробный период: ещё 9 дн.» or null. */
export function quotaLine(sub: SubscriptionResponse | null | undefined, now = new Date()): string | null {
	if (!sub) return null
	const parts: string[] = []
	const limit = sub.max_emails_per_month
	if (limit != null) {
		const used = sub.emails_sent_this_month ?? 0
		parts.push(`Писем в этом месяце: ${used.toLocaleString('ru-RU')} из ${limit.toLocaleString('ru-RU')}`)
	}
	if (sub.trial_state === 'active' && sub.trial_ends_at) {
		const days = Math.ceil((Date.parse(sub.trial_ends_at) - now.getTime()) / 86_400_000)
		if (days > 0) parts.push(`пробный период: ещё ${days} дн.`)
	}
	return parts.length ? parts.join(' · ') : null
}

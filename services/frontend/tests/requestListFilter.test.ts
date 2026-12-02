// Run from services/frontend (Node 22.18+ or 24):
//   node --import ./tests/register-alias.mjs --test "tests/*.test.ts"
import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import type { RequestResponse, SubscriptionResponse } from '../shared/types/api.ts'
import {
	applyRequestFilter,
	DEFAULT_REQUEST_FILTER,
	isFilterChanged,
	matchesShow,
	quotaLine,
	replySender,
} from '../shared/utils/requestListFilter.ts'

function req(over: Partial<RequestResponse>): RequestResponse {
	return {
		id: over.id ?? 'r',
		user_id: 'u',
		query: 'q',
		status: 'completed' as RequestResponse['status'],
		delivery_region: 'Беларусь',
		description: '',
		created_at: '2026-11-20T10:00:00Z',
		email_message: null,
		email_subject: null,
		attachment_paths: null,
		...over,
	}
}

const fresh = req({ id: 'fresh', supplier_messages_sent: 10, supplier_messages_incoming_suppliers: 2, supplier_messages_unread: 1, last_reply_at: '2026-11-26T09:00:00Z' })
const waiting = req({ id: 'waiting', supplier_messages_sent: 8, supplier_messages_incoming_suppliers: 3, last_reply_at: '2026-11-27T09:00:00Z' })
const allAnswered = req({ id: 'all', supplier_messages_sent: 2, supplier_messages_incoming_suppliers: 2, created_at: '2026-11-28T10:00:00Z' })
const draft = req({ id: 'draft', status: 'active' as RequestResponse['status'], supplier_messages_sent: 0, created_at: '2026-11-25T10:00:00Z' })

describe('matchesShow', () => {
	it('new: only requests with unread answers', () => {
		assert.equal(matchesShow(fresh, 'new'), true)
		assert.equal(matchesShow(waiting, 'new'), false)
	})
	it('waiting: sent and not everyone answered', () => {
		assert.equal(matchesShow(waiting, 'waiting'), true)
		assert.equal(matchesShow(allAnswered, 'waiting'), false)
		assert.equal(matchesShow(draft, 'waiting'), false)
	})
	it('draft: nothing sent yet', () => {
		assert.equal(matchesShow(draft, 'draft'), true)
		assert.equal(matchesShow(waiting, 'draft'), false)
	})
	it('all keeps everything', () => {
		for (const r of [fresh, waiting, allAnswered, draft]) assert.equal(matchesShow(r, 'all'), true)
	})
})

describe('applyRequestFilter', () => {
	it('activity: unread first, then the freshest answer or request', () => {
		const ids = applyRequestFilter([draft, allAnswered, waiting, fresh], DEFAULT_REQUEST_FILTER).map((r) => r.id)
		assert.deepEqual(ids, ['fresh', 'all', 'waiting', 'draft'])
	})
	it('created: newest request first', () => {
		const ids = applyRequestFilter([fresh, draft, allAnswered], { show: 'all', sort: 'created_desc' }).map((r) => r.id)
		assert.deepEqual(ids, ['all', 'draft', 'fresh'])
	})
	it('does not change the input order', () => {
		const input = [draft, fresh]
		applyRequestFilter(input, DEFAULT_REQUEST_FILTER)
		assert.deepEqual(input.map((r) => r.id), ['draft', 'fresh'])
	})
})

describe('isFilterChanged', () => {
	it('default is not a change', () => {
		assert.equal(isFilterChanged(DEFAULT_REQUEST_FILTER), false)
		assert.equal(isFilterChanged({ show: 'new', sort: 'activity' }), true)
		assert.equal(isFilterChanged({ show: 'all', sort: 'created_desc' }), true)
	})
})

describe('replySender', () => {
	it('shows the domain of the address', () => {
		assert.equal(replySender('sales@fsu.by'), 'fsu.by')
		assert.equal(replySender('fsu.by'), 'fsu.by')
		assert.equal(replySender(null), '')
	})
})

describe('quotaLine', () => {
	const now = new Date('2026-12-01T10:00:00Z')
	it('letters used and trial days left', () => {
		const sub = { max_emails_per_month: 2000, emails_sent_this_month: 154, trial_state: 'active', trial_ends_at: '2026-12-10T10:00:00Z' } as SubscriptionResponse
		assert.equal(quotaLine(sub, now), 'Писем в этом месяце: 154 из 2 000 · пробный период: ещё 9 дн.')
	})
	it('unlimited plan without trial gives nothing', () => {
		assert.equal(quotaLine({ max_emails_per_month: null } as SubscriptionResponse, now), null)
		assert.equal(quotaLine(null, now), null)
	})
	it('ended trial is not shown', () => {
		const sub = { max_emails_per_month: 200, emails_sent_this_month: 0, trial_state: 'ended', trial_ends_at: '2026-11-01T00:00:00Z' } as SubscriptionResponse
		assert.equal(quotaLine(sub, now), 'Писем в этом месяце: 0 из 200')
	})
})

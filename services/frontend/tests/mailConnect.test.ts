// Run from services/frontend (Node 22.18+ or 24):
//   node --import ./tests/register-alias.mjs --test "tests/*.test.ts"
import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import {
	cleanAppPassword,
	looksLikeOrdinaryPassword,
	mailFailureMessage,
	mailFailureReason,
} from '../shared/utils/mailConnect.ts'

describe('cleanAppPassword', () => {
	it('drops the spaces Google shows between groups', () => {
		assert.equal(cleanAppPassword('abcd efgh ijkl mnop'), 'abcdefghijklmnop')
	})
	it('drops tabs, line breaks and edge spaces from a paste', () => {
		assert.equal(cleanAppPassword('  abcd\tefgh\nijkl\r\nmnop  '), 'abcdefghijklmnop')
	})
	it('leaves a clean password as it is and empty as empty', () => {
		assert.equal(cleanAppPassword('Xk7pQa2LmN9rTv4wYz1b'), 'Xk7pQa2LmN9rTv4wYz1b')
		assert.equal(cleanAppPassword('   '), '')
	})
})

describe('looksLikeOrdinaryPassword', () => {
	it('is quiet while nothing is typed', () => {
		assert.equal(looksLikeOrdinaryPassword('', 'yandex'), false)
		assert.equal(looksLikeOrdinaryPassword('  ', 'gmail'), false)
	})
	it('warns on Cyrillic letters', () => {
		assert.equal(looksLikeOrdinaryPassword('пароль12345678901', 'yandex'), true)
		assert.equal(looksLikeOrdinaryPassword('abcdefghijklmnoЁ', 'mailru'), true)
	})
	it('warns below 16 characters and stays quiet from 16', () => {
		assert.equal(looksLikeOrdinaryPassword('abcdefghijklmno', 'yandex'), true) // 15
		assert.equal(looksLikeOrdinaryPassword('abcdefghijklmnop', 'yandex'), false) // 16
		assert.equal(looksLikeOrdinaryPassword('Xk7pQa2LmN9rTv4wYz1b', 'mailru'), false) // 20
	})
	it('counts a Google password without its spaces', () => {
		assert.equal(looksLikeOrdinaryPassword('abcd efgh ijkl mnop', 'gmail'), false)
		assert.equal(looksLikeOrdinaryPassword('abcd efgh ijkl', 'gmail'), true)
	})
	it('never warns for another mail: it may take the mailbox password', () => {
		assert.equal(looksLikeOrdinaryPassword('qwerty', 'other'), false)
		assert.equal(looksLikeOrdinaryPassword('пароль', 'other'), false)
	})
})

const err = (detail: unknown) => ({ response: { data: { detail } } })

describe('mailFailureReason', () => {
	it('reads the reason from the server answer', () => {
		for (const r of ['app_password_required', 'auth_failed', 'unreachable'] as const) {
			assert.equal(mailFailureReason(err({ message: 'x', reason: r })), r)
		}
	})
	it('returns null for no reason, an unknown one or another error shape', () => {
		assert.equal(mailFailureReason(err({ message: 'x', reason: null })), null)
		assert.equal(mailFailureReason(err({ message: 'x', reason: 'boom' })), null)
		assert.equal(mailFailureReason(err({ message: 'x' })), null)
		assert.equal(mailFailureReason(err('text detail')), null)
		assert.equal(mailFailureReason(err([{ msg: 'x' }])), null)
		assert.equal(mailFailureReason(new Error('network')), null)
		assert.equal(mailFailureReason(undefined), null)
	})
})

describe('mailFailureMessage', () => {
	it('names the ordinary password when Mail.ru says so', () => {
		assert.match(mailFailureMessage('app_password_required', 'mailru').title, /обычный пароль/)
	})
	it('lists all three Yandex causes: it does not tell them apart', () => {
		const m = mailFailureMessage('auth_failed', 'yandex')
		assert.match(m.text, /пароль приложения/)
		assert.match(m.text, /IMAP/)
		assert.match(m.text, /2–3 часа/)
		// no reason (old server) gives the same advice
		assert.deepEqual(mailFailureMessage(null, 'yandex'), m)
	})
	it('reminds Gmail users about two-step verification', () => {
		assert.match(mailFailureMessage('auth_failed', 'gmail').text, /двухэтапная/)
	})
	it('has a Mail.ru refusal without the server naming the cause', () => {
		assert.match(mailFailureMessage('auth_failed', 'mailru').text, /внешних приложений/)
	})
	it('says the server did not answer, pointing at servers only for another mail', () => {
		assert.match(mailFailureMessage('unreachable', 'yandex').title, /связаться/)
		assert.doesNotMatch(mailFailureMessage('unreachable', 'yandex').text, /адреса серверов/)
		assert.match(mailFailureMessage('unreachable', 'other').text, /адреса серверов/)
	})
	it('gives another mail a general hint', () => {
		assert.match(mailFailureMessage('auth_failed', 'other').text, /адреса серверов/)
	})
	it('never shows server jargon in titles', () => {
		for (const r of ['app_password_required', 'auth_failed', 'unreachable', null] as const) {
			for (const p of ['yandex', 'mailru', 'gmail', 'other'] as const) {
				assert.doesNotMatch(mailFailureMessage(r, p).title, /SMTP|IMAP|verification/)
			}
		}
	})
})

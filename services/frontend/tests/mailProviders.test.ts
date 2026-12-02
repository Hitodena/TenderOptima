// Run from services/frontend (Node 22.18+ or 24):
//   node --import ./tests/register-alias.mjs --test "tests/*.test.ts"
import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import { MAIL_PROVIDERS, providerForEmail } from '../shared/constants/mailProviders.ts'

describe('providerForEmail', () => {
	it('recognizes the common mail services', () => {
		assert.equal(providerForEmail('zakupki@yandex.by')?.key, 'yandex')
		assert.equal(providerForEmail('ivan@ya.ru')?.key, 'yandex')
		assert.equal(providerForEmail('ivan@mail.ru')?.key, 'mailru')
		assert.equal(providerForEmail('ivan@bk.ru')?.key, 'mailru')
		assert.equal(providerForEmail('ivan@gmail.com')?.key, 'gmail')
	})

	it('ignores case and spaces', () => {
		assert.equal(providerForEmail('  Ivan@Gmail.COM ')?.key, 'gmail')
	})

	it('returns null for a company domain, no domain or empty input', () => {
		assert.equal(providerForEmail('zakupki@company.by'), null)
		assert.equal(providerForEmail('zakupki'), null)
		assert.equal(providerForEmail(''), null)
	})
})

describe('MAIL_PROVIDERS', () => {
	it('fills servers and SSL ports for every known service', () => {
		for (const p of MAIL_PROVIDERS.filter((x) => x.key !== 'other')) {
			assert.ok(p.smtpHost.startsWith('smtp.'), p.key)
			assert.ok(p.imapHost.startsWith('imap.'), p.key)
			assert.equal(p.smtpPort, 465, p.key)
			assert.equal(p.imapPort, 993, p.key)
			assert.ok(p.prepare, p.key)
			assert.ok(p.passwordHint, p.key)
			assert.ok(p.steps.length >= 2, p.key)
			// the first step opens the provider's app-password page
			assert.ok(p.steps[0]!.url?.startsWith('https://'), p.key)
		}
	})

	it('leaves servers empty for another mail', () => {
		const other = MAIL_PROVIDERS.find((p) => p.key === 'other')
		assert.ok(other)
		assert.equal(other.smtpHost, '')
		assert.equal(other.imapHost, '')
	})

	it('links only to the providers\' own sites', () => {
		const own = { yandex: /\.yandex\.ru$/, mailru: /\.mail\.ru$/, gmail: /\.google\.com$/, other: /^$/ }
		for (const p of MAIL_PROVIDERS) {
			for (const s of [p.prepare, ...p.steps]) {
				if (!s?.url) continue
				assert.match(new URL(s.url).hostname, own[p.key], `${p.key}: ${s.url}`)
			}
		}
	})

	it('warns about the Yandex delay and Google limits', () => {
		assert.match(MAIL_PROVIDERS.find((p) => p.key === 'yandex')!.afterConnectNote ?? '', /2–3 часов/)
		assert.match(MAIL_PROVIDERS.find((p) => p.key === 'gmail')!.note ?? '', /рабочих/)
	})
})

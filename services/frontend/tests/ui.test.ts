// Run from services/frontend (Node 22.18+ or 24):
//   node --import ./tests/register-alias.mjs --test "tests/*.test.ts"
import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import { badgeDotClass, getRequestStatusColor } from '../shared/types/ui.ts'

describe('badgeDotClass', () => {
	it('maps every colored badge to its dot', () => {
		assert.equal(badgeDotClass('success'), 'bg-success')
		assert.equal(badgeDotClass('warning'), 'bg-warning')
		assert.equal(badgeDotClass('error'), 'bg-error')
		assert.equal(badgeDotClass('primary'), 'bg-primary')
		assert.equal(badgeDotClass('info'), 'bg-info')
	})

	it('falls back to a dimmed dot', () => {
		assert.equal(badgeDotClass('neutral'), 'bg-dimmed')
		assert.equal(badgeDotClass('secondary'), 'bg-dimmed')
		assert.equal(badgeDotClass(getRequestStatusColor('unknown')), 'bg-dimmed')
	})
})

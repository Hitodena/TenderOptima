/** Build an external https URL from a domain that may already include a scheme. */
export function toExternalUrl(domain: string): string {
	const trimmed = domain.trim()
	if (/^https?:\/\//i.test(trimmed)) return trimmed
	return `https://${trimmed}`
}

/** Display domain without scheme or leading www. */
export function formatDomainLabel(domain: string): string {
	return toUnicodeDomain(
		domain
			.trim()
			.replace(/^https?:\/\//i, '')
			.replace(/^www\./i, '')
			.replace(/\/$/, ''),
	)
}

/** «xn--…» labels back to letters: xn----7sbfbobb7ahk2afrtp1d.xn--p1ai → кварцевое-стекло.рф */
export function toUnicodeDomain(host: string): string {
	if (!/xn--/i.test(host)) return host
	return host
		.split('.')
		.map((label) => {
			if (!/^xn--/i.test(label)) return label
			try {
				return punycodeDecode(label.slice(4).toLowerCase())
			} catch {
				return label
			}
		})
		.join('.')
}

// RFC 3492 decoder (the browser has no public API for it)
function punycodeDecode(input: string): string {
	const base = 36, tMin = 1, tMax = 26, skew = 38, damp = 700
	const output: number[] = []
	let n = 128, i = 0, bias = 72
	const basic = input.lastIndexOf('-')
	for (let j = 0; j < Math.max(basic, 0); j++) output.push(input.charCodeAt(j))
	const digit = (c: number): number => {
		if (c >= 48 && c <= 57) return c - 22
		if (c >= 97 && c <= 122) return c - 97
		throw new Error('bad punycode')
	}
	const adapt = (delta: number, numPoints: number, first: boolean): number => {
		delta = first ? Math.floor(delta / damp) : delta >> 1
		delta += Math.floor(delta / numPoints)
		let k = 0
		while (delta > ((base - tMin) * tMax) >> 1) {
			delta = Math.floor(delta / (base - tMin))
			k += base
		}
		return k + Math.floor(((base - tMin + 1) * delta) / (delta + skew))
	}
	for (let pos = basic > 0 ? basic + 1 : 0; pos < input.length;) {
		const oldi = i
		let w = 1
		for (let k = base; ; k += base) {
			if (pos >= input.length) throw new Error('bad punycode')
			const d = digit(input.charCodeAt(pos++))
			i += d * w
			const t = k <= bias ? tMin : k >= bias + tMax ? tMax : k - bias
			if (d < t) break
			w *= base - t
		}
		bias = adapt(i - oldi, output.length + 1, oldi === 0)
		n += Math.floor(i / (output.length + 1))
		i %= output.length + 1
		output.splice(i++, 0, n)
	}
	return String.fromCodePoint(...output)
}

const URL_IN_TEXT_RE = /https?:\/\/[^\s<>"')\]]+/gi

export type TextLinkSegment =
	| { type: 'text'; value: string }
	| { type: 'link'; href: string; label: string }

/** Shorten a URL for display: host + truncated path/query. */
export function formatShortUrlLabel(url: string, maxLen = 48): string {
	const trimmed = url.trim()
	try {
		const parsed = new URL(trimmed)
		const host = parsed.hostname.replace(/^www\./i, '')
		const segments = parsed.pathname.split('/').filter(Boolean)
		const last = segments.at(-1) ?? ''
		const queryHash = `${parsed.search}${parsed.hash}`
		let label: string
		if (!segments.length) {
			label = `${host}${queryHash}`
		} else if (segments.length === 1) {
			label = `${host}/${last}${queryHash}`
		} else {
			label = `${host}/…/${last}${queryHash}`
		}
		return label.length > maxLen ? `${label.slice(0, maxLen - 1)}…` : label
	} catch {
		if (trimmed.length <= maxLen) return trimmed
		return `${trimmed.slice(0, maxLen - 1)}…`
	}
}

/** Split plain text into safe text/link segments (no HTML injection). */
export function splitTextWithLinks(text: string): TextLinkSegment[] {
	if (!text) return []
	const segments: TextLinkSegment[] = []
	let lastIndex = 0
	const re = new RegExp(URL_IN_TEXT_RE.source, URL_IN_TEXT_RE.flags)
	for (const match of text.matchAll(re)) {
		const start = match.index ?? 0
		if (start > lastIndex) {
			segments.push({ type: 'text', value: text.slice(lastIndex, start) })
		}
		const href = match[0].replace(/[.,;:!?]+$/u, '')
		const trailing = match[0].slice(href.length)
		segments.push({
			type: 'link',
			href,
			label: formatShortUrlLabel(href),
		})
		if (trailing) {
			segments.push({ type: 'text', value: trailing })
		}
		lastIndex = start + match[0].length
	}
	if (lastIndex < text.length) {
		segments.push({ type: 'text', value: text.slice(lastIndex) })
	}
	return segments.length ? segments : [{ type: 'text', value: text }]
}

/**
 * Connecting the buyer's own mailbox: tidy the pasted app password, warn
 * when it looks like the ordinary mailbox password, and turn a refused
 * check into a plain message with what to do next.
 */
import type { MailProviderPreset } from '#shared/constants/mailProviders'

export type MailFailureReason = 'app_password_required' | 'auth_failed' | 'unreachable'

/** App passwords never contain spaces; Google shows its one in groups of four. */
export function cleanAppPassword(raw: string): string {
	return raw.replace(/\s+/g, '')
}

/**
 * True when a known provider was chosen and the password cannot be its app
 * password: Cyrillic letters or shorter than any app password they issue.
 */
export function looksLikeOrdinaryPassword(raw: string, provider: MailProviderPreset['key']): boolean {
	if (provider === 'other') return false
	const p = cleanAppPassword(raw)
	if (!p) return false
	return /[а-яё]/i.test(p) || p.length < 16
}

const REASONS = new Set<string>(['app_password_required', 'auth_failed', 'unreachable'])

/** The reason the server gave for a refused check, if it gave one. */
export function mailFailureReason(error: unknown): MailFailureReason | null {
	const detail = (error as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
	if (!detail || typeof detail !== 'object' || Array.isArray(detail)) return null
	const reason = (detail as { reason?: unknown }).reason
	return typeof reason === 'string' && REASONS.has(reason) ? (reason as MailFailureReason) : null
}

export interface MailFailureMessage {
	title: string
	text: string
}

/** What to tell the buyer when the mailbox check failed. */
export function mailFailureMessage(
	reason: MailFailureReason | null,
	provider: MailProviderPreset['key'],
): MailFailureMessage {
	if (reason === 'unreachable') {
		return {
			title: 'Не удалось связаться с почтой',
			text: provider === 'other'
				? 'Проверьте адреса серверов и порты или попробуйте ещё раз через минуту.'
				: 'Почтовый сервер не ответил. Попробуйте ещё раз через минуту.',
		}
	}
	if (reason === 'app_password_required') {
		return {
			title: 'Вы вставили обычный пароль от почты',
			text: 'Mail.ru пускает сторонние сервисы только по паролю для внешних приложений. Создайте его по шагам выше и вставьте сюда.',
		}
	}
	if (provider === 'yandex') {
		return {
			title: 'Яндекс не пустил',
			text: 'Яндекс не сообщает точную причину. Проверьте по порядку: вставлен пароль приложения, а не обычный пароль от почты; в «Почтовых программах» включён IMAP; с создания пароля прошло 2–3 часа — раньше он не работает.',
		}
	}
	if (provider === 'gmail') {
		return {
			title: 'Google не принял пароль',
			text: 'Нужен пароль приложения из 16 букв, а не пароль от аккаунта Google. Его можно создать, только когда включена двухэтапная аутентификация.',
		}
	}
	if (provider === 'mailru') {
		return {
			title: 'Mail.ru не принял пароль',
			text: 'Нужен пароль для внешних приложений с полным доступом к Почте. Проверьте, что он скопирован целиком.',
		}
	}
	return {
		title: 'Почта не приняла адрес или пароль',
		text: 'Проверьте адрес, пароль и адреса серверов. Если ваша почта требует пароль приложения — создайте его в её настройках.',
	}
}

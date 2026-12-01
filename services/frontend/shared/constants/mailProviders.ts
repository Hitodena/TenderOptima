/**
 * Mail providers a buyer usually has: servers and ports are filled in by
 * the choice, the buyer only types the address and an app password.
 * The steps say where the app password is made; check them against the
 * provider's current screens before changing the wording.
 */
export interface MailProviderPreset {
	key: 'yandex' | 'mailru' | 'gmail' | 'other'
	label: string
	smtpHost: string
	smtpPort: number | null
	imapHost: string
	imapPort: number | null
	/** domains that pick this provider from the typed address */
	domains: string[]
	steps: string[]
}

export const MAIL_PROVIDERS: MailProviderPreset[] = [
	{
		key: 'yandex',
		label: 'Яндекс',
		smtpHost: 'smtp.yandex.ru',
		smtpPort: 465,
		imapHost: 'imap.yandex.ru',
		imapPort: 993,
		domains: ['yandex.ru', 'yandex.by', 'ya.ru', 'yandex.com', 'yandex.kz'],
		steps: [
			'Откройте Яндекс ID → «Безопасность» → «Пароли приложений».',
			'Создайте пароль для почты, назовите его «TenderOptima».',
			'Скопируйте пароль и вставьте его ниже.',
		],
	},
	{
		key: 'mailru',
		label: 'Mail.ru',
		smtpHost: 'smtp.mail.ru',
		smtpPort: 465,
		imapHost: 'imap.mail.ru',
		imapPort: 993,
		domains: ['mail.ru', 'inbox.ru', 'list.ru', 'bk.ru', 'internet.ru'],
		steps: [
			'Откройте настройки почты → «Безопасность» → «Пароли для внешних приложений».',
			'Добавьте пароль с доступом к почте.',
			'Скопируйте его и вставьте ниже.',
		],
	},
	{
		key: 'gmail',
		label: 'Gmail',
		smtpHost: 'smtp.gmail.com',
		smtpPort: 465,
		imapHost: 'imap.gmail.com',
		imapPort: 993,
		domains: ['gmail.com', 'googlemail.com'],
		steps: [
			'Включите двухэтапную проверку в аккаунте Google.',
			'Откройте «Пароли приложений» и создайте пароль для почты.',
			'Скопируйте 16 символов и вставьте их ниже.',
		],
	},
	{
		key: 'other',
		label: 'Другая',
		smtpHost: '',
		smtpPort: null,
		imapHost: '',
		imapPort: null,
		domains: [],
		steps: [
			'Узнайте у администратора почты адреса серверов SMTP и IMAP и порты.',
			'Укажите их в полях ниже.',
			'Пароль — от ящика или пароль приложения, если почта его требует.',
		],
	},
]

/** The provider the typed address belongs to, or null when unknown. */
export function providerForEmail(email: string): MailProviderPreset | null {
	const domain = email.trim().toLowerCase().split('@')[1] ?? ''
	if (!domain) return null
	return MAIL_PROVIDERS.find((p) => p.domains.includes(domain)) ?? null
}

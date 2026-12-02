/**
 * Mail providers a buyer usually has: servers and ports are filled in by
 * the choice, the buyer only types the address and an app password.
 * The steps say where the app password is made: buyers do not know that
 * their ordinary mailbox password will be refused.
 */
export interface MailGuideStep {
	title: string
	text: string
	/** the provider's own page for this step; opens in a new tab */
	url?: string
	/** button text for the link */
	linkLabel?: string
}

export interface MailProviderPreset {
	key: 'yandex' | 'mailru' | 'gmail' | 'other'
	label: string
	smtpHost: string
	smtpPort: number | null
	imapHost: string
	imapPort: number | null
	/** domains that pick this provider from the typed address */
	domains: string[]
	/** done once per mailbox; without it a correct app password is still refused */
	prepare?: MailGuideStep
	steps: MailGuideStep[]
	/** what the app password looks like at this provider */
	passwordHint: string
	/** shown with the steps' explanations (e.g. no «app passwords» item) */
	note?: string
	/** said after a successful connection, not before (owner 2026-12-02) */
	afterConnectNote?: string
}

// Wording checked against the providers' help pages on 2026-12-02:
// yandex.ru/support/id/ru/authorization/app-passwords,
// yandex.ru/support/mail/ru/mail-clients/others, help.mail.ru/mail/login/mailer,
// support.google.com/accounts/answer/185833. Recheck before changing.
export const MAIL_PROVIDERS: MailProviderPreset[] = [
	{
		key: 'yandex',
		label: 'Яндекс',
		smtpHost: 'smtp.yandex.ru',
		smtpPort: 465,
		imapHost: 'imap.yandex.ru',
		imapPort: 993,
		domains: ['yandex.ru', 'yandex.by', 'ya.ru', 'yandex.com', 'yandex.kz'],
		prepare: {
			title: 'Разрешите почтовые программы',
			text: 'Яндекс Почта → Настройки → «Почтовые программы». Включите «С сервера imap.yandex.ru по протоколу IMAP» и проверьте, что включены «Пароли приложений и OAuth-токены». Сохраните.',
			url: 'https://mail.yandex.ru/#setup/client',
			linkLabel: 'Открыть настройки Яндекс Почты',
		},
		steps: [
			{
				title: 'Откройте «Пароли приложений»',
				text: 'Яндекс ID → «Безопасность» → «Доступ к вашим данным» → «Пароли приложений».',
				url: 'https://id.yandex.ru/security/app-passwords',
				linkLabel: 'Открыть Яндекс ID',
			},
			{
				title: 'Создайте пароль для почты',
				text: 'В «Создать пароль приложения» выберите «Почта», назовите его «TenderOptima» и нажмите «Далее».',
			},
			{
				title: 'Скопируйте пароль',
				text: 'Яндекс покажет его один раз. Если закрыли окно, не скопировав, — удалите этот пароль и создайте новый.',
			},
		],
		passwordHint: '16 латинских букв',
		afterConnectNote: 'Если пароль только что создан, Яндекс иногда включает его не сразу — до 2–3 часов. Если письма не пойдут, проверьте подключение ещё раз позже.',
	},
	{
		key: 'mailru',
		label: 'Mail.ru',
		smtpHost: 'smtp.mail.ru',
		smtpPort: 465,
		imapHost: 'imap.mail.ru',
		imapPort: 993,
		domains: ['mail.ru', 'inbox.ru', 'list.ru', 'bk.ru', 'internet.ru'],
		prepare: {
			title: 'Проверьте, что к почте привязан телефон',
			text: 'Без телефона Mail.ru не даст создать пароль. Посмотреть: «Контакты и адреса» в настройках аккаунта.',
			url: 'https://id.mail.ru/contacts',
			linkLabel: 'Открыть контакты Mail.ru',
		},
		steps: [
			{
				title: 'Откройте «Пароли для внешних приложений»',
				text: 'Почта Mail.ru → «Настройки» → «Все настройки» → «Безопасность» → «Пароли для внешних приложений».',
				url: 'https://account.mail.ru/user/2-step-auth/passwords',
				linkLabel: 'Открыть Mail.ru',
			},
			{
				title: 'Создайте пароль',
				text: '«Создать» → название «TenderOptima» → «Продолжить» → «Полный доступ к Почте» → «Продолжить».',
			},
			{
				title: 'Скопируйте пароль',
				text: 'Скопируйте его и вставьте ниже.',
			},
		],
		passwordHint: 'около 20 латинских букв и цифр',
	},
	{
		key: 'gmail',
		label: 'Gmail',
		smtpHost: 'smtp.gmail.com',
		smtpPort: 465,
		imapHost: 'imap.gmail.com',
		imapPort: 993,
		domains: ['gmail.com', 'googlemail.com'],
		prepare: {
			title: 'Включите двухэтапную аутентификацию',
			text: 'Без неё Google не показывает пароли приложений. Если уже включена — пропустите.',
			url: 'https://myaccount.google.com/signinoptions/twosv',
			linkLabel: 'Открыть аккаунт Google',
		},
		steps: [
			{
				title: 'Откройте «Пароли приложений»',
				text: 'В меню Google этого пункта не найти — откройте по ссылке. Название — «TenderOptima», нажмите «Создать».',
				url: 'https://myaccount.google.com/apppasswords',
				linkLabel: 'Открыть пароли приложений',
			},
			{
				title: 'Скопируйте 16 букв',
				text: 'Google покажет пароль один раз. Пробелы копировать можно — мы их уберём.',
			},
		],
		passwordHint: '16 латинских букв, можно с пробелами',
		note: 'Не видите пункт «Пароли приложений»? Значит, Google не разрешает их для этого аккаунта: так бывает у рабочих и учебных аккаунтов и при включённой «Дополнительной защите». Тогда подключите другую почту. Если позже смените пароль от Google, пароль приложения нужно будет создать заново.',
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
			{
				title: 'Узнайте адреса серверов',
				text: 'Спросите у администратора почты адреса серверов отправки (SMTP) и получения (IMAP) и порты, укажите их ниже.',
			},
			{
				title: 'Пароль',
				text: 'Пароль от ящика или пароль приложения, если ваша почта его требует.',
			},
		],
		passwordHint: '',
	},
]

/** The provider the typed address belongs to, or null when unknown. */
export function providerForEmail(email: string): MailProviderPreset | null {
	const domain = email.trim().toLowerCase().split('@')[1] ?? ''
	if (!domain) return null
	return MAIL_PROVIDERS.find((p) => p.domains.includes(domain)) ?? null
}

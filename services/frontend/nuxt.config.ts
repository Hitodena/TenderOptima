export default defineNuxtConfig({
	compatibilityDate: '2025-07-15',
	devtools: { enabled: true },
	typescript: { strict: true },

	modules: [
		'@nuxt/ui',
		'nuxt-zod-i18n',
		'@nuxtjs/i18n',
		'@nuxt/eslint',
		'nuxt-skill-hub',
	],
	// without explicit targets skill-hub autodetects agents and writes .cursor/
	skillHub: { targets: ['claude-code'] },
	css: ['~/assets/css/main.css'],

	runtimeConfig: {
		backendInternalUrl: String(
			import.meta.env.NUXT_BACKEND_INTERNAL_URL ?? 'http://127.0.0.1:8000',
		),
		public: {
			apiBase: String(import.meta.env.API_BASE ?? '/api'),
			maxUploadFiles: Number(import.meta.env.MAX_UPLOAD_FILES ?? '2'),
			maxRequestUploadSize: Number(
				import.meta.env.MAX_UPLOAD_SIZE ?? (10 * 1024 * 1024).toString(),
			),
			maxTzUploadSize: Number(
				import.meta.env.MAX_TZ_UPLOAD_SIZE
					?? (100 * 1024 * 1024).toString(),
			),
			maxIdeaUploadFiles: Number(
				import.meta.env.MAX_IDEA_UPLOAD_FILES ?? '10',
			),
			maxIdeaUploadSize: Number(
				import.meta.env.MAX_IDEA_UPLOAD_SIZE
					?? (5 * 1024 * 1024).toString(),
			),
			contactEmail: String(
				import.meta.env.CONTACT_EMAIL ?? 'support@tenderoptima.by',
			),
			contactPhone: String(
				import.meta.env.CONTACT_PHONE ?? '+375 29 12 12 960',
			),
			contactTelegram: String(
				import.meta.env.CONTACT_TELEGRAM ?? 'tenderoptima_bot',
			),
		},
	},

	i18n: {
		locales: [{ code: 'ru', language: 'ru-RU' }],
		defaultLocale: 'ru',
	},

	ui: {
		theme: {
			transitions: true,
			colors: [
				'primary',
				'secondary',
				'error',
				'success',
				'warning',
				'info',
				'neutral',
			],
			defaultVariants: {
				color: 'primary',
				size: 'md',
			},
		},
	},

	colorMode: {
		preference: 'light',
		fallback: 'light',
	},
	fonts: {
		families: [
			{ name: 'Plus Jakarta Sans', provider: 'google', global: true },
			{ name: 'Inter', provider: 'google', global: true },
			{ name: 'JetBrains Mono', provider: 'google', global: true },
		],
	},

	// The production server has little memory: source maps for the server
	// bundle made the Nitro step run out of memory (SIGKILL) during deploy.
	sourcemap: { server: false, client: false },

	vite: {
		optimizeDeps: {
			include: ['@vue/devtools-core', '@vue/devtools-kit', 'axios', 'zod'],
		},
	},

	app: {
		head: {
			title: 'TenderOptima',
			link: [
				{
					rel: 'stylesheet',
					href: 'https://api.fontshare.com/v2/css?f[]=satoshi@500,900&display=swap',
				},
			],
		},
	},

	nitro: {
		routeRules: {
			'/legal/**.pdf': {
				headers: {
					'Content-Disposition': 'inline',
				},
			},
		},
	},
});

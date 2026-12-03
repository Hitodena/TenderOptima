<template>
	<UContainer class="pb-28 pt-4 md:py-10">
		<div class="mx-auto max-w-lg">
			<div class="mb-4 flex items-center gap-3">
				<div class="min-w-0 flex-1">
					<p class="text-xl font-bold text-highlighted">{{ stepTitle }}</p>
					<p class="text-xs text-muted">{{ t('welcome.stepOf').replace('{n}', String(step)).replace('{total}', '3') }}</p>
				</div>
				<UButton color="neutral" variant="ghost" size="sm" @click="finish">{{ t('welcome.skip') }}</UButton>
			</div>
			<div class="mb-6 flex gap-1.5" aria-hidden="true">
				<span v-for="i in 3" :key="i" class="h-1 flex-1 rounded-full" :class="i <= step ? 'bg-primary' : 'bg-elevated'" />
			</div>

			<!-- 1. where the letters to suppliers come from -->
			<div v-if="step === 1" class="space-y-3">
				<p class="text-[15px] leading-relaxed">{{ t('welcome.mailIntro') }}</p>
				<button
					v-for="o in mailOptions"
					:key="o.key"
					type="button"
					class="w-full rounded-2xl border p-4 text-left transition-colors"
					:class="mailMode === o.key ? 'border-primary ring-1 ring-primary bg-primary/5' : 'border-default'"
					:aria-pressed="mailMode === o.key"
					@click="mailMode = o.key"
				>
					<span class="flex items-center justify-between gap-2">
						<span class="text-base font-semibold">{{ o.title }}</span>
						<UBadge v-if="o.badge" color="success" variant="subtle" size="sm">{{ o.badge }}</UBadge>
					</span>
					<span class="mt-1.5 block text-[13px] leading-snug text-muted">{{ o.text }}</span>
				</button>
				<UButton block size="xl" class="mt-2" @click="step = mailMode === 'own' ? 2 : 3">{{ t('welcome.next') }}</UButton>
			</div>

			<!-- 2. connect the buyer's own mailbox -->
			<div v-else-if="step === 2" class="space-y-4">
				<div>
					<p class="mb-2 text-sm font-medium">{{ t('profile.mailProviderLabel') }}</p>
					<div class="flex flex-wrap gap-2">
						<UButton
							v-for="p in MAIL_PROVIDERS"
							:key="p.key"
							:color="provider === p.key ? 'primary' : 'neutral'"
							:variant="provider === p.key ? 'soft' : 'outline'"
							class="rounded-full"
							@click="pickProvider(p.key)"
						>{{ p.label }}</UButton>
					</div>
				</div>
				<UFormField label="Email">
					<UInput
						id="welcome-email"
						v-model="mail.email"
						type="email"
						inputmode="email"
						autocomplete="email"
						size="xl"
						class="w-full"
						placeholder="zakupki@company.by"
						@blur="guessProvider"
					/>
				</UFormField>
				<UFormField
					:label="t('profile.mailAppPasswordLabel')"
					:hint="currentProvider.passwordHint"
				>
					<UInput id="welcome-password" v-model="mail.password" type="password" autocomplete="new-password" size="xl" class="w-full" />
				</UFormField>
				<!-- the password right under the address; how to get it below -->
				<MailAppPasswordGuide :provider="currentProvider" />
				<UAlert
					v-if="passwordLooksOrdinary"
					color="warning"
					variant="soft"
					icon="i-lucide-triangle-alert"
					:title="t('profile.mailOrdinaryTitle')"
					:description="t('profile.mailOrdinaryText').replace('{hint}', currentProvider.passwordHint)"
				/>
				<div v-if="provider === 'other' || serversOpen" class="grid grid-cols-2 gap-3">
					<UFormField label="SMTP host"><UInput v-model="mail.smtp_host" class="w-full" placeholder="smtp.example.com" /></UFormField>
					<UFormField label="SMTP port"><UInput v-model="mail.smtp_port" inputmode="numeric" class="w-full" /></UFormField>
					<UFormField label="IMAP host"><UInput v-model="mail.imap_host" class="w-full" placeholder="imap.example.com" /></UFormField>
					<UFormField label="IMAP port"><UInput v-model="mail.imap_port" inputmode="numeric" class="w-full" /></UFormField>
				</div>
				<button v-else type="button" class="text-left text-sm font-medium text-primary" @click="serversOpen = true">
					{{ t('profile.mailServersFilled').replace('{smtp}', mail.smtp_host).replace('{imap}', mail.imap_host) }}
				</button>
				<UAlert v-if="mailError" color="error" variant="soft" icon="i-lucide-circle-alert" :title="mailError.title" :description="mailError.text" />
				<p class="text-xs text-muted">{{ t('welcome.mailSafe') }}</p>
				<div class="space-y-2">
					<UButton block size="xl" :loading="savingMail" @click="connectMail">{{ t('welcome.connect') }}</UButton>
					<UButton block size="lg" color="neutral" variant="ghost" @click="mailMode = 'service'; step = 3">{{ t('welcome.useService') }}</UButton>
				</div>
			</div>

			<!-- 3. signature under every letter -->
			<div v-else class="space-y-4">
				<UAlert
					v-if="mailConnected"
					color="success"
					variant="soft"
					icon="i-lucide-circle-check"
					:description="t('welcome.mailConnected').replace('{email}', connectedEmail)
						+ (currentProvider.afterConnectNote ? ' ' + currentProvider.afterConnectNote : '')"
				/>
				<p class="text-[15px] leading-relaxed text-muted">{{ t('welcome.cardIntro') }}</p>
				<UTextarea
					id="welcome-card"
					v-model="card"
					autoresize
					:rows="6"
					size="xl"
					class="w-full"
					:placeholder="t('profile.businessCardPlaceholder')"
				/>
				<p v-if="cardTooShort" class="text-xs text-warning">{{ t('requests.businessCardModalWarnBody') }}</p>
				<UButton block size="xl" :loading="savingCard" @click="saveCardAndGo">{{ t('welcome.findFirst') }}</UButton>
				<p class="text-center text-xs text-muted">{{ t('welcome.tourHint') }}</p>
			</div>
		</div>

		<!-- «Пропустить» without the buyer's own mailbox: say where the letters
		     will come from (owner 2026-12-03) -->
		<UModal v-model:open="skipNoticeOpen" :title="t('welcome.skipNoticeTitle')" :description="t('welcome.skipNoticeText')" :ui="{ content: 'max-w-md' }">
			<template #footer>
				<div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
					<UButton color="neutral" variant="outline" size="lg" block class="sm:w-auto" :label="t('welcome.skipNoticeOk')" @click="leave" />
					<UButton size="lg" block class="sm:w-auto" :label="t('welcome.skipNoticeConnect')" @click="connectFromNotice" />
				</div>
			</template>
		</UModal>
	</UContainer>
</template>

<script lang="ts" setup>
import type { MailAccountCreate, UserResponse } from '#shared/types'
import { MAIL_PROVIDERS, providerForEmail, type MailProviderPreset } from '#shared/constants/mailProviders'
import { getApiErrorDetail } from '#shared/utils/apiError'
import {
	cleanAppPassword,
	looksLikeOrdinaryPassword,
	mailFailureMessage,
	mailFailureReason,
	type MailFailureMessage,
} from '#shared/utils/mailConnect'
import { t } from '~/constants/translations'

definePageMeta({ layout: 'default' })
useHead({ title: 'Настройка — TenderOptima' })

const { get, post, patch } = useApi()
const { invalidate: invalidateUser } = useCurrentUser()

const step = ref<1 | 2 | 3>(1)
const mailMode = ref<'own' | 'service'>('own')
const mailOptions = computed(() => [
	{ key: 'own' as const, title: t('welcome.ownTitle'), text: t('welcome.ownText'), badge: t('welcome.recommended') },
	{ key: 'service' as const, title: t('welcome.serviceTitle'), text: t('welcome.serviceText'), badge: '' },
])
const stepTitle = computed(() => [t('welcome.title1'), t('welcome.title2'), t('welcome.title3')][step.value - 1])

const provider = ref<MailProviderPreset['key']>('yandex')
const serversOpen = ref(false)
const mail = reactive({ email: '', password: '', smtp_host: '', smtp_port: '465', imap_host: '', imap_port: '993' })
const currentProvider = computed(() => MAIL_PROVIDERS.find((p) => p.key === provider.value) ?? MAIL_PROVIDERS[0]!)
const savingMail = ref(false)
const mailError = ref<MailFailureMessage | null>(null)
const passwordLooksOrdinary = computed(() => looksLikeOrdinaryPassword(mail.password, provider.value))
const mailConnected = ref(false)
const connectedEmail = ref('')

function pickProvider(key: MailProviderPreset['key']) {
	provider.value = key
	const p = currentProvider.value
	mail.smtp_host = p.smtpHost
	mail.imap_host = p.imapHost
	if (p.smtpPort) mail.smtp_port = String(p.smtpPort)
	if (p.imapPort) mail.imap_port = String(p.imapPort)
	serversOpen.value = false
}
pickProvider(provider.value)

function guessProvider() {
	const p = providerForEmail(mail.email)
	if (p && p.key !== provider.value) pickProvider(p.key)
}

/** The service checks sending and receiving before it saves the mailbox. */
async function connectMail() {
	const smtpPort = Number(mail.smtp_port)
	const imapPort = Number(mail.imap_port)
	const password = cleanAppPassword(mail.password)
	if (!mail.email.trim() || !password) {
		mailError.value = { title: t('welcome.mailMissing'), text: '' }
		return
	}
	if (!Number.isInteger(smtpPort) || !Number.isInteger(imapPort)) {
		mailError.value = { title: t('profile.invalidMailPort'), text: '' }
		return
	}
	savingMail.value = true
	mailError.value = null
	try {
		const payload: MailAccountCreate = {
			email: mail.email.trim(),
			password,
			smtp_host: mail.smtp_host.trim(),
			smtp_port: smtpPort,
			imap_host: mail.imap_host.trim(),
			imap_port: imapPort,
		}
		await post('/auth/me/mail-account', payload)
		mailConnected.value = true
		connectedEmail.value = payload.email
		mail.password = ''
		step.value = 3
	} catch (e: unknown) {
		mailError.value = friendlyMailError(e)
	} finally {
		savingMail.value = false
	}
}

/** The check said no: tell what to do, not the server's technical text. */
function friendlyMailError(e: unknown): MailFailureMessage {
	const detail = getApiErrorDetail(e)
	if (!detail || /verification failed|SMTP|IMAP/i.test(detail)) {
		return mailFailureMessage(mailFailureReason(e), provider.value)
	}
	return { title: detail, text: '' }
}

const card = ref('')
const savingCard = ref(false)
const cardTooShort = computed(() => card.value.trim().split('\n').filter(Boolean).length < 3)

onMounted(async () => {
	try {
		const user = await get<UserResponse>('/auth/me')
		card.value = user.business_info ?? ''
	} catch {
		// the card stays empty; the buyer can fill it in
	}
})

async function saveCardAndGo() {
	savingCard.value = true
	try {
		if (card.value.trim()) await patch('/auth/me', { business_info: card.value.trim() })
		invalidateUser()
	} catch {
		// the card can be filled in later in the settings
	} finally {
		savingCard.value = false
	}
	await navigateTo('/requests')
}

const skipNoticeOpen = ref(false)
function finish() {
	// already chose «С адреса TenderOptima» and went on: nothing to tell
	const choseService = mailMode.value === 'service' && step.value === 3
	if (!mailConnected.value && !choseService) {
		skipNoticeOpen.value = true
		return
	}
	leave()
}
// «Пропустить» goes on at once with the TenderOptima address: straight to
// the first search, not just closing the window (owner 2026-12-03)
async function leave() {
	skipNoticeOpen.value = false
	invalidateUser()
	await navigateTo('/requests', { replace: true })
}
function connectFromNotice() {
	skipNoticeOpen.value = false
	mailMode.value = 'own'
	step.value = 2
}
</script>

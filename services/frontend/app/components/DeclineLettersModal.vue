<template>
	<UModal v-model:open="isOpen" :ui="EMAIL_LETTER_MODAL_UI">
		<template #header>
			<div class="min-w-0">
				<p class="text-lg font-semibold text-highlighted">Письмо остальным поставщикам</p>
				<p class="text-sm text-muted">
					Каждый получит отдельное письмо в свою переписку — адреса других поставщиков он не увидит.
				</p>
			</div>
		</template>
		<template #body>
			<div class="space-y-4">
				<p v-if="!candidates.length" class="text-sm text-muted">
					Писать некому: остальные ответившие поставщики уже получили письмо.
				</p>
				<template v-else>
					<div>
						<div class="mb-1.5 flex items-center justify-between gap-2">
							<p class="text-sm font-medium text-highlighted">Кому · {{ selectedIds.length }} из {{ candidates.length }}</p>
							<UButton
								size="xs"
								variant="ghost"
								color="neutral"
								:label="selectedIds.length === candidates.length ? 'Снять все' : 'Отметить всех'"
								@click="toggleAll"
							/>
						</div>
						<ul class="max-h-48 divide-y divide-default/60 overflow-y-auto rounded-lg border border-default">
							<li v-for="c in candidates" :key="c.rs_id" class="flex items-center gap-3 px-3 py-2">
								<UCheckbox
									:model-value="selectedIds.includes(c.rs_id)"
									:aria-label="`Отправить: ${c.name}`"
									@update:model-value="(v) => toggleOne(c.rs_id, Boolean(v))"
								/>
								<span class="min-w-0 flex-1">
									<span class="block truncate text-sm font-medium">{{ c.name }}</span>
									<span class="block truncate text-xs text-muted">{{ c.email }}</span>
								</span>
							</li>
						</ul>
						<p v-if="alreadySent" class="mt-1.5 text-xs text-muted">
							Уже получили письмо: {{ alreadySent }} — повторно не отправляется.
						</p>
					</div>

					<URadioGroup
						v-model="mode"
						orientation="horizontal"
						:items="[
							{ label: 'Одинаковый текст всем', value: 'same' },
							{ label: 'Свой текст каждому', value: 'each' },
						]"
					/>

					<UFormField v-if="mode === 'same'" label="Текст письма">
						<div class="flex flex-col gap-2">
							<InsertBusinessInfoButton v-model="commonBody" class="self-start" />
							<UTextarea v-model="commonBody" :rows="12" autoresize class="w-full" />
						</div>
					</UFormField>
					<div v-else class="space-y-3">
						<UFormField
							v-for="c in selectedCandidates"
							:key="c.rs_id"
							:label="c.name"
						>
							<UTextarea v-model="bodies[c.rs_id]" :rows="8" autoresize class="w-full" />
						</UFormField>
					</div>

					<UAlert
						v-if="!canSend"
						color="warning"
						variant="soft"
						icon="i-lucide-mail"
						:description="quotaMessage ?? 'Лимит исходящих писем исчерпан'"
					/>
					<UAlert v-if="error" color="error" variant="soft" :description="error" />
				</template>
			</div>
		</template>
		<template #footer>
			<div :class="EMAIL_LETTER_MODAL_FOOTER_CLASS">
				<UButton color="neutral" variant="ghost" @click="close">Отменить</UButton>
				<UButton
					v-if="candidates.length"
					leading-icon="i-lucide-send"
					:loading="sending"
					:disabled="!selectedIds.length || !canSend || hasEmptyBody"
					@click="send"
				>
					Отправить · {{ selectedIds.length }}
				</UButton>
			</div>
		</template>
	</UModal>
</template>

<script lang="ts" setup>
import type { SubscriptionResponse, ThreadSummary } from '#shared/types'
import {
	EMAIL_LETTER_MODAL_FOOTER_CLASS,
	EMAIL_LETTER_MODAL_UI,
} from '#shared/constants/emailModal'
import { getApiErrorDetail } from '#shared/utils/apiError'
import { canSendMail, mailingBlockMessage } from '#shared/utils/subscriptionAccess'
import { formatDomainLabel } from '#shared/utils/url'

const props = defineProps<{
	requestId: string
	requestQuery: string
	threads: ThreadSummary[]
	subscription?: SubscriptionResponse | null
	demo?: boolean
	/** opened from one supplier's column: only that supplier is ticked */
	onlyRsId?: string | null
}>()

const isOpen = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ sent: [] }>()

const { post } = useApi()
const toast = useToast()
const { ensureLoaded, businessInfo } = useBusinessInfo()

type Candidate = { rs_id: string; name: string; email: string }

/** Answered suppliers, not the winner, not written to yet. */
const candidates = computed<Candidate[]>(() =>
	props.threads
		.filter((th) => !th.is_winner && th.message_count > 0 && !th.decline_sent)
		.map((th) => ({
			rs_id: th.rs_id,
			name: th.supplier.domain ? formatDomainLabel(th.supplier.domain) : th.supplier.company_name,
			email: th.supplier.main_email,
		})),
)
const alreadySent = computed(() => props.threads.filter((th) => th.decline_sent).length)

const selectedIds = ref<string[]>([])
const selectedCandidates = computed(() => candidates.value.filter((c) => selectedIds.value.includes(c.rs_id)))
const mode = ref<'same' | 'each'>('same')
const commonBody = ref('')
const bodies = ref<Record<string, string>>({})
const sending = ref(false)
const error = ref('')

const canSend = computed(() => Boolean(props.demo) || canSendMail(props.subscription, selectedIds.value.length || 1))
const quotaMessage = computed(() => (props.demo ? null : mailingBlockMessage(props.subscription, selectedIds.value.length || 1)))
const hasEmptyBody = computed(() =>
	mode.value === 'same'
		? !commonBody.value.trim()
		: selectedCandidates.value.some((c) => !(bodies.value[c.rs_id] ?? '').trim()),
)

/** Business wording: thanks, the decision, no details of the winner's offer. */
function defaultBody(signature: string): string {
	const subject = props.requestQuery ? ` по запросу «${props.requestQuery}»` : ''
	const text = `Добрый день!

Благодарим вас за коммерческое предложение${subject} и за время, уделённое его подготовке.

По итогам рассмотрения всех поступивших предложений принято решение о выборе другого поставщика.

Ваше предложение и контакты сохранены. Будем рады направить вам запрос при следующих закупках.

С уважением,`
	return signature.trim() ? `${text}\n${signature.trim()}` : text
}

function close() {
	isOpen.value = false
}

function toggleOne(rsId: string, on: boolean) {
	selectedIds.value = on
		? [...new Set([...selectedIds.value, rsId])]
		: selectedIds.value.filter((x) => x !== rsId)
}

function toggleAll() {
	selectedIds.value = selectedIds.value.length === candidates.value.length
		? []
		: candidates.value.map((c) => c.rs_id)
}

// «Свой текст каждому» starts from the common text
watch(mode, (m) => {
	if (m !== 'each') return
	for (const c of candidates.value) {
		if (!(bodies.value[c.rs_id] ?? '').trim()) bodies.value[c.rs_id] = commonBody.value
	}
})

watch(isOpen, async (open) => {
	if (!open) return
	error.value = ''
	mode.value = 'same'
	selectedIds.value = props.onlyRsId && candidates.value.some((c) => c.rs_id === props.onlyRsId)
		? [props.onlyRsId]
		: candidates.value.map((c) => c.rs_id)
	bodies.value = {}
	commonBody.value = defaultBody('')
	await ensureLoaded()
	commonBody.value = defaultBody(businessInfo.value)
}, { immediate: true })

async function send() {
	sending.value = true
	error.value = ''
	try {
		const letters = selectedCandidates.value.map((c) => ({
			rs_id: c.rs_id,
			body: (mode.value === 'same' ? commonBody.value : bodies.value[c.rs_id] ?? '').trim(),
		}))
		const res = await post<{ queued: number; skipped: Record<string, string> }>(
			`/requests/${props.requestId}/decline-letters`,
			{ letters },
		)
		const skipped = Object.keys(res.skipped ?? {}).length
		toast.add({
			title: `Отправлено писем: ${res.queued}`,
			description: skipped ? `Не отправлено: ${skipped} (уже получили или не отвечали)` : undefined,
			color: 'success',
			icon: 'i-lucide-mail-check',
		})
		emit('sent')
		isOpen.value = false
	} catch (e: unknown) {
		error.value = getApiErrorDetail(e) ?? 'Не удалось отправить письма'
	} finally {
		sending.value = false
	}
}
</script>

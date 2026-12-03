<template>
	<ClientOnly>
		<template v-if="tour.isRunning.value">
			<!-- on its page: dim everything but one element, one button forward -->
			<div v-if="onTourPage && !tour.paused.value" class="onboarding-tour" role="dialog" aria-modal="true" :aria-label="`Обучение, шаг ${tour.step.value} из ${TOUR_STEPS}`">
				<div class="fixed inset-x-0 top-0 z-[92] flex h-10 items-center gap-3 bg-primary px-4 text-sm text-white">
					<span class="font-semibold">Обучение</span>
					<span class="tabular-nums whitespace-nowrap">{{ tour.step.value }} из {{ TOUR_STEPS }}</span>
					<span class="h-1.5 w-24 overflow-hidden rounded-full bg-slate-700 sm:w-40" aria-hidden="true">
						<span class="block h-full rounded-full bg-sky-400 transition-all" :style="{ width: `${progress}%` }" />
					</span>
					<button type="button" class="ml-auto text-slate-300 underline-offset-2 hover:text-white hover:underline" @click="exitOpen = true">
						<span class="sm:hidden">Выйти</span><span class="hidden sm:inline">Выйти из обучения</span>
					</button>
				</div>

				<!-- spotlight: the hole lets the target show through, the blockers keep the path linear -->
				<template v-if="rect">
					<div class="pointer-events-none fixed z-[91] rounded-xl ring-4 ring-sky-400 transition-all duration-200" :class="{ 'onboarding-tour__pulse': clickTarget }" :style="holeStyle" />
					<div v-for="(b, i) in blockers" :key="i" class="fixed z-[90] bg-slate-900/55" :style="b" />
				</template>
				<div v-else class="fixed inset-0 z-[90] bg-slate-900/55" />

				<div
					ref="tipEl"
					class="fixed z-[93] flex flex-col gap-2.5 bg-default p-4 shadow-2xl sm:p-5"
					:class="[
						isMobile
							? (tipAtTop ? 'inset-x-0 top-10 rounded-b-2xl' : 'inset-x-0 bottom-0 rounded-t-2xl pb-[max(1.25rem,env(safe-area-inset-bottom))]')
							: 'w-[360px] rounded-2xl',
						{ 'cursor-pointer': tipClickable },
					]"
					:style="isMobile ? undefined : tipStyle"
					@click="onTipClick"
				>
					<p class="text-xs font-semibold text-primary">Шаг {{ tour.step.value }} из {{ TOUR_STEPS }}</p>
					<template v-if="current && (rect || !current.target)">
						<p class="text-lg font-bold leading-snug text-highlighted">{{ current.title }}</p>
						<p class="text-sm leading-relaxed text-muted">{{ isMobile && current.mobileText ? current.mobileText : current.text }}</p>
						<UButton
							v-if="current.action"
							size="lg"
							block
							:loading="busy"
							:label="current.action"
							@click="onAction"
						/>
					</template>
					<template v-else-if="current">
						<p class="flex items-center gap-2 text-base font-semibold text-highlighted">
							<UIcon name="i-lucide-loader" class="size-4 animate-spin text-primary" />
							{{ current.waiting }}
						</p>
						<!-- step 4 waits for a reply: the buyer can go on at once (owner 2026-12-03) -->
						<UButton v-if="tour.step.value === 4" size="lg" block label="Дальше" @click.stop="skipStep" />
						<!-- never hang: after a while the buyer can move on -->
						<div v-else-if="waitingTooLong" class="space-y-2">
							<p class="text-sm text-muted">Дольше обычного. Можно перейти к следующему шагу или закончить обучение.</p>
							<div class="flex gap-2">
								<UButton size="sm" label="Следующий шаг" @click="skipStep" />
								<UButton size="sm" color="neutral" variant="ghost" label="Закончить" @click="askExit" />
							</div>
						</div>
					</template>
					<p v-if="error" class="text-sm text-error">{{ error }}</p>
				</div>
			</div>

			<!-- away from its page: a small way back instead of blocking the app -->
			<div v-else-if="!onTourPage" class="fixed bottom-20 right-4 z-[85] flex items-center gap-2 rounded-full bg-primary py-2 pl-4 pr-2 text-sm text-white shadow-lg lg:bottom-6">
				<NuxtLink :to="tourPath" class="font-medium hover:underline">Продолжить обучение · {{ tour.step.value }}/{{ TOUR_STEPS }}</NuxtLink>
				<button type="button" class="grid size-7 place-items-center rounded-full hover:bg-white/20" aria-label="Выйти из обучения" @click="exitOpen = true">
					<UIcon name="i-lucide-x" class="size-4" />
				</button>
			</div>

			<UModal v-model:open="exitOpen" title="Выйти из обучения?" description="Пример запроса останется в списке запросов." :ui="{ content: 'max-w-md z-[96]', overlay: 'z-[95]' }">
				<template #footer>
					<div class="flex w-full justify-end gap-2">
						<UButton color="neutral" variant="ghost" label="Продолжить обучение" @click="exitOpen = false" />
						<UButton color="neutral" variant="outline" label="Выйти" @click="exitTour" />
					</div>
				</template>
			</UModal>
		</template>
	</ClientOnly>
</template>

<script lang="ts" setup>
import type { SubscriptionResponse } from '#shared/types'
import { TOUR_STEPS, useOnboardingTour } from '~/composables/useOnboardingTour'
import { TRIAL_DAYS, canStartTrial } from '#shared/utils/subscriptionAccess'

interface TourStep {
	/** data-tour value of the element to light up; none — a centred card */
	target?: string
	mobileTarget?: string
	title: string
	text: string
	mobileText?: string
	/** shown while the target is not on the page yet */
	waiting: string
	action?: string
}

const tour = useOnboardingTour()
const route = useRoute()
const router = useRouter()
const { post } = useApi()
const { user, invalidate, ensureLoaded } = useCurrentUser()

const subscription = computed<SubscriptionResponse | null>(
	() => (user.value?.subscription as SubscriptionResponse | null | undefined) ?? null,
)

const STEPS: Record<number, TourStep> = {
	1: {
		target: 'suppliers',
		title: 'Это компании по вашему запросу',
		text: 'Дальше покажем на примере, что будет, когда поставщики ответят на запрос.',
		waiting: 'Загружаем найденные компании…',
		action: 'Показать пример ответов',
	},
	2: {
		target: 'compliance',
		mobileTarget: 'latest-letter',
		title: 'Сервис сам прочитал ответ',
		text: 'Цену, срок и условия он достал из письма и сверил с вашим запросом.',
		waiting: 'Сервис читает письмо поставщика — несколько секунд…',
		action: 'Дальше',
	},
	// no button: the buyer presses the highlighted «Запросить недостающие»
	3: {
		target: 'request-missing',
		title: 'В предложении не хватает данных?',
		text: 'Шаблон запроса уже составлен. Отправка в один клик — нажмите на подсвеченную кнопку.',
		waiting: 'Сервис проверяет, чего не хватает в предложении…',
	},
	4: {
		target: 'latest-letter',
		title: 'Поставщик ответил',
		text: 'Сервис прочитал ответ и дополнил сравнение: недостающие сведения теперь на месте. Если поставщик что-то поменяет, это будет отмечено как «было …». Перечитывать переписку не нужно.',
		waiting: 'Письмо отправлено, ждём дополнение от поставщика…',
		action: 'Дальше',
	},
	5: {
		target: 'comparison',
		title: 'Все ответы в одной таблице',
		text: 'Строки — ваши требования, столбцы — поставщики. Нажмите на значение — откроется письмо, откуда оно взято.',
		mobileText: 'Выберите параметр — поставщики встанут от лучшего к худшему. Нажмите на предложение — откроется письмо, откуда оно взято.',
		waiting: 'Собираем таблицу сравнения…',
		action: 'Дальше',
	},
	// the end of the tour: back to the user's own request (owner 2026-12-02);
	// the trial is offered when they really send (offerTrial → TRIAL_STEP)
	6: {
		title: 'Теперь вы знаете, как это работает',
		text: 'Вернитесь к своему запросу: отметьте подходящих поставщиков и нажмите «Отправить запрос». Ответы придут сюда, а сервис разберёт и сравнит их так же, как в примере. Пример останется в списке запросов.',
		waiting: '',
		action: 'Вернуться к моему запросу',
	},
}

const isMobile = ref(false)
const rect = ref<DOMRect | null>(null)
// phones: the card sits at the bottom; a target in the lower half (the
// «Запросить недостающее» button above the reply box) would be covered by it,
// so then the card goes to the top (owner 2026-12-03: step 3 stuck on phones)
const tipAtTop = ref(false)
const tipEl = ref<HTMLElement | null>(null)
const busy = ref(false)
const error = ref('')
const exitOpen = ref(false)

// asked at the first real mailing (not at the end of the tour)
const TRIAL_STEP: TourStep = {
	title: 'Отправьте запрос настоящим поставщикам',
	text: `${TRIAL_DAYS} дней бесплатно — рассылка найденным компаниям, разбор ответов, сравнение.`,
	waiting: '',
	action: `Начать ${TRIAL_DAYS} дней бесплатно`,
}
// step 5 first points at the «Сравнение» tab; the table once it is open
const tableOpen = ref(false)
const onComparisonTab = computed(() => tour.step.value === 5 && !tableOpen.value)
const COMPARISON_TAB_STEP: TourStep = {
	target: 'comparison-tab',
	title: 'Все ответы в одной таблице',
	text: 'Нажмите «Сравнение» — ответы всех поставщиков соберутся в одну таблицу.',
	waiting: '',
}
const current = computed<TourStep | null>(() => {
	if (tour.step.value === TOUR_STEPS && tour.state.value.trialOnly) return TRIAL_STEP
	if (onComparisonTab.value) return COMPARISON_TAB_STEP
	return STEPS[tour.step.value] ?? null
})

// a step that waits for the page (a letter, the analysis) offers a way on
// after WAIT_LIMIT_MS instead of hanging (owner 2026-12-02)
const WAIT_LIMIT_MS = 45_000
const waitingTooLong = ref(false)
let waitTimer: ReturnType<typeof setTimeout> | null = null
const isWaiting = computed(() => Boolean(current.value && current.value.target && !rect.value))
watch([isWaiting, () => tour.step.value], ([waiting]) => {
	if (waitTimer) clearTimeout(waitTimer)
	waitTimer = null
	waitingTooLong.value = false
	if (waiting) waitTimer = setTimeout(() => { waitingTooLong.value = true }, WAIT_LIMIT_MS)
}, { immediate: true })
onBeforeUnmount(() => { if (waitTimer) clearTimeout(waitTimer) })
function askExit() {
	exitOpen.value = true
}
function skipStep() {
	const next = tour.step.value + 1
	if (next > TOUR_STEPS) tour.finish()
	else tour.goto(next)
}
const progress = computed(() => Math.round((tour.step.value / TOUR_STEPS) * 100))

const tourPath = computed(() => {
	const s = tour.state.value
	if (tour.step.value === 1) return `/requests/${s.sourceRequestId}`
	if (tour.step.value === 6) return route.fullPath
	return `/requests/${s.demoRequestId}/responses`
})
const onTourPage = computed(() => tour.step.value === 6 || route.path === tourPath.value)

const targetKey = computed(() => {
	const c = current.value
	if (!c?.target) return null
	if (onComparisonTab.value) return 'comparison-tab'
	return isMobile.value && c.mobileTarget ? c.mobileTarget : c.target
})

// steps without a button: the buyer presses the lit element itself, so the
// frame pulses and the card does the same (owner 2026-12-03)
const clickTarget = computed(() => tour.step.value === 3 || onComparisonTab.value)
const tipClickable = computed(() => (onComparisonTab.value || tour.step.value === 3) && Boolean(rect.value))
function onTipClick() {
	if (tipClickable.value) findTarget()?.click()
}

// the tab sits next to «Переписка»: a tight frame keeps that one clear
const pad = computed(() => (targetKey.value === 'comparison-tab' ? 3 : 8))
const holeStyle = computed(() => {
	const r = rect.value
	const PAD = pad.value
	if (!r) return {}
	return {
		top: `${r.top - PAD}px`,
		left: `${r.left - PAD}px`,
		width: `${r.width + PAD * 2}px`,
		height: `${r.height + PAD * 2}px`,
	}
})

/** four dimmed panes around the hole: clicks outside the target go nowhere */
const blockers = computed(() => {
	const r = rect.value
	const PAD = pad.value
	if (!r) return []
	const top = Math.max(r.top - PAD, 0)
	const bottom = r.bottom + PAD
	const left = Math.max(r.left - PAD, 0)
	const right = r.right + PAD
	return [
		{ top: '0', left: '0', right: '0', height: `${top}px` },
		{ top: `${bottom}px`, left: '0', right: '0', bottom: '0' },
		{ top: `${top}px`, left: '0', width: `${left}px`, height: `${bottom - top}px` },
		{ top: `${top}px`, left: `${right}px`, right: '0', height: `${bottom - top}px` },
	]
})

const TIP_W = 360
const tipStyle = computed(() => {
	const r = rect.value
	if (!r || !current.value?.target || typeof window === 'undefined') {
		return { top: '50%', left: '50%', transform: 'translate(-50%, -50%)' }
	}
	const vw = window.innerWidth
	const vh = window.innerHeight
	const gap = 20
	// the table fills the screen: the card goes to the top right corner
	if (targetKey.value === 'comparison') return { top: '56px', right: '16px' }
	const top = Math.min(Math.max(r.top, 56), vh - 280)
	if (r.right + gap + TIP_W < vw) return { top: `${top}px`, left: `${r.right + gap}px` }
	if (r.left - gap - TIP_W > 0) return { top: `${top}px`, left: `${r.left - gap - TIP_W}px` }
	const below = r.bottom + gap
	if (below + 240 < vh) return { top: `${below}px`, left: `${Math.min(Math.max(r.left, 16), vw - TIP_W - 16)}px` }
	return { top: `${Math.max(r.top - 260, 56)}px`, left: `${Math.min(Math.max(r.left, 16), vw - TIP_W - 16)}px` }
})

function findTarget(): HTMLElement | null {
	if (!targetKey.value) return null
	const nodes = document.querySelectorAll<HTMLElement>(`[data-tour="${targetKey.value}"]`)
	for (const el of nodes) {
		if (el.dataset.ready === 'false') continue
		const box = el.getBoundingClientRect()
		if (box.width > 0 && box.height > 0) return el
	}
	return null
}

let scrolledFor = ''
function measure() {
	if (typeof window === 'undefined') return
	// is the comparison table on screen (step 5)?
	tableOpen.value = Array.from(document.querySelectorAll<HTMLElement>('[data-tour="comparison"]'))
		.some((el) => el.getBoundingClientRect().width > 0)
	isMobile.value = window.innerWidth < 768
	if (!tour.isRunning.value || !onTourPage.value || tour.paused.value) {
		rect.value = null
		return
	}
	const el = findTarget()
	if (!el) {
		rect.value = null
		return
	}
	const vh = window.innerHeight
	const tipH = isMobile.value ? (tipEl.value?.offsetHeight || 240) : 0
	let box = el.getBoundingClientRect()
	// only a small target low on the screen moves the card up; a long list is
	// scrolled to its top instead
	if (isMobile.value) tipAtTop.value = box.height < vh / 2 && box.top + box.height / 2 > vh / 2
	// the free band of the screen between the tour bar and the card
	const minTop = isMobile.value && tipAtTop.value ? 40 + tipH + 8 : 48
	const maxBottom = isMobile.value ? (tipAtTop.value ? vh - 8 : vh - tipH - 8) : vh - 16
	const key = `${tour.step.value}:${targetKey.value}`
	if (scrolledFor !== key) {
		scrolledFor = key
		// a tall target (the list of found companies) is shown from its top:
		// its middle is where the rows locked on the free plan are blurred
		// (owner 2026-12-03)
		if (box.height > maxBottom - minTop) {
			el.style.scrollMarginTop = `${minTop + 56}px`
			el.scrollIntoView({ block: 'start', behavior: 'smooth' })
		} else {
			el.scrollIntoView({ block: 'center', behavior: 'smooth' })
		}
		box = el.getBoundingClientRect()
	}
	// keep the hole inside the free band, a tall table lights up its visible part
	const top = Math.max(box.top, minTop)
	const bottom = Math.min(box.bottom, maxBottom)
	rect.value = new DOMRect(box.left, top, box.width, Math.max(bottom - top, 40))
}

let timer: ReturnType<typeof setInterval> | null = null
onMounted(() => {
	measure()
	timer = setInterval(measure, 250)
	window.addEventListener('resize', measure)
})
onBeforeUnmount(() => {
	if (timer) clearInterval(timer)
	window.removeEventListener('resize', measure)
})

watch(() => tour.step.value, () => {
	error.value = ''
	scrolledFor = ''
	// no frame of the last step: step 6 opens in the centre at once
	rect.value = null
})

async function onAction() {
	error.value = ''
	const n = tour.step.value
	if (n === 1) return createDemo()
	if (n === 3) {
		// the dialog is the user's own work: the overlay waits until it is sent
		tour.paused.value = true
		findTarget()?.click()
		return
	}
	if (n === 6) return tour.state.value.trialOnly ? startTrial() : backToMyRequest()
	tour.goto(n + 1)
}

async function createDemo() {
	const source = tour.state.value.sourceRequestId
	if (!source) return
	busy.value = true
	try {
		const demo = await post<{ id: string }>(`/requests/${source}/demo`)
		tour.goto(2, { demoRequestId: demo.id })
		await router.push(`/requests/${demo.id}/responses`)
	} catch {
		error.value = 'Не получилось создать пример. Попробуйте ещё раз.'
	} finally {
		busy.value = false
	}
}

async function backToMyRequest() {
	const source = tour.state.value.sourceRequestId
	tour.finish()
	await router.push(source ? `/requests/${source}` : '/requests')
}

async function startTrial() {
	busy.value = true
	try {
		if (canStartTrial(subscription.value)) {
			await post('/subscriptions/me/trial')
			invalidate()
			await ensureLoaded()
		}
		const source = tour.state.value.sourceRequestId
		// the trial was asked at «Отправить запрос»: carry on with the letter
		tour.requestMailing(source)
		tour.finish()
		if (source && route.path !== `/requests/${source}`) await router.push(`/requests/${source}`)
	} catch {
		error.value = 'Не получилось начать пробный период. Попробуйте ещё раз.'
	} finally {
		busy.value = false
	}
}

// no way back into the tour after exit, so no promise of one; the buyer
// lands where a new request is made (owner 2026-12-03)
async function exitTour() {
	exitOpen.value = false
	tour.finish()
	await router.push('/requests')
}
</script>

<style scoped>
.onboarding-tour__pulse {
	animation: onboarding-pulse 1.6s ease-in-out infinite;
}
@keyframes onboarding-pulse {
	/* outline, not box-shadow: the ring itself is a box-shadow */
	0% { outline: 4px solid rgb(56 189 248 / 0.8); outline-offset: 0; }
	70%, 100% { outline: 4px solid rgb(56 189 248 / 0); outline-offset: 12px; }
}
</style>

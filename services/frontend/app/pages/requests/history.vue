<template>
	<UContainer class="pb-6 md:py-8 lg:py-12">
		<div class="mx-auto max-w-3xl md:max-w-6xl">
			<AppMobileBar
				v-model:search="search"
				title="Запросы"
				searchable
				search-placeholder="Поиск по запросам"
			>
				<template #actions>
					<UDropdownMenu :items="sortMenu" :content="{ align: 'end' }">
						<UButton
							color="neutral"
							variant="ghost"
							size="lg"
							icon="i-lucide-arrow-up-down"
							class="shrink-0"
							aria-label="Сортировка"
						/>
					</UDropdownMenu>
					<UButton
						color="neutral"
						variant="ghost"
						size="lg"
						icon="i-lucide-sliders-horizontal"
						class="relative shrink-0"
						aria-label="Фильтры"
						@click="filterOpen = true"
					>
						<span
							v-if="filterActive"
							class="absolute top-2 right-2 size-2 rounded-full bg-primary"
							aria-hidden="true"
						/>
					</UButton>
				</template>
			</AppMobileBar>

			<!-- phones: one filter sheet instead of tabs and chips -->
			<UDrawer v-model:open="filterOpen" title="Фильтры запросов" :ui="{ content: 'md:hidden' }">
				<template #body>
					<div class="space-y-4 pb-2">
						<div>
							<p class="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Показать</p>
							<div class="flex flex-wrap gap-2">
								<UButton
									v-for="o in REQUEST_SHOW_OPTIONS"
									:key="o.value"
									:color="listFilter.show === o.value ? 'primary' : 'neutral'"
									:variant="listFilter.show === o.value ? 'soft' : 'outline'"
									class="rounded-full"
									@click="listFilter.show = o.value"
								>{{ o.label }}</UButton>
							</div>
						</div>
						<div class="flex gap-2 pt-2">
							<UButton color="neutral" variant="soft" size="lg" class="flex-1 justify-center" @click="resetFilter">Сбросить</UButton>
							<UButton size="lg" class="flex-1 justify-center" @click="filterOpen = false">Показать</UButton>
						</div>
					</div>
				</template>
			</UDrawer>
			<div
				v-if="filterActive"
				class="-mx-4 mb-1 flex items-center justify-between border-b border-default/60 px-4 py-2 text-[13px] text-muted md:hidden"
			>
				<span>{{ filterLabel }} · {{ total }}</span>
				<button type="button" class="font-semibold text-primary" @click="resetFilter">Сбросить</button>
			</div>

			<div class="mb-4 hidden flex-row items-center justify-between gap-3 sm:mb-6 md:flex">
				<div>
					<h1 class="text-2xl font-bold text-highlighted sm:text-3xl">
						Запросы
					</h1>
				</div>
				<div class="flex items-center gap-3">
					<UInput
						v-model="search"
						placeholder="Поиск по запросам"
						icon="i-lucide-search"
						class="w-56"
						size="xl"
						type="search"
					/>
					<!-- the list is the home now: the main action in dark blue -->
					<UButton
						to="/requests"
						color="primary"
						leading-icon="i-lucide-search"
						size="lg"
						class="shrink-0"
					>
						Найти поставщиков
					</UButton>
				</div>
			</div>

			<!-- computers: the same «Показать» and sorting as the phone filter sheet -->
			<div class="mb-3 hidden flex-wrap items-center gap-2 md:flex" role="group" aria-label="Фильтр запросов">
				<UButton
					v-for="o in REQUEST_SHOW_OPTIONS"
					:key="o.value"
					size="sm"
					:color="listFilter.show === o.value ? 'primary' : 'neutral'"
					:variant="listFilter.show === o.value ? 'soft' : 'outline'"
					class="rounded-full"
					@click="() => { listFilter.show = o.value }"
				>{{ o.label }}</UButton>
				<UDropdownMenu :items="sortMenu" :content="{ align: 'end' }">
					<UButton
						size="sm"
						color="neutral"
						variant="ghost"
						icon="i-lucide-arrow-up-down"
						class="ml-auto"
						:label="currentSortLabel"
						aria-label="Сортировка"
					/>
				</UDropdownMenu>
			</div>

			<div v-if="loadingHistory" class="space-y-3">
				<USkeleton v-for="i in 8" :key="i" class="h-18 w-full rounded-xl" />
			</div>

			<template v-else-if="items.length">
				<!-- phones: a compact grouped list, two lines per request -->
				<p v-if="!visibleItems.length" class="py-10 text-center text-sm text-muted md:hidden">
					По этим фильтрам запросов нет.
				</p>
				<ul class="-mx-4 divide-y divide-default/60 border-y border-default/60 md:hidden">
					<li
						v-for="req in visibleItems"
						:key="req.id"
						class="flex items-center gap-1 active:bg-elevated/60"
					>
						<button type="button" class="min-w-0 flex-1 py-2.5 pl-4 text-left" @click="openRequest(req)">
							<span class="flex items-center gap-2">
								<span
									class="min-w-0 flex-1 truncate text-[15px] leading-snug"
									:class="hasUnreadMessages(req) ? 'font-semibold text-highlighted' : 'font-medium'"
								>{{ req.query }}</span>
								<span class="shrink-0 text-xs text-dimmed tabular-nums">{{ formatShortDate(req.last_reply_at || req.created_at) }}</span>
							</span>
							<!-- the newest answer, like the first line of a letter in mail -->
							<span
								v-if="req.last_reply_from"
								class="mt-0.5 block truncate text-[13px] text-muted"
							>
								<span :class="hasUnreadMessages(req) ? 'font-semibold text-highlighted' : 'font-medium text-default'">{{ replySender(req.last_reply_from) }}:</span>
								{{ req.last_reply_preview }}
							</span>
							<span class="mt-0.5 flex items-center gap-1.5 text-[13px] text-muted">
								<span class="size-1.5 shrink-0 rounded-full" :class="badgeDotClass(getRequestStageColor(req))" />
								<span class="shrink-0">{{ getRequestStageLabel(req) }}</span>
								<span v-if="showMessageStats(req)" class="truncate">· {{ compactStatsLabel(req) }}</span>
								<span
									v-if="hasUnreadMessages(req)"
									class="ml-auto shrink-0 rounded-full bg-orange-700 px-1.5 text-[11px] leading-[18px] font-bold text-white"
								>{{ unreadLabel(req) }}</span>
							</span>
						</button>
						<UDropdownMenu :items="mobileCardMenu(req)">
							<UButton
								color="neutral"
								variant="ghost"
								icon="i-lucide-ellipsis-vertical"
								size="md"
								class="mr-1 shrink-0 text-dimmed"
								aria-label="Действия с запросом"
								:loading="closingId === req.id || repeatingId === req.id"
								@click.stop
							/>
						</UDropdownMenu>
					</li>
				</ul>

				<!-- computers: a table like a mail folder; each row is a link, so it
				     opens in a new tab with Ctrl/middle click -->
				<p v-if="!visibleItems.length" class="hidden py-10 text-center text-sm text-muted md:block">
					По этим фильтрам запросов нет.
				</p>
				<div v-else class="hidden overflow-hidden rounded-xl border border-default md:block">
					<div class="grid grid-cols-[minmax(0,1fr)_8.5rem_11rem_6.5rem_7rem] items-center gap-3 border-b border-default bg-elevated/40 px-4 py-2 text-xs font-semibold text-muted">
						<span>Запрос</span>
						<span>Статус</span>
						<span>Письма</span>
						<span class="text-right">Дата</span>
						<span />
					</div>
					<div
						v-for="req in visibleItems"
						:key="req.id"
						class="group relative grid grid-cols-[minmax(0,1fr)_8.5rem_11rem_6.5rem_7rem] items-center gap-3 border-b border-default/60 px-4 py-2.5 last:border-b-0 hover:bg-elevated/50"
					>
						<NuxtLink :to="requestLink(req)" class="min-w-0 after:absolute after:inset-0" :aria-label="req.query">
							<span class="flex items-center gap-2">
								<span
									class="truncate text-sm"
									:class="hasUnreadMessages(req) ? 'font-semibold text-highlighted' : 'font-medium text-default'"
								>{{ req.query }}</span>
								<span
									v-if="hasUnreadMessages(req)"
									class="shrink-0 rounded-full bg-orange-700 px-1.5 text-[11px] leading-[18px] font-bold text-white"
								>{{ unreadLabel(req) }}</span>
							</span>
							<span v-if="req.last_reply_from" class="mt-0.5 block truncate text-xs text-muted">
								<span :class="hasUnreadMessages(req) ? 'font-semibold text-highlighted' : 'font-medium text-default'">{{ replySender(req.last_reply_from) }}:</span>
								{{ req.last_reply_preview }}
							</span>
							<span v-else class="mt-0.5 block truncate text-xs text-muted">{{ titleCaseWords(req.delivery_region) }}</span>
						</NuxtLink>
						<span class="relative z-10 flex items-center text-xs text-muted">
							<RequestsRequestStageMenu :request="req" @updated="(r) => onStageUpdated(r)">
								<template #default="{ label, color }">
									<span class="size-1.5 shrink-0 rounded-full" :class="badgeDotClass(color)" />
									<span class="ml-1.5">{{ label }}</span>
								</template>
							</RequestsRequestStageMenu>
						</span>
						<span class="truncate text-xs text-muted tabular-nums">{{ showMessageStats(req) ? compactStatsLabel(req) : '' }}</span>
						<span class="text-right text-xs text-muted tabular-nums">{{ formatShortDate(req.last_reply_at || req.created_at) }}</span>
						<span class="relative z-10 flex justify-end">
							<template v-if="req.status !== RequestStatus.CLOSED">
								<UButton
									:color="confirmCloseId === req.id ? 'warning' : 'neutral'"
									variant="ghost"
									size="xs"
									:leading-icon="confirmCloseId === req.id ? 'i-lucide-check' : 'i-lucide-lock'"
									:label="confirmCloseId === req.id ? 'Подтвердить' : 'Завершить'"
									:loading="closingId === req.id"
									class="opacity-0 group-hover:opacity-100 focus-visible:opacity-100"
									:class="confirmCloseId === req.id ? 'opacity-100' : ''"
									@click.stop="handleCloseClick(req.id)"
								/>
								<UButton
									v-if="confirmCloseId === req.id"
									color="neutral"
									variant="ghost"
									size="xs"
									icon="i-lucide-x"
									aria-label="Отмена"
									@click.stop="confirmCloseId = null"
								/>
							</template>
						</span>
					</div>
				</div>

				<!-- pages of 50 on phones and computers -->
				<div v-if="total > PAGE_SIZE" class="mt-4 flex flex-col items-center gap-2">
					<UPagination
						v-model:page="page"
						:total="total"
						:items-per-page="PAGE_SIZE"
						:sibling-count="1"
						show-edges
						size="sm"
					/>
					<p class="text-xs text-muted tabular-nums">
						Показаны {{ (page - 1) * PAGE_SIZE + 1 }}–{{ Math.min(page * PAGE_SIZE, total) }} из {{ total }}
					</p>
				</div>

				<p v-if="quota" class="py-4 text-center text-xs text-muted md:hidden">
					{{ quota }}
					<NuxtLink :to="subscriptionPath" class="ml-1 font-semibold text-primary">Тарифы</NuxtLink>
				</p>
			</template>

			<div v-else class="text-center py-16">
				<UIcon name="i-lucide-inbox" class="w-12 h-12 mx-auto mb-3 text-muted opacity-40" />
				<p class="text-muted">{{ emptyMessage }}</p>
				<p v-if="!search" class="text-xs text-muted mt-1">
					<UButton to="/requests" variant="outline" size="sm" class="mt-2">Создать первый запрос</UButton>
				</p>
			</div>
		</div>
	</UContainer>
</template>

<script lang="ts" setup>
import type { RequestHistoryPageResponse, RequestResponse } from '#shared/types'
import {
	badgeDotClass,
	getRequestStageColor,
	getRequestStageLabel,
	RequestHistoryGroup,
	RequestStatus,
} from '#shared/types'
import { getApiErrorDetail } from '#shared/utils/apiError'
import { titleCaseWords } from '#shared/utils/textFormat'
import {
	DEFAULT_REQUEST_FILTER,
	isFilterChanged,
	quotaLine,
	replySender,
	REQUEST_SHOW_OPTIONS,
	REQUEST_SORT_OPTIONS,
	type RequestListFilter,
} from '#shared/utils/requestListFilter'
import { subscriptionPlansPath } from '#shared/utils/subscriptionDisplay'

const { post, get } = useApi()
const { user, ensureLoaded: ensureUserLoaded } = useCurrentUser()
onMounted(() => { void ensureUserLoaded() })

// phone filter sheet: narrowing the page (active and closed requests go in one list)
const filterOpen = ref(false)
const listFilter = reactive<RequestListFilter>({ ...DEFAULT_REQUEST_FILTER })
const filterActive = computed(() => isFilterChanged(listFilter))
const filterLabel = computed(() => {
	const parts: string[] = []
	if (listFilter.show !== 'all') parts.push(REQUEST_SHOW_OPTIONS.find((o) => o.value === listFilter.show)!.label)
	if (listFilter.sort !== DEFAULT_REQUEST_FILTER.sort) parts.push(REQUEST_SORT_OPTIONS.find((o) => o.value === listFilter.sort)!.label)
	return parts.join(' · ')
})
// the server filters, sorts and cuts the page
const visibleItems = computed(() => items.value)
const currentSortLabel = computed(() => REQUEST_SORT_OPTIONS.find((o) => o.value === listFilter.sort)?.label ?? 'Сортировка')
const sortMenu = computed(() => [REQUEST_SORT_OPTIONS.map((o) => ({
	label: o.label,
	icon: o.icon,
	type: 'checkbox' as const,
	checked: listFilter.sort === o.value,
	onSelect: () => { listFilter.sort = o.value },
}))])
const quota = computed(() => quotaLine(user.value?.subscription))
const subscriptionPath = computed(() => subscriptionPlansPath())

function resetFilter() {
	Object.assign(listFilter, DEFAULT_REQUEST_FILTER)
}

function showMessageStats(req: RequestResponse): boolean {
	return (
		req.status === RequestStatus.QUEUED
		|| req.status === RequestStatus.COMPLETED
		|| req.status === RequestStatus.CLOSED
		|| (req.supplier_messages_incoming ?? 0) > 0
	)
}

function unreadLabel(req: RequestResponse): string {
	const n = req.supplier_messages_unread ?? 0
	return `${n} ${pluralRu(n, 'новый', 'новых', 'новых')}`
}

function pluralRu(n: number, one: string, few: string, many: string): string {
	const m10 = n % 10
	const m100 = n % 100
	if (m10 === 1 && m100 !== 11) return one
	if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return few
	return many
}

function mobileCardMenu(req: RequestResponse) {
	const sent = (req.supplier_messages_sent ?? 0) > 0
		|| req.status === RequestStatus.QUEUED
		|| req.status === RequestStatus.COMPLETED
		|| req.status === RequestStatus.CLOSED
	const open = [{
		label: 'Открыть',
		icon: 'i-lucide-arrow-right',
		onSelect: () => openRequest(req),
	}, ...(requestLink(req) !== `/requests/${req.id}`
		// the found companies after the letters went out: here, not on «назад»
		// from the answers (owner 2026-12-03)
		? [{ label: 'Результаты поиска', icon: 'i-lucide-users', onSelect: () => { void navigateTo(`/requests/${req.id}`) } }]
		: []), ...(sent
		? [{ label: 'Повторить запрос', icon: 'i-lucide-copy', onSelect: () => { void repeatRequest(req) } }]
		: [])]
	if (req.status === RequestStatus.CLOSED) return [open]
	return [open, [
		{
			label: 'Завершить запрос',
			icon: 'i-lucide-lock',
			color: 'warning' as const,
			onSelect: () => closeRequest(req.id),
		},
	]]
}

function hasUnreadMessages(req: RequestResponse): boolean {
	return (req.supplier_messages_unread ?? 0) > 0
}

/** Where a request opens: its answers once letters went out, else the supplier list. */
function requestLink(req: RequestResponse): string {
	const sent = req.status === RequestStatus.QUEUED
		|| req.status === RequestStatus.COMPLETED
		|| req.status === RequestStatus.CLOSED
	return sent ? `/requests/${req.id}/responses` : `/requests/${req.id}`
}

function openRequest(req: RequestResponse) {
	navigateTo(requestLink(req))
}

const PAGE_SIZE = 50
const SEARCH_DEBOUNCE_MS = 300

const items = ref<RequestResponse[]>([])
const loadingHistory = ref(true)
const page = ref(1)
const total = ref(0)
const search = ref('')
const searchQuery = ref('')
const confirmCloseId = ref<string | null>(null)
const closingId = ref<string | null>(null)
let fetchGeneration = 0

// always with the year: «02.12.2026»
function formatShortDate(value: string): string {
	const d = new Date(value)
	if (Number.isNaN(d.getTime())) return ''
	const dd = String(d.getDate()).padStart(2, '0')
	const mm = String(d.getMonth() + 1).padStart(2, '0')
	return `${dd}.${mm}.${d.getFullYear()}`
}

// phones: "писем 3 · ответили 2" in one short line
function compactStatsLabel(req: RequestResponse): string {
	const sent = req.supplier_messages_sent ?? 0
	const answered = req.supplier_messages_incoming_suppliers ?? 0
	return answered > 0 ? `писем ${sent} · ответили ${answered}` : `писем ${sent} · ответов нет`
}

const emptyMessage = computed(() => {
	if (searchQuery.value.trim()) return 'Ничего не найдено'
	return 'Запросов пока нет'
})

async function fetchPage(nextPage: number) {
	fetchGeneration += 1
	loadingHistory.value = true
	const generation = fetchGeneration
	try {
		const q = searchQuery.value.trim()
		const res = await get<RequestHistoryPageResponse>('/requests/history', {
			params: {
				group: RequestHistoryGroup.ALL,
				page: nextPage,
				size: PAGE_SIZE,
				sort: listFilter.sort,
				show: listFilter.show,
				...(q ? { q } : {}),
			},
		})
		if (generation !== fetchGeneration) return
		items.value = res.items
		total.value = res.total ?? res.items.length
		page.value = res.page
		// a page past the end (after a filter or a close): the last one
		if (!res.items.length && nextPage > 1 && total.value > 0) {
			void fetchPage(Math.ceil(total.value / PAGE_SIZE))
		}
	} catch {
		if (generation !== fetchGeneration) return
		items.value = []
		total.value = 0
	} finally {
		if (generation === fetchGeneration) loadingHistory.value = false
	}
}

onMounted(() => {
	void fetchPage(1)
})

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(search, (value) => {
	if (searchTimer) clearTimeout(searchTimer)
	searchTimer = setTimeout(() => {
		searchQuery.value = value
	}, SEARCH_DEBOUNCE_MS)
})

watch(searchQuery, () => {
	void fetchPage(1)
})

// another filter or sort: from the first page
watch(() => [listFilter.show, listFilter.sort], () => {
	void fetchPage(1)
})

// page buttons: load that page and go to the top of the list
watch(page, (p, old) => {
	if (loadingHistory.value || p === old) return
	void fetchPage(p)
	if (import.meta.client) window.scrollTo({ top: 0, behavior: 'smooth' })
})

onMounted(() => {
	const dismissConfirm = () => { confirmCloseId.value = null }
	document.addEventListener('click', dismissConfirm)
	onUnmounted(() => document.removeEventListener('click', dismissConfirm))
})

async function handleCloseClick(id: string) {
	if (confirmCloseId.value !== id) {
		confirmCloseId.value = id
		return
	}
	await closeRequest(id)
}

// the stage menu in a row: put the new status in place
function onStageUpdated(updated: RequestResponse) {
	items.value = items.value.map((r) => (r.id === updated.id ? { ...r, ...updated } : r))
}

// «Повторить запрос»: a new request with the old letter and suppliers;
// it opens on the supplier list, nothing is sent until «Отправить запрос»
const repeatingId = ref<string | null>(null)
const toast = useToast()
async function repeatRequest(req: RequestResponse) {
	if (repeatingId.value) return
	repeatingId.value = req.id
	try {
		const created = await post<RequestResponse>(`/requests/${req.id}/repeat`)
		toast.add({
			title: 'Запрос скопирован',
			description: 'Проверьте поставщиков и письмо, затем нажмите «Отправить запрос»',
			color: 'success',
			icon: 'i-lucide-copy',
		})
		await navigateTo(`/requests/${created.id}`)
	} catch (e: unknown) {
		toast.add({ title: getApiErrorDetail(e) ?? 'Не удалось повторить запрос', color: 'error' })
	} finally {
		repeatingId.value = null
	}
}

async function closeRequest(id: string) {
	closingId.value = id
	confirmCloseId.value = null
	try {
		await post(`/requests/${id}/close`)
		// one list now: the request stays, marked closed
		items.value = items.value.map((r) => (r.id === id ? { ...r, status: RequestStatus.CLOSED } : r))
	} catch {
		// ignore close error
	} finally {
		closingId.value = null
	}
}

</script>

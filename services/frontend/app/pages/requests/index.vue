<template>
	<UContainer class="py-8 lg:py-12">
		<div class="max-w-3xl mx-auto">

			<div class="mb-12">
				<div class="text-center mb-6">
					<h1 class="text-3xl font-bold text-highlighted mb-2">Поиск поставщиков</h1>
					<p class="text-muted text-sm">Найдите подходящих поставщиков. Поиск может занять до нескольких
						минут.</p>
				</div>

				<div class="flex justify-end mb-4 gap-2">
					<UButton
						v-if="canImportFromBookmarks"
						size="lg"
						variant="outline"
						color="neutral"
						leading-icon="i-lucide-database"
						@click="importOpen = true"
					>
						Из базы
					</UButton>
					<!-- phones and tablets have «Запросы» in the bottom bar (owner 2026-12-03) -->
					<UButton
						to="/requests/history" size="lg" variant="outline" color="neutral"
						leading-icon="i-lucide-history" class="max-lg:hidden">
						История запросов
					</UButton>
				</div>

				<UCard class="shadow-sm mb-4">
					<UForm :schema="schema" :state="form" class="space-y-5" @submit="handleSearch">
						<UAlert
							v-if="module1BlockReason"
							color="warning"
							variant="soft"
							icon="i-lucide-triangle-alert"
							class="mb-1"
						>
							<template #description>
								<div class="space-y-2">
									<p>{{ module1BlockReason }}</p>
									<NuxtLink
										:to="subscriptionPlansPath()"
										class="text-sm font-medium text-primary hover:underline underline-offset-2"
									>
										{{ t('subscription.upgradeCta') }}
									</NuxtLink>
								</div>
							</template>
						</UAlert>

						<!-- how to write a query, on examples; a click fills the field.
						     Only the first HINT_VIEWS visits to this screen (owner 2026-12-03) -->
						<div v-if="showFirstHint && !spotlight" class="rounded-xl bg-primary/5 p-3 ring-1 ring-primary/20">
							<p class="text-sm font-semibold text-highlighted">Напишите, что хотите купить</p>
							<p class="mt-0.5 text-sm text-muted">Так, как товар называют продавцы. Чем точнее, тем меньше лишних компаний.</p>
							<ul class="mt-2 space-y-1 text-sm">
								<li v-for="ex in QUERY_EXAMPLES" :key="ex.good" class="flex flex-wrap items-center gap-x-2">
									<UIcon name="i-lucide-check" class="size-4 text-success" />
									<button type="button" class="font-medium text-primary hover:underline" @click="useExample(ex.good)">{{ ex.good }}</button>
									<span class="text-muted">а не «{{ ex.bad }}»</span>
								</li>
							</ul>
						</div>

						<!-- a new user's very first visit: the field is lit up like a step of
						     the tour, the rest of the screen dimmed (owner 2026-12-03) -->
						<div
							:class="spotlight ? 'relative z-[81] -m-2 rounded-xl bg-default p-2 ring-4 ring-sky-400' : ''"
						>
						<UFormField label="Что ищете?" name="query" required>
							<UInput
								v-model="form.query"
								placeholder="Промышленные насосы, картонные коробки..."
								icon="i-lucide-search"
								size="lg"
								class="w-full"
								:disabled="!canStartSearch"
							>
								<template #trailing>
									<SearchQueryRulesHint />
								</template>
							</UInput>
						</UFormField>
						<div v-if="spotlight" class="mt-3 space-y-2">
							<p class="text-xs font-semibold text-primary">Обучение</p>
							<p class="text-lg font-bold leading-snug text-highlighted">Напишите, что хотите купить</p>
							<p class="text-sm text-muted">Так, как товар называют продавцы. Например:</p>
							<ul class="space-y-1 text-sm">
								<li v-for="ex in QUERY_EXAMPLES" :key="ex.good" class="flex flex-wrap items-center gap-x-2">
									<UIcon name="i-lucide-check" class="size-4 text-success" />
									<button type="button" class="font-medium text-primary hover:underline" @click="useExample(ex.good)">{{ ex.good }}</button>
									<span class="text-muted">а не «{{ ex.bad }}»</span>
								</li>
							</ul>
							<UButton size="lg" block label="Понятно" @click="spotlight = false" />
						</div>
						</div>
						<div v-if="spotlight" class="fixed inset-0 z-[80] bg-slate-900/55" aria-hidden="true" @click="spotlight = false" />

						<UFormField label="Регион поиска" name="delivery_region" required>
							<UInput
								v-model="form.delivery_region" icon="i-lucide-map-pin"
								size="lg" class="w-full" :disabled="!canStartSearch" />
						</UFormField>

						<UButton
							type="submit" block size="lg" leading-icon="i-lucide-search"
							:disabled="loading || !canStartSearch">
							Найти поставщиков
						</UButton>

						<SubscriptionErrorAlert
							v-if="searchError" :error="searchError"
							fallback="Не удалось запустить поиск. Попробуйте ещё раз." />
					</UForm>
				</UCard>
			</div>

			<ImportFromBookmarksModal v-model:open="importOpen" />

		</div>
	</UContainer>
</template>

<script lang="ts" setup>
import type { RequestResponse } from '#shared/types'
import { z } from 'zod'
import { titleCaseWords } from '#shared/utils/textFormat'
import {
	canStartModule1Work,
	module1WorkBlockMessage,
} from '#shared/utils/subscriptionAccess'
import { subscriptionPlansPath } from '#shared/utils/subscriptionDisplay'
import { t } from '~/constants/translations'
import SearchQueryRulesHint from '~/components/requests/SearchQueryRulesHint.vue'
import ImportFromBookmarksModal from '~/components/ImportFromBookmarksModal.vue'

const { post } = useApi()
const { user, loaded, ensureLoaded } = useCurrentUser()

const schema = z.object({
	query: z.string().min(3, 'Минимум 3 символа').max(500, 'Максимум 500 символов'),
	delivery_region: z.string().min(2, 'Укажите регион').max(100),
})

const form = reactive({
	query: '',
	delivery_region: t('requests.defaultDeliveryRegion'),
})
const loading = ref(false)
const searchError = ref<unknown | null>(null)
const importOpen = ref(false)

onMounted(() => ensureLoaded())

const QUERY_EXAMPLES = [
	{ good: 'гофрокоробки трёхслойные', bad: 'упаковка' },
	{ good: 'насос кулачковый пищевой', bad: 'оборудование для цеха' },
	{ good: 'кварцевые трубки', bad: 'стекло' },
]
// the examples are shown on the first HINT_VIEWS visits to this screen
// (this device); a user who has never searched first gets the lit-up field
const HINT_KEY = 'to:first-search-hint-done'
const VIEWS_KEY = 'to:search-hint-views'
const HINT_VIEWS = 3
const showFirstHint = ref(false)
const spotlight = ref(false)
onMounted(() => {
	try {
		const views = Number(localStorage.getItem(VIEWS_KEY) || '0') + 1
		localStorage.setItem(VIEWS_KEY, String(views))
		showFirstHint.value = views <= HINT_VIEWS
		spotlight.value = views === 1 && localStorage.getItem(HINT_KEY) !== '1'
	} catch {
		showFirstHint.value = false
	}
})
function useExample(text: string) {
	form.query = text
	spotlight.value = false
}

const canStartSearch = computed(() =>
	canStartModule1Work(user.value?.subscription),
)

const canImportFromBookmarks = computed(() =>
	// every plan, the test one too (owner 2026-12-03)
	canStartSearch.value,
)

const module1BlockReason = computed(() =>
	loaded.value ? module1WorkBlockMessage(user.value?.subscription) : null,
)

async function handleSearch() {
	spotlight.value = false
	try { localStorage.setItem(HINT_KEY, '1') } catch { /* private mode */ }
	if (loading.value || !canStartSearch.value) return
	searchError.value = null
	loading.value = true
	try {
		const created = await post<RequestResponse>('/requests/', {
			query: form.query.trim(),
			delivery_region: titleCaseWords(form.delivery_region),
		})
		await post(`/requests/${created.id}/search`)
		await navigateTo(`/requests/${created.id}`)
	} catch (e: unknown) {
		searchError.value = e
	} finally {
		loading.value = false
	}
}
</script>

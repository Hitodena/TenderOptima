<template>
	<UContainer class="pb-28 md:py-8 lg:py-12">
		<div class="max-w-3xl mx-auto">
			<AppMobileBar
				v-model:search="search"
				:title="t('bases.title')"
				searchable
				:search-placeholder="t('bases.searchPlaceholder')"
			>
				<template #actions>
					<UButton
						color="neutral"
						variant="ghost"
						size="lg"
						icon="i-lucide-plus"
						class="shrink-0"
						:aria-label="t('bases.newBase')"
						@click="createOpen = true"
					/>
				</template>
			</AppMobileBar>

			<div class="mb-6 hidden items-center justify-between gap-3 md:flex">
				<div>
					<h1 class="text-2xl font-bold text-highlighted sm:text-3xl">{{ t('bases.title') }}</h1>
					<p class="mt-1 text-sm text-muted">{{ t('bases.subtitle') }}</p>
				</div>
				<div class="flex items-center gap-3">
					<UInput
						v-model="search"
						:placeholder="t('bases.searchPlaceholder')"
						icon="i-lucide-search"
						class="w-56"
						type="search"
					/>
					<UButton icon="i-lucide-plus" @click="createOpen = true">{{ t('bases.newBase') }}</UButton>
				</div>
			</div>

			<div v-if="loading" class="space-y-2">
				<USkeleton v-for="i in 4" :key="i" class="h-16 w-full rounded-xl" />
			</div>

			<template v-else>
				<div v-if="!lists.length" class="flex flex-col items-center gap-3 py-14 text-center">
					<UIcon name="i-lucide-star" class="size-10 text-muted" />
					<p class="font-semibold">{{ t('bases.emptyTitle') }}</p>
					<p class="max-w-sm text-sm text-muted">{{ t('bases.emptyBody') }}</p>
					<UButton icon="i-lucide-plus" @click="createOpen = true">{{ t('bases.newBase') }}</UButton>
				</div>

				<section v-for="group in groups" :key="group.key" class="mb-5">
					<p class="px-1 pb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">{{ group.label }}</p>
					<ul class="-mx-4 divide-y divide-default/70 border-y border-default/70 md:mx-0 md:rounded-xl md:border">
						<li v-for="list in group.lists" :key="list.id">
							<button
								type="button"
								class="flex w-full items-center gap-3 px-4 py-3 text-left"
								:aria-expanded="openId === list.id"
								@click="openId = openId === list.id ? null : list.id"
							>
								<span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-elevated">
									<UIcon :name="list.is_global ? 'i-lucide-users' : 'i-lucide-star'" class="size-5 text-muted" />
								</span>
								<span class="min-w-0 flex-1">
									<span class="block truncate font-semibold">{{ list.title }}</span>
									<span class="block truncate text-xs text-muted">
										{{ list.items.length }} {{ pluralizeSuppliersShort(list.items.length) }}<template v-if="list.items.length"> · {{ list.items.slice(0, 2).map(itemTitle).join(', ') }}</template>
									</span>
								</span>
								<UIcon
									name="i-lucide-chevron-down"
									class="size-4 shrink-0 text-dimmed transition-transform"
									:class="openId === list.id ? 'rotate-180' : ''"
								/>
							</button>

							<div v-if="openId === list.id" class="border-t border-default/60 bg-elevated/30">
								<p v-if="list.is_global" class="px-4 pt-2 text-xs text-muted">{{ t('bases.sharedHint') }}</p>
								<ul class="divide-y divide-default/50">
									<li v-for="item in filteredItems(list)" :key="item.id" class="px-4 py-2.5">
										<p class="flex min-w-0 items-baseline gap-2">
											<span class="shrink-0 text-[15px] font-semibold">{{ itemTitle(item) }}</span>
											<span class="min-w-0 flex-1 truncate text-right text-xs text-muted">{{ item.email }}</span>
										</p>
										<p v-if="itemText(item)" class="mt-0.5 text-[13px] leading-snug text-muted line-clamp-2">{{ itemText(item) }}</p>
										<p v-if="item.phone" class="text-xs text-muted">{{ item.phone }}</p>
									</li>
									<li v-if="!filteredItems(list).length" class="px-4 py-4 text-sm text-muted">
										{{ search ? t('bases.nothingFound') : t('bases.emptyList') }}
									</li>
								</ul>
								<div class="flex gap-2 px-4 py-3">
									<UButton
										v-if="!list.is_global"
										color="neutral"
										variant="soft"
										size="lg"
										icon="i-lucide-user-plus"
										class="flex-1 justify-center"
										@click="openAdd(list.id)"
									>{{ t('bases.addSupplier') }}</UButton>
									<UButton
										size="lg"
										icon="i-lucide-send"
										class="flex-1 justify-center"
										:disabled="!list.items.length"
										@click="openRequest(list.id)"
									>{{ t('bases.requestFromBase') }}</UButton>
								</div>
							</div>
						</li>
					</ul>
				</section>
			</template>
		</div>

		<UModal v-model:open="createOpen" :title="t('bases.newBase')" :ui="{ content: 'max-w-md' }">
			<template #body>
				<form class="space-y-4" @submit.prevent="createList">
					<UFormField :label="t('bases.nameLabel')">
						<UInput
							id="base-title"
							v-model="newTitle"
							:placeholder="t('bases.namePlaceholder')"
							size="lg"
							class="w-full"
							maxlength="255"
							autofocus
						/>
					</UFormField>
					<div class="flex justify-end gap-2">
						<UButton color="neutral" variant="ghost" type="button" @click="createOpen = false">Отмена</UButton>
						<UButton type="submit" :loading="creating" :disabled="newTitle.trim().length < 2">{{ t('bases.create') }}</UButton>
					</div>
				</form>
			</template>
		</UModal>

		<AddSupplierModal
			v-model:open="addOpen"
			:bookmark-list-id="addListId"
			@added="fetchLists"
		/>
		<ImportFromBookmarksModal v-model:open="requestOpen" :list-id="requestListId" />
	</UContainer>
</template>

<script lang="ts" setup>
import type { SupplierBookmarkItem, SupplierBookmarkList } from '#shared/types'
import { formatDomainLabel } from '#shared/utils/url'
import { getApiErrorDetail } from '#shared/utils/apiError'
import { t } from '~/constants/translations'

definePageMeta({ layout: 'default' })
useHead({ title: 'Базы поставщиков — TenderOptima' })

const { get, post } = useApi()
const toast = useToast()

const lists = ref<SupplierBookmarkList[]>([])
const loading = ref(true)
const search = ref('')
const openId = ref<string | null>(null)

const createOpen = ref(false)
const newTitle = ref('')
const creating = ref(false)

const addOpen = ref(false)
const addListId = ref<string | null>(null)
const requestOpen = ref(false)
const requestListId = ref<string | null>(null)

const groups = computed(() => {
	const visible = lists.value.filter((l) => !search.value.trim() || filteredItems(l).length || matches(l.title))
	return [
		{ key: 'own', label: t('bases.own'), lists: visible.filter((l) => !l.is_global) },
		{ key: 'shared', label: t('bases.shared'), lists: visible.filter((l) => l.is_global) },
	].filter((g) => g.lists.length)
})

function matches(text: string | null | undefined): boolean {
	const q = search.value.trim().toLowerCase()
	return !q || (text ?? '').toLowerCase().includes(q)
}

function filteredItems(list: SupplierBookmarkList): SupplierBookmarkItem[] {
	if (!search.value.trim() || matches(list.title)) return list.items
	return list.items.filter((i) => matches(i.company_name) || matches(i.email) || matches(i.domain))
}

function itemTitle(item: SupplierBookmarkItem): string {
	return item.domain ? formatDomainLabel(item.domain) : item.company_name
}

/** Company name (when the title is the domain) and the buyer's note. */
function itemText(item: SupplierBookmarkItem): string {
	const parts: string[] = []
	if (item.domain && item.company_name && item.company_name !== itemTitle(item)) parts.push(item.company_name)
	if (item.notes?.trim()) parts.push(item.notes.trim())
	return parts.join(' · ')
}

function pluralizeSuppliersShort(n: number): string {
	const m10 = n % 10
	const m100 = n % 100
	if (m10 === 1 && m100 !== 11) return 'поставщик'
	if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return 'поставщика'
	return 'поставщиков'
}

async function fetchLists() {
	try {
		lists.value = await get<SupplierBookmarkList[]>('/supplier-bookmarks')
	} catch {
		toast.add({ title: t('bases.loadError'), color: 'error' })
	} finally {
		loading.value = false
	}
}

async function createList() {
	const title = newTitle.value.trim()
	if (title.length < 2) return
	creating.value = true
	try {
		const created = await post<SupplierBookmarkList>('/supplier-bookmarks', { title, is_global: false })
		lists.value = [created, ...lists.value]
		openId.value = created.id
		createOpen.value = false
		newTitle.value = ''
	} catch (e: unknown) {
		toast.add({ title: getApiErrorDetail(e) ?? t('bases.createError'), color: 'error' })
	} finally {
		creating.value = false
	}
}

function openAdd(listId: string) {
	addListId.value = listId
	addOpen.value = true
}

function openRequest(listId: string) {
	requestListId.value = listId
	requestOpen.value = true
}

onMounted(fetchLists)
</script>

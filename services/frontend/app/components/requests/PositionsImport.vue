<template>
	<div>
		<UButton
			type="button"
			size="sm"
			variant="outline"
			color="neutral"
			leading-icon="i-lucide-file-spreadsheet"
			:loading="loading"
			@click="input?.click()"
		>
			Позиции из Excel
		</UButton>
		<input
			ref="input"
			type="file"
			class="hidden"
			accept=".xlsx,.csv"
			@change="onFile"
		>

		<!-- the buyer checks every row before it goes into the letter -->
		<div v-if="rows.length" class="mt-3 space-y-3 rounded-xl border border-default p-3">
			<div class="flex items-start justify-between gap-2">
				<div>
					<p class="text-sm font-semibold text-highlighted">Проверьте позиции · {{ fileName }}</p>
					<p class="text-xs text-muted">
						Отмечено {{ picked.length }} из {{ rows.length }}. Название — как увидит поставщик; в сравнении строка называется по первым словам.
					</p>
				</div>
				<UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-x" aria-label="Закрыть" @click="reset" />
			</div>

			<ul v-if="warnings.length" class="space-y-0.5 text-xs text-warning">
				<li v-for="w in warnings" :key="w">• {{ w }}</li>
			</ul>

			<div class="max-h-72 overflow-y-auto rounded-lg border border-default">
				<table class="w-full text-sm">
					<thead class="sticky top-0 bg-elevated text-xs text-muted">
						<tr>
							<th class="w-8 px-2 py-1.5" />
							<th class="px-2 py-1.5 text-left font-medium">Наименование</th>
							<th class="w-24 px-2 py-1.5 text-left font-medium">Кол-во</th>
							<th class="w-20 px-2 py-1.5 text-left font-medium">Ед.</th>
						</tr>
					</thead>
					<tbody>
						<tr v-for="(r, idx) in rows" :key="r.row" class="border-t border-default/60 align-top">
							<td class="px-2 py-1.5">
								<UCheckbox v-model="r.picked" :aria-label="`Взять строку ${r.row}`" />
							</td>
							<td class="px-2 py-1.5">
								<UInput v-model="r.name" size="xs" class="w-full" :color="duplicateOf(idx) !== null ? 'error' : undefined" />
								<p v-if="r.details" class="mt-0.5 line-clamp-2 text-xs text-muted">{{ r.details }}</p>
								<p v-if="duplicateOf(idx) !== null" class="mt-0.5 text-xs text-error">
									Начинается так же, как строка {{ twinRow(idx) }} — в сравнении сольются. Измените начало.
								</p>
							</td>
							<td class="px-2 py-1.5">
								<UInput v-model="r.quantityText" size="xs" class="w-full" :color="r.picked && !r.quantityText.trim() ? 'warning' : undefined" />
							</td>
							<td class="px-2 py-1.5">
								<UInput v-model="r.unit" size="xs" class="w-full" />
							</td>
						</tr>
					</tbody>
				</table>
			</div>

			<div v-if="picked.length > maxPositions" class="rounded-lg bg-warning/10 p-3 text-sm">
				<p class="font-medium text-highlighted">
					Отмечено {{ picked.length }} позиций, а сравнение по каждой позиции — до {{ maxPositions }}.
				</p>
				<p class="mt-1 text-muted">
					Можно оставить {{ maxPositions }} главных позиций или приложить файл к письму: поставщики заполнят цены в нём,
					а сравнивать будем по общей стоимости.
				</p>
			</div>

			<div class="flex flex-wrap justify-end gap-2">
				<UButton
					v-if="picked.length > maxPositions && file"
					size="sm"
					variant="outline"
					color="neutral"
					leading-icon="i-lucide-paperclip"
					@click="applyAsFile"
				>
					Приложить файл, сравнивать по общей стоимости
				</UButton>
				<UButton
					size="sm"
					leading-icon="i-lucide-check"
					:disabled="!picked.length || picked.length > maxPositions || hasDuplicates"
					@click="applyPositions"
				>
					Вставить {{ picked.length }} {{ picked.length === 1 ? 'позицию' : 'позиций' }}
				</UButton>
			</div>
		</div>
	</div>
</template>

<script lang="ts" setup>
import { getApiErrorDetail } from '#shared/utils/apiError'
import { positionTitleKey } from '#shared/utils/positionTitle'

defineProps<{ maxPositions: number }>()
const emit = defineEmits<{
	/** each text: the name on the first line, then quantity and details */
	positions: [texts: string[]]
	/** too many positions: the file goes with the letter, one description */
	file: [file: File, description: string]
}>()

type ImportedRow = {
	row: number
	name: string
	quantity: number | null
	unit: string | null
	details: string | null
}
type EditableRow = { row: number; name: string; quantityText: string; unit: string; details: string | null; picked: boolean }

const { post } = useApi()
const toast = useToast()
const input = ref<HTMLInputElement | null>(null)
const loading = ref(false)
const rows = ref<EditableRow[]>([])
const warnings = ref<string[]>([])
const file = ref<File | null>(null)
const fileName = computed(() => file.value?.name ?? '')
const picked = computed(() => rows.value.filter((r) => r.picked))

function formatQty(q: number | null): string {
	return q == null ? '' : String(q).replace('.', ',')
}

/** Index of an earlier picked row whose comparison title is the same. */
function duplicateOf(idx: number): number | null {
	const r = rows.value[idx]
	if (!r?.picked || !r.name.trim()) return null
	const key = positionTitleKey(r.name)
	for (let i = 0; i < idx; i++) {
		const other = rows.value[i]
		if (other?.picked && positionTitleKey(other.name) === key) return i
	}
	return null
}
function twinRow(idx: number): number | string {
	const twin = duplicateOf(idx)
	return twin === null ? '' : (rows.value[twin]?.row ?? '')
}
const hasDuplicates = computed(() => rows.value.some((_, idx) => duplicateOf(idx) !== null))

function reset() {
	rows.value = []
	warnings.value = []
	file.value = null
	if (input.value) input.value.value = ''
}

async function onFile(event: Event) {
	const chosen = (event.target as HTMLInputElement).files?.[0]
	if (!chosen) return
	loading.value = true
	try {
		const form = new FormData()
		form.append('file', chosen)
		const res = await post<{ sheet: string; positions: ImportedRow[]; warnings: string[] }>(
			'/requests/positions/import',
			form,
		)
		file.value = chosen
		warnings.value = res.warnings
		rows.value = res.positions.map((p) => ({
			row: p.row,
			name: p.name,
			quantityText: formatQty(p.quantity),
			unit: p.unit ?? '',
			details: p.details,
			// all picked: over the limit the buyer decides what to keep
			picked: true,
		}))
	} catch (e: unknown) {
		toast.add({ title: getApiErrorDetail(e) ?? 'Не удалось прочитать файл', color: 'error' })
		reset()
	} finally {
		loading.value = false
	}
}

function positionText(r: EditableRow): string {
	const qty = r.quantityText.trim()
	const lines = [r.name.trim()]
	if (qty) lines.push(`Количество: ${qty}${r.unit.trim() ? ` ${r.unit.trim()}` : ''}`)
	if (r.details?.trim()) lines.push(r.details.trim())
	return lines.join('\n')
}

function applyPositions() {
	emit('positions', picked.value.map(positionText))
	reset()
}

function applyAsFile() {
	if (!file.value) return
	const n = picked.value.length
	emit(
		'file',
		file.value,
		`Перечень позиций (${n}) — в приложенном файле «${file.value.name}». `
		+ 'Просим указать цену за единицу по каждой позиции в этом файле и общую стоимость поставки без НДС и с НДС.',
	)
	reset()
}
</script>

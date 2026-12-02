<template>
	<UDropdownMenu v-if="!request.is_demo" :items="items" :content="{ align: 'start' }">
		<button
			type="button"
			class="inline-flex cursor-pointer items-center gap-1 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/50"
			:aria-label="`Статус: ${label}. Изменить`"
			@click.stop
		>
			<slot :label="label" :color="color" :manual="Boolean(request.stage_override)" />
			<UIcon v-if="saving" name="i-lucide-loader" class="size-3.5 animate-spin text-muted" />
			<UIcon v-else name="i-lucide-chevron-down" class="size-3.5 text-muted" />
		</button>
	</UDropdownMenu>
	<slot v-else :label="label" :color="color" :manual="false" />
</template>

<script lang="ts" setup>
import type { DropdownMenuItem } from '@nuxt/ui'
import type { RequestResponse } from '#shared/types'
import { getRequestStageColor, getRequestStageLabel, REQUEST_STAGE_LABEL } from '#shared/types'
import { getApiErrorDetail } from '#shared/utils/apiError'

const props = defineProps<{ request: RequestResponse }>()
const emit = defineEmits<{ updated: [request: RequestResponse] }>()

const { patch } = useApi()
const toast = useToast()
const saving = ref(false)

const label = computed(() => getRequestStageLabel(props.request))
const color = computed(() => getRequestStageColor(props.request))

async function setStage(stage: string | null) {
	saving.value = true
	try {
		const updated = await patch<RequestResponse>(`/requests/${props.request.id}/stage`, { stage })
		emit('updated', updated)
	} catch (e: unknown) {
		toast.add({ title: getApiErrorDetail(e) ?? 'Не удалось сменить статус', color: 'error' })
	} finally {
		saving.value = false
	}
}

const items = computed(() => {
	const current = props.request.stage
	const option = (stage: 'draft' | 'collecting' | 'analysis' | 'closed') => ({
		label: REQUEST_STAGE_LABEL[stage],
		type: 'checkbox' as const,
		checked: current === stage,
		onSelect: () => { if (current !== stage) void setStage(stage) },
	})
	const groups: DropdownMenuItem[][] = [[
		option('draft'),
		option('collecting'),
		option('analysis'),
		{
			label: REQUEST_STAGE_LABEL.chosen,
			description: 'Ставится выбором победителя в сравнении',
			type: 'checkbox' as const,
			checked: current === 'chosen',
			disabled: true,
		},
		option('closed'),
	]]
	if (props.request.stage_override) {
		groups.push([{
			label: 'Автоматически',
			icon: 'i-lucide-rotate-ccw',
			description: 'Статус по письмам, ответам и победителю',
			onSelect: () => { void setStage(null) },
		}])
	}
	return groups
})
</script>

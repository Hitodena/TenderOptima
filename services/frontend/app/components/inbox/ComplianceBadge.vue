<template>
	<UPopover v-if="value.total" :content="{ align: 'end' }">
		<button
			type="button"
			class="flex shrink-0 cursor-pointer items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold whitespace-nowrap"
			:class="tone.cls"
		>
			<UIcon :name="tone.icon" class="size-3.5" />
			Соответствует {{ value.met }}/{{ value.total }}
		</button>
		<template #content>
			<div class="max-w-72 space-y-2 p-3 text-sm">
				<p v-if="!value.unmet.length" class="text-success">Все пункты ТЗ выполнены</p>
				<template v-else>
					<p class="text-xs font-semibold text-muted">Не выполнено по ТЗ:</p>
					<ul class="space-y-1.5">
						<li v-for="item in value.unmet" :key="item.req">
							<span class="font-semibold">{{ item.req }}</span>
							<span class="text-muted"> — {{ item.explanation || (item.status === 'partial' ? 'выполнено не полностью' : 'не указано') }}</span>
						</li>
					</ul>
				</template>
			</div>
		</template>
	</UPopover>
</template>

<script lang="ts" setup>
import type { Compliance } from '~/utils/compliance'

const props = defineProps<{ value: Compliance }>()

// green: everything met; red: nothing met; orange: anything in between
const tone = computed(() => {
	const { met, total } = props.value
	if (met === total) return { cls: 'bg-success/10 text-success', icon: 'i-lucide-circle-check' }
	if (met === 0) return { cls: 'bg-error/10 text-error', icon: 'i-lucide-circle-x' }
	return { cls: 'bg-warning/10 text-warning', icon: 'i-lucide-circle-alert' }
})
</script>

<template>
	<!-- Where to get an app password at the chosen provider: buyers try their
	     ordinary mailbox password first, which every provider refuses.
	     Short by default: the steps' names and links; the explanations open
	     on demand (owner 2026-12-02). -->
	<div v-if="provider.key !== 'other'" class="space-y-3 rounded-xl bg-primary/5 p-3 ring-1 ring-primary/20">
		<div class="flex items-start justify-between gap-2">
			<p class="text-sm font-semibold text-highlighted">
				Нужен отдельный пароль — не тот, которым вы входите в почту
			</p>
			<button
				type="button"
				class="shrink-0 text-xs font-medium text-primary"
				:aria-expanded="open"
				@click="open = !open"
			>
				{{ open ? 'Свернуть' : 'Подробнее' }}
			</button>
		</div>
		<p v-if="open" class="text-sm text-muted">
			{{ provider.label }} не пускает сторонние сервисы по обычному паролю. В настройках почты создаётся
			<b>пароль приложения</b> — отдельный, только для TenderOptima. Ваш основной пароль остаётся у вас.
			Около 2 минут.
		</p>

		<ol class="space-y-2.5">
			<li v-for="(s, i) in allSteps" :key="s.title" class="flex gap-3">
				<span
					class="grid size-6 flex-none place-items-center rounded-full bg-primary/10 text-xs font-bold text-primary"
					aria-hidden="true"
				>{{ i + 1 }}</span>
				<div class="min-w-0 flex-1">
					<p class="text-sm font-semibold text-highlighted">
						{{ s.title }}<span v-if="s.prepare" class="ml-1 text-xs font-normal text-muted">· если ещё не сделано</span>
					</p>
					<p v-if="open" class="text-sm text-muted">{{ s.text }}</p>
					<a
						v-if="s.url"
						:href="s.url"
						target="_blank"
						rel="noopener noreferrer"
						class="mt-0.5 inline-flex items-center gap-1 text-sm font-medium text-primary"
					>
						{{ s.linkLabel ?? 'Открыть' }}
						<UIcon name="i-lucide-external-link" class="size-3.5" />
					</a>
				</div>
			</li>
		</ol>

		<p v-if="open && provider.note" class="flex gap-2 text-xs text-muted">
			<UIcon name="i-lucide-info" class="mt-0.5 size-3.5 shrink-0" />
			<span>{{ provider.note }}</span>
		</p>
	</div>
</template>

<script lang="ts" setup>
import type { MailGuideStep, MailProviderPreset } from '#shared/constants/mailProviders'

const props = defineProps<{ provider: MailProviderPreset }>()

const open = ref(false)

const allSteps = computed<(MailGuideStep & { prepare?: boolean })[]>(() => [
	...(props.provider.prepare ? [{ ...props.provider.prepare, prepare: true }] : []),
	...props.provider.steps,
])
</script>

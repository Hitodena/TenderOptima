<template>
	<!-- Where to get an app password at the chosen provider: buyers try their
	     ordinary mailbox password first, which every provider refuses. -->
	<div class="space-y-3">
		<div v-if="provider.key !== 'other'" class="rounded-xl bg-primary/5 p-3 ring-1 ring-primary/20">
			<p class="text-sm font-semibold text-highlighted">Нужен отдельный пароль — не тот, которым вы входите в почту</p>
			<p class="mt-1 text-sm text-muted">
				{{ provider.label }} не пускает сторонние сервисы по обычному паролю. В настройках почты создаётся
				<b>пароль приложения</b> — отдельный, только для TenderOptima. Ваш основной пароль остаётся у вас.
				Около 2 минут.
			</p>
		</div>

		<!-- a calm hint, not a yellow warning (owner 2026-12-02) -->
		<UAlert
			v-if="provider.note"
			color="neutral"
			variant="soft"
			icon="i-lucide-info"
			:description="provider.note"
		/>

		<ol class="space-y-3">
			<li v-for="(s, i) in allSteps" :key="s.title" class="flex gap-3">
				<span
					class="grid size-6 flex-none place-items-center rounded-full bg-primary/10 text-xs font-bold text-primary"
					aria-hidden="true"
				>{{ i + 1 }}</span>
				<div class="min-w-0 flex-1">
					<p v-if="s.prepare" class="mb-0.5 text-xs font-medium text-muted">Если ещё не сделано</p>
					<p class="text-sm font-semibold text-highlighted">{{ s.title }}</p>
					<p class="text-sm text-muted">{{ s.text }}</p>
					<a
						v-if="s.url"
						:href="s.url"
						target="_blank"
						rel="noopener noreferrer"
						class="mt-1 inline-flex items-center gap-1 text-sm font-medium text-primary"
					>
						{{ s.linkLabel ?? 'Открыть' }}
						<UIcon name="i-lucide-external-link" class="size-3.5" />
					</a>
				</div>
			</li>
		</ol>
	</div>
</template>

<script lang="ts" setup>
import type { MailGuideStep, MailProviderPreset } from '#shared/constants/mailProviders'

const props = defineProps<{ provider: MailProviderPreset }>()

const allSteps = computed<(MailGuideStep & { prepare?: boolean })[]>(() => [
	...(props.provider.prepare ? [{ ...props.provider.prepare, prepare: true }] : []),
	...props.provider.steps,
])
</script>

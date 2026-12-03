<template>
	<footer class="app-footer shrink-0 border-t border-default bg-default px-4 py-3 sm:px-6 lg:px-8">
		<div
			class="mx-auto flex max-w-7xl flex-col items-start gap-2 text-xs text-muted lg:flex-row lg:items-center lg:justify-between lg:gap-4 lg:whitespace-nowrap sm:text-sm"
		>
			<p class="shrink-0">
				&copy; TenderOptima, {{ currentYear }}<span :class="signedIn ? 'max-md:hidden' : ''">. Все права защищены</span>
			</p>

			<!-- a signed-in user on a phone needs only the copyright line (owner 2026-12-03) -->
			<nav :class="signedIn ? 'max-md:hidden' : ''" class="flex flex-wrap items-center gap-x-1.5 gap-y-1 sm:gap-x-2 lg:shrink-0 lg:flex-nowrap">
				<template
					v-for="(link, index) in legalLinks"
					:key="link.href"
				>
					<span
						v-if="index > 0"
						class="text-border"
						aria-hidden="true"
					>|</span>
					<a
						:href="link.href"
						class="transition-colors hover:text-default"
						target="_blank"
						rel="noopener noreferrer"
					>
						{{ link.label }}
					</a>
				</template>
			</nav>
		</div>
	</footer>
</template>

<script setup lang="ts">
import { LEGAL_LINKS } from '#shared/constants/landing'

const currentYear = new Date().getFullYear()
const auth = useAuthStore()
const signedIn = computed(() => auth.isAuthenticated.value)
const legalLinks = LEGAL_LINKS
</script>

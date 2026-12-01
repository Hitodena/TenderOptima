<template>
	<!-- short notices close by themselves after 3 s -->
	<UApp :toaster="{ duration: 3000 }">
		<UMain>
			<NuxtLayout>
				<NuxtPage />
			</NuxtLayout>
		</UMain>

		<ConsultationModal />
		<CookieConsentBanner />
	</UApp>
</template>

<script lang="ts" setup>
useUtmParams().captureFromRoute()
</script>

import { getApiErrorDetail } from '#shared/utils/apiError'

/**
 * «Повторить запрос»: a new request with the same letter and suppliers.
 * Opens the supplier list of the copy; nothing is sent until the buyer
 * presses «Отправить запрос».
 */
export function useRepeatRequest() {
	const { post } = useApi()
	const toast = useToast()
	const repeatingId = ref<string | null>(null)

	async function repeatRequest(requestId: string) {
		if (repeatingId.value) return
		repeatingId.value = requestId
		try {
			const created = await post<{ id: string }>(`/requests/${requestId}/repeat`)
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

	return { repeatingId, repeatRequest }
}

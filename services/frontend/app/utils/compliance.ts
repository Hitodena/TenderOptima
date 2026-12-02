import type { ComparisonSupplier } from '#shared/types'

export interface ComplianceItem {
	req: string
	status: string | null
	explanation: string | null
}

export interface Compliance {
	/** requirements fully met ('met') */
	met: number
	total: number
	/** everything not fully met: partial, missing or not checked */
	unmet: ComplianceItem[]
	passed: boolean
}

export function computeCompliance(supplier: ComparisonSupplier, requirements: string[]): Compliance {
	const unmet: ComplianceItem[] = []
	for (const req of requirements) {
		const status = supplier.statuses[req] ?? null
		if (status !== 'met') unmet.push({ req, status, explanation: supplier.explanations?.[req] ?? null })
	}
	const total = requirements.length
	const met = total - unmet.length
	return { met, total, unmet, passed: total > 0 && met === total }
}

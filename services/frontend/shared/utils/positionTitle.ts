/**
 * The comparison row of a position is named by the first five words of its
 * first line (backend `parse_position_titles`). Two positions that start
 * the same merge into one row, so they must differ in those words.
 */
const TITLE_MAX_WORDS = 5

export function positionTitle(text: string): string {
	const firstLine = text.trim().split('\n')[0]?.trim() ?? ''
	return firstLine.split(/\s+/).slice(0, TITLE_MAX_WORDS).join(' ').replace(/[\s.,;:]+$/, '')
}

/** Same key → same comparison row. */
export function positionTitleKey(text: string): string {
	return positionTitle(text).toLowerCase().replace(/ё/g, 'е')
}

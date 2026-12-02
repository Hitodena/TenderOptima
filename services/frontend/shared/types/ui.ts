import type { TZAnalysisStatus } from './api';
import {
	RequestStatus,
	RequestSupplierStatus,
	TZAnalysisRunStatus,
	TZAnalysisSupplierStatus,
	TZCreationStatus,
} from './enums';

type BadgeColor =
	| 'neutral'
	| 'primary'
	| 'success'
	| 'warning'
	| 'error'
	| 'info'
	| 'secondary';

export const REQUEST_STATUS_COLOR: Record<RequestStatus, BadgeColor> = {
	[RequestStatus.DRAFT]: 'neutral',
	[RequestStatus.SEARCHING]: 'warning',
	[RequestStatus.ACTIVE]: 'primary',
	[RequestStatus.QUEUED]: 'warning',
	[RequestStatus.COMPLETED]: 'primary',
	[RequestStatus.CLOSED]: 'primary',
};

export const REQUEST_STATUS_LABEL: Record<RequestStatus, string> = {
	[RequestStatus.DRAFT]: 'Черновик',
	[RequestStatus.SEARCHING]: 'Поиск поставщиков',
	[RequestStatus.ACTIVE]: 'Активный',
	[RequestStatus.QUEUED]: 'В очереди на рассылку',
	[RequestStatus.COMPLETED]: 'Рассылка завершена',
	[RequestStatus.CLOSED]: 'Завершен',
};

export const SUPPLIER_STATUS_COLOR: Record<RequestSupplierStatus, BadgeColor> =
	{
		[RequestSupplierStatus.PENDING]: 'neutral',
		[RequestSupplierStatus.SENT]: 'primary',
		[RequestSupplierStatus.REPLIED]: 'primary',
		[RequestSupplierStatus.FAILED]: 'error',
	};

export const SUPPLIER_STATUS_LABEL: Record<RequestSupplierStatus, string> = {
	[RequestSupplierStatus.PENDING]: '-',
	[RequestSupplierStatus.SENT]: 'Отправлено',
	[RequestSupplierStatus.REPLIED]: 'Есть ответ',
	[RequestSupplierStatus.FAILED]: 'Ошибка',
};

const BADGE_DOT_CLASS: Partial<Record<BadgeColor, string>> = {
	success: 'bg-success',
	warning: 'bg-warning',
	error: 'bg-error',
	primary: 'bg-primary',
	info: 'bg-info',
};

/** Background class of the small status dot next to a badge color. */
export function badgeDotClass(color: BadgeColor): string {
	return BADGE_DOT_CLASS[color] ?? 'bg-dimmed';
}

export function getRequestStatusColor(s: string): BadgeColor {
	return REQUEST_STATUS_COLOR[s as RequestStatus] ?? 'neutral';
}

export function getRequestStatusLabel(s: string): string {
	return REQUEST_STATUS_LABEL[s as RequestStatus] ?? s;
}

/** The buyer's stage: Черновик → Сбор КП → Анализ → Выбран → Закрыт. */
export const REQUEST_STAGE_LABEL: Record<string, string> = {
	searching: 'Поиск поставщиков',
	draft: 'Черновик',
	collecting: 'Сбор КП',
	analysis: 'Анализ',
	chosen: 'Выбран поставщик',
	closed: 'Закрыт',
};

const REQUEST_STAGE_COLOR: Record<string, BadgeColor> = {
	searching: 'warning',
	draft: 'neutral',
	collecting: 'primary',
	analysis: 'info',
	chosen: 'success',
	closed: 'neutral',
};

type StagedRequest = { status: string; stage?: string | null };

/** Stage label from the server; the stored status for old answers without it. */
export function getRequestStageLabel(req: StagedRequest): string {
	return (req.stage && REQUEST_STAGE_LABEL[req.stage]) || getRequestStatusLabel(req.status);
}

export function getRequestStageColor(req: StagedRequest): BadgeColor {
	return (req.stage && REQUEST_STAGE_COLOR[req.stage]) || getRequestStatusColor(req.status);
}

export const TZ_RUN_STATUS_COLOR: Record<TZAnalysisRunStatus, BadgeColor> = {
	[TZAnalysisRunStatus.DRAFT]: 'neutral',
	[TZAnalysisRunStatus.ACTIVE]: 'primary',
	[TZAnalysisRunStatus.PROCESSING]: 'warning',
	[TZAnalysisRunStatus.COMPLETED]: 'primary',
	[TZAnalysisRunStatus.FAILED]: 'error',
};

export const TZ_RUN_STATUS_LABEL: Record<TZAnalysisRunStatus, string> = {
	[TZAnalysisRunStatus.DRAFT]: 'Черновик',
	[TZAnalysisRunStatus.ACTIVE]: 'Активный',
	[TZAnalysisRunStatus.PROCESSING]: 'В обработке',
	[TZAnalysisRunStatus.COMPLETED]: 'Завершен',
	[TZAnalysisRunStatus.FAILED]: 'Ошибка',
};

export function getTzRunStatusColor(s: string): BadgeColor {
	return TZ_RUN_STATUS_COLOR[s as TZAnalysisRunStatus] ?? 'neutral';
}

export function getTzRunStatusLabel(s: string): string {
	return TZ_RUN_STATUS_LABEL[s as TZAnalysisRunStatus] ?? s;
}

export const TZ_SUPPLIER_STATUS_COLOR: Record<
	TZAnalysisSupplierStatus,
	BadgeColor
> = {
	[TZAnalysisSupplierStatus.PENDING]: 'neutral',
	[TZAnalysisSupplierStatus.PROCESSING]: 'warning',
	[TZAnalysisSupplierStatus.COMPLETED]: 'primary',
	[TZAnalysisSupplierStatus.FAILED]: 'error',
};

export const TZ_SUPPLIER_STATUS_LABEL: Record<
	TZAnalysisSupplierStatus,
	string
> = {
	[TZAnalysisSupplierStatus.PENDING]: 'Ожидает анализа',
	[TZAnalysisSupplierStatus.PROCESSING]: 'В обработке',
	[TZAnalysisSupplierStatus.COMPLETED]: 'Анализ завершён',
	[TZAnalysisSupplierStatus.FAILED]: 'Ошибка',
};

export function getTzSupplierStatusColor(s: string): BadgeColor {
	return TZ_SUPPLIER_STATUS_COLOR[s as TZAnalysisSupplierStatus] ?? 'neutral';
}

export function getTzSupplierStatusLabel(s: string): string {
	return TZ_SUPPLIER_STATUS_LABEL[s as TZAnalysisSupplierStatus] ?? s;
}

export const TZ_ITEM_STATUS_COLOR: Record<TZAnalysisStatus, BadgeColor> = {
	met: 'success',
	partial: 'warning',
	missing: 'error',
	not_found: 'neutral',
	not_compare: 'neutral',
};

export const TZ_ITEM_STATUS_LABEL: Record<TZAnalysisStatus, string> = {
	met: 'Соответствует',
	partial: 'Частично',
	missing: 'Не соответствует',
	not_found: 'Не найдено',
	not_compare: 'Не сравнивать',
};

export function getTzItemStatusColor(s: TZAnalysisStatus): BadgeColor {
	return TZ_ITEM_STATUS_COLOR[s] ?? 'neutral';
}

export function getTzItemStatusLabel(s: TZAnalysisStatus): string {
	return TZ_ITEM_STATUS_LABEL[s] ?? s;
}

export function getSupplierStatusColor(s: string): BadgeColor {
	return SUPPLIER_STATUS_COLOR[s as RequestSupplierStatus] ?? 'neutral';
}

export function getSupplierStatusLabel(s: string): string {
	return SUPPLIER_STATUS_LABEL[s as RequestSupplierStatus] ?? s;
}

export const TZ_CREATION_STATUS_COLOR: Record<TZCreationStatus, BadgeColor> = {
	[TZCreationStatus.DRAFT]: 'neutral',
	[TZCreationStatus.PROCESSING]: 'warning',
	[TZCreationStatus.ACTIVE]: 'primary',
	[TZCreationStatus.COMPLETED]: 'primary',
	[TZCreationStatus.FAILED]: 'error',
};

export const TZ_CREATION_STATUS_LABEL: Record<TZCreationStatus, string> = {
	[TZCreationStatus.DRAFT]: 'Ожидает загрузки ТЗ',
	[TZCreationStatus.PROCESSING]: 'В обработке',
	[TZCreationStatus.ACTIVE]: 'Активная сессия',
	[TZCreationStatus.COMPLETED]: 'Завершено',
	[TZCreationStatus.FAILED]: 'Ошибка',
};

export function getTzCreationStatusColor(s: string): BadgeColor {
	return TZ_CREATION_STATUS_COLOR[s as TZCreationStatus] ?? 'neutral';
}

export function getTzCreationStatusLabel(s: string): string {
	return TZ_CREATION_STATUS_LABEL[s as TZCreationStatus] ?? s;
}

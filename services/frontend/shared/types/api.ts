import type {
	ConsultationRequestType,
	ConsultationRole,
	ConsultationStatus,
	CooperationLeadStatus,
	EmailTemplateCategory,
	RequestHistoryGroup,
	RequestStatus,
	RequestSupplierStatus,
	TZAnalysisHistoryGroup,
	TZAnalysisRunStatus,
	TZAnalysisSupplierStatus,
	TZCreationMessageRole,
	TZCreationMode,
	TZCreationStatus,
} from './enums';

export interface TokenResponse {
	access_token: string;
	token_type: string;
}

export interface ConsultationCreate {
	name: string;
	email: string;
	phone: string;
	request_type: ConsultationRequestType;
	company?: string;
	role?: ConsultationRole;
	comment?: string | null;
	consent: boolean;
	agree_marketing?: boolean;
	utm_source?: string | null;
	utm_medium?: string | null;
	utm_campaign?: string | null;
	utm_content?: string | null;
	page_url?: string | null;
	honeypot?: string;
}

export interface ConsultationResponse {
	id: string;
	name: string;
	company: string;
	email: string;
	phone: string;
	role: ConsultationRole;
	request_type: ConsultationRequestType;
	comment: string | null;
	agree_marketing: boolean;
	status: ConsultationStatus;
	utm_source: string | null;
	utm_medium: string | null;
	utm_campaign: string | null;
	utm_content: string | null;
	page_url: string | null;
	created_at: string;
}

export interface CooperationLeadCreate {
	name: string;
	email: string;
	phone: string;
	company?: string;
	industry: string;
	comment?: string | null;
	consent: boolean;
	agree_marketing?: boolean;
	utm_source?: string | null;
	utm_medium?: string | null;
	utm_campaign?: string | null;
	utm_content?: string | null;
	page_url?: string | null;
	honeypot?: string;
}

export interface CooperationLeadResponse {
	id: string;
	name: string;
	email: string;
	phone: string;
	company: string;
	industry: string;
	comment: string | null;
	agree_marketing: boolean;
	status: CooperationLeadStatus;
	utm_source: string | null;
	utm_medium: string | null;
	utm_campaign: string | null;
	utm_content: string | null;
	page_url: string | null;
	approved_at: string | null;
	cancelled_at: string | null;
	created_at: string;
}

export interface CooperationLeadPageResponse {
	items: CooperationLeadResponse[];
	page: number;
	size: number;
	total: number;
}

export interface VerifiedSupplierResponse {
	id: string;
	company_name: string;
	email: string;
	phone: string | null;
	industry: string;
	contact_name: string | null;
	comments: string | null;
	source: string;
	source_lead_id: string | null;
	created_at: string;
}

export interface VerifiedSupplierPageResponse {
	items: VerifiedSupplierResponse[];
	page: number;
	size: number;
	total: number;
}

export interface UserResponse {
	id: string;
	email: string;
	full_name: string | null;
	company_name?: string | null;
	phone?: string | null;
	contact_email?: string | null;
	business_info?: string | null;
	/** reminder to silent suppliers, one for all requests; {дата} = first letter day */
	reminder_text?: string;
	agree_terms: boolean;
	consent_revoked_at: string | null;
	deleted_at: string | null;
	is_admin?: boolean;
	subscription?: SubscriptionResponse | null;
}

export type NewsSeverity = 'info' | 'warning' | 'error';

export interface NewsResponse {
	id: string;
	title: string;
	content: string;
	module_name: string | null;
	severity: NewsSeverity;
	is_active: boolean;
	/** shown until then; null — until switched off */
	show_until?: string | null;
	created_at: string;
	updated_at: string;
}

export interface AdminNewsResponse extends NewsResponse {
	read_count: number;
}

export interface NewsCreate {
	title: string;
	content: string;
	module_name?: string | null;
	severity: NewsSeverity;
	/** hours to show; null — default (outage 24 h); 0 — until switched off */
	show_hours?: number | null;
}

export interface NewsUpdate {
	title?: string;
	content?: string;
	module_name?: string | null;
	severity?: NewsSeverity;
	is_active?: boolean;
}

export interface ConsentActionRequest {
	acknowledged: boolean;
	reason?: string | null;
}

export interface ConsentActionResponse {
	status: string;
	message: string;
}

export type SubscriptionPlan =
	| 'test'
	| 'mini'
	| 'starter'
	| 'basic'
	| 'advanced'
	| 'extended'
	| 'corporate';

export interface SubscriptionResponse {
	id: string;
	plan: SubscriptionPlan;
	module_1_enabled: boolean;
	module_2_enabled: boolean;
	max_searches_per_month: number | null;
	max_emails_per_month: number | null;
	max_kp_processed_per_month: number | null;
	max_pages_analyzed_per_month: number | null;
	max_tz_kp_upload_bytes: number | null;
	geo_code: string;
	currency_code: string;
	price_module_1_monthly: string | null;
	price_module_2_monthly: string | null;
	price_bundle_monthly: string | null;
	is_active: boolean;
	starts_at: string | null;
	expires_at: string | null;
	auto_renew?: boolean;
	bepaid_renew_at?: string | null;
	/** test plan: real mailing works only while the 14-day trial is active */
	trial_started_at?: string | null;
	trial_ends_at?: string | null;
	trial_state?: 'not_started' | 'active' | 'ended';
	searches_used_this_month?: number;
	emails_sent_this_month?: number;
	kp_processed_this_month?: number;
	pages_analyzed_this_month?: number;
	pages_analysis_remaining?: number | null;
}

export type MailAccountSource = 'admin' | 'custom';

export interface MailAccountResponse {
id: string;
email: string;
source: MailAccountSource;
created_by_user_id: string | null;
created_by_user_email: string | null;
smtp_host: string | null;
smtp_port: number | null;
imap_host: string | null;
imap_port: number | null;
smtp_available: boolean;
imap_available: boolean;
availability: boolean;
last_checked_at: string | null;
last_error: string | null;
created_at: string;
assigned_user_count: number;
}

export interface MailAccountCreate {
email: string;
password: string;
smtp_host: string;
smtp_port: number;
imap_host: string;
imap_port: number;
}

export interface MailAccountUpdate {
	email: string;
	password?: string;
	smtp_host: string;
	smtp_port: number;
	imap_host: string;
	imap_port: number;
}

export interface MyMailAccountResponse {
account: MailAccountResponse | null;
current_sender_email: string | null;
}

export interface MailAccountAssignmentUpdate {
mail_account_id: string | null;
}

export interface MailAccountVerificationResponse {
mail_account_id: string;
smtp_available: boolean;
imap_available: boolean;
availability: boolean;
last_checked_at: string | null;
last_error: string | null;
}

export interface MailAccountBulkVerificationResponse {
items: MailAccountVerificationResponse[];
}

export interface BillingProfileResponse {
	country: string | null;
	organization_form: string | null;
	inn: string | null;
	organization_name: string | null;
	kpp: string | null;
	ogrn: string | null;
	legal_address: string | null;
	postal_address: string | null;
	director_name: string | null;
	bik: string | null;
	bank_name: string | null;
	settlement_account: string | null;
	correspondent_account: string | null;
	contact_person: string | null;
	contact_full_name: string | null;
	contact_email: string | null;
	contact_phone: string | null;
}

export type BillingProfileUpdate = Partial<BillingProfileResponse>;

export interface BillingDocumentLineItem {
	name: string;
	amount: string;
}

export interface BillingDocumentResponse {
	id: string;
	receipt_id: string;
	plan: string;
	period_start: string;
	period_end: string;
	currency_code: string;
	total_amount: string;
	line_items: BillingDocumentLineItem[];
	email_status: string;
	sent_at: string | null;
	recipient_email: string | null;
	created_at: string;
}

export interface BillingGenerateRequest {
	period_year?: number | null;
	period_month?: number | null;
	send_email?: boolean;
}

export interface BillingGenerateResponse {
	document: BillingDocumentResponse;
	email_queued: boolean;
}

export type SubscriptionPaymentMethod = 'card' | 'sbp' | 'epos' | 'erip';

export type SubscriptionPaymentStatus =
	| 'pending'
	| 'successful'
	| 'failed'
	| 'expired';

export interface PaymentCheckoutRequest {
	method: SubscriptionPaymentMethod;
}

export interface PaymentCheckoutResponse {
	payment_id: string;
	redirect_url: string;
	tracking_id: string;
	amount: string;
	currency_code: string;
	method: SubscriptionPaymentMethod;
}

export interface PaymentStatusResponse {
	id: string;
	tracking_id: string;
	method: SubscriptionPaymentMethod;
	amount: string;
	currency_code: string;
	status: SubscriptionPaymentStatus;
	receipt_id: string;
	created_at: string;
	updated_at: string;
}

export interface SubscriptionUpdate {
	plan?: SubscriptionPlan | null;
	module_1_enabled?: boolean | null;
	module_2_enabled?: boolean | null;
	max_searches_per_month?: number | null;
	max_emails_per_month?: number | null;
	max_kp_processed_per_month?: number | null;
	max_pages_analyzed_per_month?: number | null;
	geo_code?: string | null;
	currency_code?: string | null;
	price_module_1_monthly?: string | null;
	price_module_2_monthly?: string | null;
	price_bundle_monthly?: string | null;
	is_active?: boolean | null;
	starts_at?: string | null;
	expires_at?: string | null;
}

export interface ChangePlanRequest {
	plan: SubscriptionPlan;
	module_tab?: 'module1' | 'module2' | 'complex';
}

export interface AdminUserListItem {
	id: string;
	email: string;
	full_name: string | null;
	company_name: string | null;
	ref_by: string | null;
	is_admin: boolean;
	created_at: string;
	last_login_at: string | null;
	smtp_password_configured: boolean;
	imap_password_configured: boolean;
	searches_used_this_month: number;
	emails_sent_this_month: number;
	pages_analyzed_this_month: number;
	pages_analysis_remaining: number | null;
	subscription: SubscriptionResponse | null;
}

export interface AdminUserDetail {
	id: string;
	email: string;
	full_name: string | null;
	company_name: string | null;
	ref_by: string | null;
	is_admin: boolean;
	created_at: string;
	last_login_at: string | null;
	mail_account: MailAccountResponse | null;
	searches_used_this_month: number;
	emails_sent_this_month: number;
	pages_analyzed_this_month: number;
	pages_analysis_remaining: number | null;
	subscription: SubscriptionResponse | null;
	agree_terms: boolean;
	agree_marketing: boolean;
	terms_accepted_at: string | null;
	terms_version: string | null;
	privacy_version: string | null;
	consent_ip: string | null;
	consent_user_agent: string | null;
	marketing_consent_at: string | null;
	marketing_consent_version: string | null;
}

export interface AdminSupplierPreferenceItem {
	id: string;
	email: string;
	status: string;
	categories: string[];
	region: string | null;
	consent_accepted_at: string | null;
	consent_ip: string | null;
	terms_accepted_at: string | null;
	terms_version: string | null;
	privacy_version: string | null;
	consent_user_agent: string | null;
	agree_marketing: boolean;
	marketing_consent_at: string | null;
	marketing_consent_version: string | null;
	source_request_id: string | null;
	source_request_query: string | null;
	subscribed_at: string | null;
	unsubscribed_at: string | null;
	created_at: string;
}

export interface AdminSupplierPreferencePage {
	items: AdminSupplierPreferenceItem[];
	page: number;
	size: number;
	total: number;
}

export interface ReferralInvitationCreate {
	inviter_name: string;
}

export interface ReferralInvitationResponse {
	id: string;
	code: string;
	inviter_name: string;
	created_by_admin_id: string | null;
	used_by_user_id: string | null;
	used_by_user_email: string | null;
	used_at: string | null;
	created_at: string;
}

export interface AdminEmailMessageItem {
	id: string;
	direction: string;
	subject: string | null;
	from_email: string | null;
	to_email: string | null;
	mailbox_email: string | null;
	imap_id: string | null;
	message_id: string | null;
	matched_by: string | null;
	match_confidence: string | null;
	received_at: string | null;
	request_supplier_id: string;
	request_id: string | null;
	tracking_id: string | null;
	supplier_email: string | null;
	supplier_company: string | null;
	supplier_domain: string | null;
	user_email: string | null;
	user_id: string | null;
}

export interface AdminEmailMessagePage {
	items: AdminEmailMessageItem[];
	total: number;
	page: number;
	size: number;
}

export interface AdminAnalysisAttachment {
	filename: string;
	content_type: string | null;
	size: number | null;
	path: string;
}

export interface AdminAnalysisMatchItem {
	requirement: string;
	offer_value: string | null;
	numeric_value?: number | null;
	currency?: string | null;
	explanation: string | null;
	status: string;
	corrected_from?: string | null;
	value_origin?: 'extracted' | 'calculated' | string | null;
	source_message_id?: string | null;
}

export interface AdminAnalysisListItem {
	message_id: string;
	analysis_id: string | null;
	analysis_status: string | null;
	llm_model: string | null;
	subject: string | null;
	from_email: string | null;
	received_at: string | null;
	request_id: string | null;
	request_query: string | null;
	request_supplier_id: string;
	supplier_company: string | null;
	supplier_email: string | null;
	user_email: string | null;
	user_id: string | null;
	attachment_count: number;
	match_count: number;
	calculated_count: number;
	manual_count: number;
	extracted_count: number;
}

export interface AdminAnalysisPage {
	items: AdminAnalysisListItem[];
	total: number;
	page: number;
	size: number;
}

export interface AdminAnalysisDetail {
	message_id: string;
	analysis_id: string | null;
	analysis_status: string | null;
	llm_model: string | null;
	subject: string | null;
	from_email: string | null;
	to_email: string | null;
	received_at: string | null;
	body_preview: string | null;
	request_id: string | null;
	request_query: string | null;
	request_supplier_id: string;
	supplier_company: string | null;
	supplier_email: string | null;
	user_email: string | null;
	user_id: string | null;
	attachments: AdminAnalysisAttachment[];
	matches: AdminAnalysisMatchItem[];
}

export interface AdminEmailMessageLinkUpdate {
	request_supplier_id: string;
}

export interface AdminRequestSupplierRecipientUpdate {
	sent_to_email: string;
}

export interface AdminCooperationSupplierItem {
	id: string;
	company_name: string;
	domain: string | null;
	main_email: string;
	queries: string[];
}

export interface AdminCooperationSupplierPage {
	items: AdminCooperationSupplierItem[];
	total: number;
	page: number;
	size: number;
}

export interface AdminCooperationSendRequest {
	supplier_ids: string[];
	subject: string;
	body: string;
	attachment_paths?: string[] | null;
	smtp_host?: string | null;
	smtp_user?: string | null;
	smtp_password?: string | null;
}

export interface AdminCooperationSendResponse {
	status: string;
	queued: number;
}

export interface DeletedUserPurposeCountdown {
	purpose_number: number;
	retention_days: number;
	days_until_cleanup: number;
	ready: boolean;
}

export interface DeletedUserRetentionItem {
	id: string;
	email: string;
	full_name: string | null;
	deleted_at: string;
	deleted_reason: string | null;
	days_since_deleted: number;
	nearest_cleanup_days: number | null;
	purposes: DeletedUserPurposeCountdown[];
}

export interface DeletedUserRetentionPage {
	items: DeletedUserRetentionItem[];
	total: number;
}

export interface PersonalDataCleanupRunResponse {
	id: string;
	purpose_number: number;
	status: string;
	requested_by_admin_id: string | null;
	celery_task_id: string | null;
	started_at: string | null;
	finished_at: string | null;
	eligible_users: number;
	affected_records: number;
	error: string | null;
	created_at: string;
}

export interface PersonalDataCleanupEnqueueResponse {
	run_id: string;
	purpose_number: number;
	status: string;
	celery_task_id: string | null;
	message: string;
}

export interface RegisterCreate {
	email: string;
	password: string;
	full_name: string;
	company_name?: string | null;
	phone: string;
	referral_code: string;
	agree_terms: boolean;
	agree_marketing: boolean;
}

export interface UserUpdate {
	full_name?: string | null;
	company_name?: string | null;
	contact_email?: string | null;
	business_info?: string | null;
	/** own text of the reminder to silent suppliers */
	reminder_text?: string | null;
}

export interface RequestCreate {
	query: string;
	delivery_region: string;
}

export interface RequestFromBookmarksCreate {
	query: string;
	delivery_region: string;
	bookmark_list_id: string;
}

export interface RequestUpdate {
	description: string;
	additional_params?: string[] | null;
	attachments?: AttachmentInfo[] | null;
	is_multi_position?: boolean;
}

export interface AttachmentInfo {
	filename: string;
	content_type: string | null;
	size: number;
	path: string;
}

export interface RequestResponse {
	id: string;
	user_id: string;
	query: string;
	is_multi_position?: boolean;
	status: RequestStatus;
	/** sample request of the onboarding tour: nothing is sent */
	is_demo?: boolean;
	/** remind silent suppliers once after the mailing */
	remind_enabled?: boolean;
	reminder_sent_at?: string | null;
	delivery_region: string;
	description: string;
	created_at: string;
	additional_params?: string[] | null;
	email_message: string | null;
	email_subject: string | null;
	attachment_paths: string[] | null;
	supplier_messages_total?: number;
	supplier_messages_incoming?: number;
	supplier_messages_unread?: number;
	supplier_messages_incoming_suppliers?: number;
	supplier_messages_sent?: number;
	is_first_request?: boolean;
	/** searching · draft · collecting · analysis · chosen · closed */
	stage?: string | null;
	/** the stage set by hand; null = automatic */
	stage_override?: string | null;
	/** the last supplier search failed: why, for the buyer */
	search_error?: string | null;
	/** newest supplier letter: address, time, first words */
	last_reply_from?: string | null;
	last_reply_at?: string | null;
	last_reply_preview?: string | null;
}

export interface ReminderStateResponse {
	/** suppliers that got the letter and stay silent */
	silent: number;
	remind_enabled: boolean;
	reminder_sent_at: string | null;
	/** when the automatic reminder goes, if it is on */
	due_at: string | null;
	/** the first letter of the request: {дата} in the reminder text */
	first_sent_at?: string | null;
}

export interface RequestHistoryPageResponse {
	items: RequestResponse[];
	page: number;
	size: number;
	has_more: boolean;
	group: RequestHistoryGroup;
	/** group=all: every request after the filter, for numbered pages */
	total?: number | null;
}

export interface RequestSupplierResponse {
	id: string;
	supplier: Supplier;
	sent_status: RequestSupplierStatus;
	is_enabled: boolean;
	sent_at: string | null;
	/** what the search found about the company for this query */
	search_snippet?: string | null;
	reminded_at?: string | null;
	/** the model's view of the found company: relevant / adjacent / off */
	relevance?: 'relevant' | 'adjacent' | 'off' | null;
}

export interface SearchResult {
	saved_suppliers: number;
	skipped_blacklisted: number;
	skipped_no_email: number;
	request_id: string;
}

export interface LaunchMailingResponse {
	status: RequestStatus;
	request_id: string;
	pending: number;
}

export interface Attachment {
	filename: string;
	content_type: string | null;
	size: number | null;
	path: string | null;
}

/** Attachment in the supplier correspondence feed. */
export interface ThreadAttachment extends Attachment {
	/** offer | price | certificate | invoice | contract | company_card | tech_spec | image | other */
	doc_type?: string;
	/** КП, Прайс, Сертификат… */
	doc_label?: string;
	/** 1, 2… when the supplier sent this type of document in several letters */
	version?: number | null;
	is_latest?: boolean;
	replaced_by_message_id?: string | null;
}

export interface LetterSummaryFact {
	requirement: string;
	value: string;
	status: string;
	previous?: string | null;
	changed?: boolean;
}

/** Digest of the AI analysis of one incoming letter. */
export interface LetterSummary {
	status: 'ready' | 'processing' | 'failed' | string;
	facts: LetterSummaryFact[];
	met: number;
	total: number;
	changed: number;
	/** attached files the AI could not read: «name — reason» */
	unread_files?: string[];
}

/** null — ordinary letter */
export type MessageKind = 'bounce' | 'auto_reply' | 'forward' | 'colleague_reply';

export interface SupplierCreate {
	domain?: string | null;
	company_name: string;
	email: string;
	extra_emails?: string[] | null;
	phone?: string | null;
	comments?: string | null;
	source?: string | null;
	request_id?: string | null;
	is_enabled?: boolean;
}

export interface Supplier {
	id: string;
	domain: string | null;
	company_name: string;
	main_email: string;
	extra_emails: string[];
	phone?: string | null;
	comments?: string | null;
	from_source?: string | null;
}

export interface SupplierUpdate {
	company_name?: string | null;
	domain?: string | null;
	phone?: string | null;
	extra_emails?: string[] | null;
	comments?: string | null;
}

export interface SupplierEmailUpdate {
	main_email: string;
}

export interface SupplierResponseResponse {
	id: string;
	subject: string | null;
	raw_body: string | null;
	attachments: Attachment[] | null;
	received_at: string | null;
	supplier: Supplier;
}

export interface BlacklistCreate {
	domain: string;
	reason: string;
	is_global?: boolean;
}

export interface BlacklistResponse {
	id: string;
	domain: string;
	reason: string | null;
	is_global: boolean;
	created_at: string;
}

export interface SearchHistoryResponse {
	id: string;
	query: string;
	results_count: number | null;
	request_id: string | null;
	created_at: string;
}

export interface ThreadSummary {
	rs_id: string;
	supplier: Supplier;
	last_message: {
		id: string;
		body: string | null;
		received_at: string | null;
		direction: 'incoming' | 'outgoing';
		subject?: string | null;
		kind?: MessageKind | null;
	} | null;
	message_count: number;
	unread: boolean;
	has_outgoing?: boolean;
	/** the letter did not reach the supplier */
	delivery_failed?: boolean;
	/** the supplier's latest letter reads like a refusal (a hint) */
	declined?: boolean;
	/** the buyer marked this thread with a star */
	starred?: boolean;
	/** the chosen supplier of the request */
	is_winner?: boolean;
	/** «Письмо остальным» went out to this supplier */
	decline_sent?: boolean;
}

export interface Message {
	id: string;
	direction: 'incoming' | 'outgoing';
	subject: string | null;
	raw_body: string | null;
	attachments: ThreadAttachment[] | null;
	received_at: string | null;
	kind?: MessageKind | null;
	/** what the sender wrote, without the quote (server-side split) */
	body_text?: string | null;
	quoted_text?: string | null;
	to_email?: string | null;
	/** sender address; shown for a colleague's answer */
	from_email?: string | null;
	is_decline?: boolean;
	summary?: LetterSummary | null;
}

export interface ForwardPayload {
	to_email: string;
	comment?: string | null;
	include_attachments: boolean;
}

export interface ReplyPayload {
	body: string;
}

export type TZAnalysisStatus =
	| 'met'
	| 'partial'
	| 'missing'
	| 'not_found'
	| 'not_compare';

export interface TZAnalysisKpStats {
	match_score: number;
	met_count: number;
	partial_count: number;
	missing_count: number;
	not_found_count: number;
	not_compare_count: number;
}

export interface TZAnalysisSupplierItem {
	id: string;
	name: string;
	kp_filenames: string[];
	primary_kp_filename?: string | null;
	order_index: number;
	status?: TZAnalysisSupplierStatus;
}

export interface TZAnalysisSupplierCreateRequest {
	name: string;
}

export interface RequirementMatch {
	requirement: string;
	offer_value: string | null;
	numeric_value?: number | null;
	currency?: string | null;
	explanation: string | null;
	status: TZAnalysisStatus;
	corrected_from?: string | null;
	value_origin?: 'extracted' | 'calculated' | null;
	source_message_id?: string | null;
}

export interface EmailAnalysisResponse {
	message_id: string;
	status?: TZAnalysisRunStatus;
	parameters: Record<string, string>;
	previous_parameters?: Record<string, string> | null;
	matches: RequirementMatch[];
}

export interface ComparisonSupplier {
	rs_id: string;
	company_name: string;
	main_email: string;
	is_winner?: boolean;
	source_message_id?: string | null;
	values: Record<string, string | null>;
	previous_values: Record<string, string | null>;
	explanations?: Record<string, string | null>;
	corrected_from?: Record<string, string | null>;
	statuses: Record<string, string | null>;
	/** price rows: the comparable value; null when it cannot be compared */
	numeric_values?: Record<string, number | null>;
	percent_vs_min?: Record<string, number | null>;
	/** price rows: why a price is not compared, or how it was converted */
	price_notes?: Record<string, string | null>;
	value_origins?: Record<string, string | null>;
	source_message_ids?: Record<string, string | null>;
}

export interface ComparisonResponse {
	requirements: string[];
	price_requirements?: string[];
	/** price row → unit its prices are compared in («м»); null for totals */
	price_units?: Record<string, string | null>;
	suppliers: ComparisonSupplier[];
	/** prices in another currency converted: bank, date, rates */
	currency_note?: string | null;
}

export interface RefreshAllResponse {
	queued: number;
}

export interface EmailTemplate {
	id: string;
	user_id: string | null;
	title: string;
	subject: string;
	body: string;
	is_global: boolean;
	is_primary: boolean;
	category: EmailTemplateCategory;
	created_at: string;
	updated_at: string;
}

export interface CustomEmailPayload {
	subject: string;
	body: string;
	attachment_paths?: string[] | null;
}

export interface SupplierBookmarkItem {
	id: string;
	company_name: string;
	email: string;
	domain: string | null;
	phone: string | null;
	notes: string | null;
	created_at: string;
	updated_at: string;
}

export interface SupplierBookmarkList {
	id: string;
	user_id: string | null;
	title: string;
	is_global: boolean;
	items: SupplierBookmarkItem[];
	created_at: string;
	updated_at: string;
}

export interface SupplierBookmarkListCreate {
	title: string;
	is_global?: boolean;
}

export interface SupplierBookmarkItemCreate {
	company_name: string;
	email: string;
	domain?: string | null;
	phone?: string | null;
	notes?: string | null;
}

export interface SupplierBookmarkItemUpdate {
	company_name?: string;
	email?: string;
	domain?: string | null;
	phone?: string | null;
	notes?: string | null;
}

export interface SupplierEmailPreference {
	email: string;
	status: 'subscribed' | 'unsubscribed' | null;
	categories: string[];
	region: string | null;
	suggested_region: string | null;
	consent_accepted_at: string | null;
}

export interface SupplierEmailPreferenceSubscribe {
	token: string;
	categories: string[];
	region: string;
	consent: boolean;
	agree_marketing: boolean;
}

export interface SupplierEmailPreferenceAction {
	email: string;
	status: 'subscribed' | 'unsubscribed';
	source_request_id: string | null;
}

export interface RequirementNode {
	text: string;
	children: Record<string, RequirementNode>;
	ref_value?: string;
	ref?: string;
	/** Only for points read from a Word file; see `requirementsStruct.ts`. */
	label?: string;
	number?: string;
	auto?: boolean;
	page?: number;
}

export type RequirementsHierarchy = Record<string, RequirementNode>;

export interface TZAnalysisItem {
	requirement: string;
	requirement_ref: string | null;
	ref?: string | null;
	ref_value?: string | null;
	offer_value: string | null;
	offer_ref: string | null;
	explanation: string;
	status: TZAnalysisStatus;
	kp_name?: string | null;
	/** The offer's own words the verdict rests on (checked against the text). */
	offer_quote?: string | null;
	/** What to check by hand when the verdict is not certain. */
	review_note?: string | null;
}

export interface TZAnalysisSession {
	id: string | null;
	title?: string | null;
	status?: TZAnalysisRunStatus;
	tz_filename: string | null;
	kp_filename: string | null;
	kp_filenames?: string[];
	confirmed?: boolean;
	requirements_tz?: RequirementsHierarchy;
	requirements_kp?: Record<string, RequirementsHierarchy>;
	kp_stats?: Record<string, TZAnalysisKpStats>;
	suppliers?: TZAnalysisSupplierItem[];
	items: TZAnalysisItem[];
	items_overrides?: Record<string, { status: TZAnalysisStatus }>;
	match_score: number;
	met_count: number;
	partial_count: number;
	missing_count: number;
	not_found_count: number;
	tz_requirements_count?: number;
	created_at: string | null;
}

export interface TZAnalysisListItem {
	id: string;
	title: string;
	tz_filename: string | null;
	kp_filename: string | null;
	kp_filenames?: string[];
	confirmed?: boolean;
	status: TZAnalysisRunStatus;
	match_score: number;
	met_count: number;
	partial_count: number;
	missing_count: number;
	not_found_count: number;
	created_at: string;
}

export interface TZAnalysisHistoryPageResponse {
	items: TZAnalysisListItem[];
	page: number;
	size: number;
	has_more: boolean;
	group: TZAnalysisHistoryGroup;
}

export interface TZAnalysisCompleteResponse {
	id: string;
	status: TZAnalysisRunStatus;
}

export interface TZAnalysisDocxRequest {
	selected_indices: number[];
	deadline_date?: string | null;
	paragraphs?: string[] | null;
}

export interface TZItemsOverridesRequest {
	overrides: Record<string, { status: TZAnalysisStatus }>;
}

export interface TZAnalysisCreateRequest {
	title: string;
}

export interface TZRequirementsUpdateRequest {
	requirements_tz: RequirementsHierarchy;
	requirements_kp?: Record<string, RequirementsHierarchy>;
}

export interface TZAnalysisConfirmRequest {
	requirements_tz?: RequirementsHierarchy;
	requirements_kp?: Record<string, RequirementsHierarchy>;
}

export interface TZPrimaryKpRequest {
	kp_filename: string;
}

export interface TZAnalysisSupplierRenameRequest {
	name: string;
}

export interface TZAnalysisPreviewResponse {
	title: string;
	paragraphs: string[];
	has_issues: boolean;
}

export interface UserBrief {
	id: string;
	email: string;
	full_name: string | null;
}

export interface FrontendErrorLogCreate {
	message: string;
	backend_response?: string | null;
	page_url?: string | null;
	request_method?: string | null;
	request_url?: string | null;
	status_code?: number | null;
}

export interface FrontendErrorLogResponse {
	id: string;
	user_id: string | null;
	user: UserBrief | null;
	message: string;
	backend_response: string | null;
	page_url: string | null;
	request_method: string | null;
	request_url: string | null;
	status_code: number | null;
	created_at: string;
}

export interface FrontendErrorLogPageResponse {
	items: FrontendErrorLogResponse[];
	page: number;
	size: number;
	total: number;
}

export interface IdeaAttachment {
	filename: string;
	content_type: string | null;
	size: number | null;
	path: string | null;
}

export interface IdeaSuggestionResponse {
	id: string;
	user_id: string;
	user: UserBrief | null;
	message: string;
	attachments: IdeaAttachment[];
	created_at: string;
}

export interface IdeaSuggestionPageResponse {
	items: IdeaSuggestionResponse[];
	page: number;
	size: number;
	total: number;
}

export interface TZCreationContext {
	industry: string;
	note: string;
}

export interface TZCreationField {
	key: string;
	label: string;
	value: string;
	status: string;
	requirement_key?: string | null;
	confirmed?: boolean;
}

export interface TZCreationRequirementHint {
	text: string;
	requirement_text?: string;
	text_hash?: string;
	model?: string;
	generated_at?: string | null;
	cached?: boolean;
}

export interface TZCreationMessageItem {
	role: TZCreationMessageRole;
	content: string;
	created_at: string;
}

export interface TZCreationSessionCreateRequest {
	title?: string;
	mode: TZCreationMode;
	context?: Partial<TZCreationContext>;
}

export interface TZCreationSession {
	id: string;
	mode: TZCreationMode;
	title: string;
	context: TZCreationContext;
	source_tz_filename: string | null;
	draft_hierarchy: RequirementsHierarchy;
	fields: TZCreationField[];
	open_questions?: string[];
	requirement_hints?: Record<string, TZCreationRequirementHint>;
	status: TZCreationStatus;
	llm_model: string;
	messages_used: number;
	messages_limit: number;
	resulting_tz_analysis_id: string | null;
	created_at: string;
	messages: TZCreationMessageItem[];
}

export interface TZCreationSessionListItem {
	id: string;
	mode: TZCreationMode;
	title: string;
	status: TZCreationStatus;
	resulting_tz_analysis_id: string | null;
	created_at: string;
}

export interface TZCreationHistoryPageResponse {
	items: TZCreationSessionListItem[];
	page: number;
	size: number;
	has_more: boolean;
}

export interface TZCreationMessageRequest {
	message: string;
}

export interface TZCreationHierarchyUpdateRequest {
	draft_hierarchy: RequirementsHierarchy;
}

export interface TZCreationFieldsUpdateRequest {
	fields: TZCreationField[];
}

export interface TZCreationFinalizeResponse {
	tz_analysis_id: string;
}

export interface TZCreationExportRequest {
	title?: string;
	requirements_tz: RequirementsHierarchy;
}

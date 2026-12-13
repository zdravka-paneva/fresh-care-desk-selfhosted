// Shared constants (no secrets). Enums are identical to the DB CHECK constraints and the n8n workflows.
export const STATUSES = [
  "New",
  "Auto-answered",
  "Waiting for approval",
  "Approved & sent",
  "Rejected",
  "Manual review",
  "Closed",
] as const;
export type Status = (typeof STATUSES)[number];

export const DEPARTMENTS = [
  "Quality & missing items",
  "Delivery",
  "Subscription & account",
  "Billing & payments",
  "Other",
] as const;
export type Department = (typeof DEPARTMENTS)[number];

export const URGENCIES = ["High", "Medium", "Low"] as const;
export type Urgency = (typeof URGENCIES)[number];

/** Statuses staff may set directly from the dashboard (the others mean "an e-mail was sent" and go through n8n). */
export const STAFF_SETTABLE_STATUSES: Status[] = [
  "New",
  "Waiting for approval",
  "Manual review",
  "Rejected",
  "Closed",
];

/** A ticket is "open" while a human still has to act on it. */
export const CLOSED_STATUSES: Status[] = ["Auto-answered", "Approved & sent", "Rejected", "Closed"];

export const DELIVERY_RE = /^FB-\d{5}$/;
export const TICKET_RE = /^FCD-\d{6}$/;
export const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
export const PHOTO_PATH_RE = /^incoming\/[0-9a-f-]{36}\.(jpg|png|webp)$/;
export const MAX_PHOTO_BYTES = 5 * 1024 * 1024;

export type Ticket = {
  id: string;
  ticket_number: string;
  created_at: string;
  updated_at: string;
  delivery_number: string;
  customer_name: string;
  customer_email: string;
  message: string;
  photo_path: string | null;
  photo_description: string | null;
  language: string | null;
  department: Department | null;
  sentiment: "Positive" | "Neutral" | "Negative" | null;
  sentiment_strength: number | null;
  sentiment_confidence: number | null;
  urgency: Urgency;
  ai_summary: string | null;
  ai_draft_reply: string | null;
  final_reply: string | null;
  compensation_requested: boolean;
  compensation_eur: number | null;
  answer_found_in_kb: boolean | null;
  injection_detected: boolean;
  days_since_delivery: number | null;
  box_amount_eur: number | null;
  rule_applied: string | null;
  status: Status;
  status_reason: string;
  handled_by: string | null;
  approval_comment: string | null;
  reply_sent_at: string | null;
};

export const STATUS_BG: Record<Status, string> = {
  New: "Ново",
  "Auto-answered": "Автоматичен отговор",
  "Waiting for approval": "Чака одобрение",
  "Approved & sent": "Одобрено и изпратено",
  Rejected: "Отказано",
  "Manual review": "Ръчен преглед",
  Closed: "Затворено",
};

export const DEPARTMENT_BG: Record<Department, string> = {
  "Quality & missing items": "Качество и липси",
  Delivery: "Доставка",
  "Subscription & account": "Абонамент и профил",
  "Billing & payments": "Плащания",
  Other: "Друго",
};

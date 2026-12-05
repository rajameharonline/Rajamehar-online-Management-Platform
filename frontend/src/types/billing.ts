export type AdjustmentKind = 'discount' | 'credit_note' | 'late_fee' | 'waiver';

export interface Adjustment {
  id: string;
  customer: string;
  invoice: string;
  invoice_no: string;
  kind: AdjustmentKind;
  amount: string;
  reason: string;
  created_by: string;
  approved_by: string | null;
  approved_at: string | null;
  created_at: string;
}

export interface PayLink {
  id: string;
  invoice: string;
  created_by: string;
  created_at: string;
  expires_at: string;
  revoked_at: string | null;
  last_used_at: string | null;
  state: 'active' | 'expired' | 'revoked';
  url?: string;
}

/** What the unauthenticated /pay/:token page sees — no phone/address, nothing beyond the bill. */
export interface PublicInvoice {
  invoice_no: string;
  customer_name: string;
  customer_code: string;
  period_month: string;
  total: string;
  amount_due: string;
  status: string;
  expires_at: string;
}

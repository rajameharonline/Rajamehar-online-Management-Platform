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

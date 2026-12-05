/** Accounting types. Keep in sync with backend/apps/accounting/serializers.py. */
export type PaidVia = 'cash' | 'bank' | 'bkash';

export interface ExpenseCategory {
  id: number;
  name: string;
  is_active: boolean;
}

export interface Expense {
  id: string;
  category: number;
  category_name: string;
  amount: string;
  spent_on: string;
  paid_via: PaidVia;
  vendor: string;
  note: string;
  created_by: string;
  created_at: string;
  voided_at: string | null;
  voided_by: string | null;
  void_reason: string;
}

export interface CashClosing {
  id: number;
  cashier: string;
  business_date: string;
  cash_received: string;
  cash_expenses: string;
  expected_cash: string;
  counted_cash: string;
  difference: string;
  payments_count: number;
  note: string;
  closed_by: string;
  closed_at: string;
}

export interface CashSummary {
  cashier: string;
  business_date: string;
  cash_received: string;
  cash_expenses: string;
  expected_cash: string;
  payments_count: number;
  closing: CashClosing | null;
}

export interface PnlReport {
  start: string;
  end: string;
  revenue: { invoiced: string; vat: string; late_fees: string; credits: string; net: string };
  expenses: { total: string; by_category: { category: string; amount: string }[] };
  profit: string;
  cash: { collected: string; by_method: { method: string; amount: string; count: number }[]; expenses: string; net: string };
}

export interface DuesReport {
  as_of: string;
  total: string;
  customers_count: number;
  buckets: { not_due: string; d1_30: string; d31_60: string; d61_90: string; d90_plus: string };
  customers: {
    customer: string;
    customer_name: string;
    customer_code: string;
    due: string;
    invoices: number;
    oldest_days: number;
  }[];
}

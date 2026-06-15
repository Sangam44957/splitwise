export interface User {
  id: string;
  email: string;
  name: string;
  avatar_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface GroupMembership {
  id: string;
  user: User;
  joined_at: string;
  left_at: string | null;
  created_at: string;
}

export interface Group {
  id: string;
  name: string;
  description: string;
  currency: string;
  created_by: User;
  member_count: number;
  members: GroupMembership[];
  created_at: string;
  updated_at: string;
}

export interface ExpenseParticipant {
  id: string;
  user: User;
  share_value: number | null;
  calculated_amount: string;
  created_at: string;
}

export interface Expense {
  id: string;
  group: string;
  description: string;
  paid_by: User;
  total_amount: string;
  original_amount: string | null;
  original_currency: string;
  exchange_rate: string | null;
  split_type: 'equal' | 'unequal' | 'percentage' | 'share';
  expense_date: string;
  notes: string;
  is_deleted: boolean;
  participants: ExpenseParticipant[];
  created_by: User;
  created_at: string;
  updated_at: string;
}

export interface Settlement {
  id: string;
  group: string;
  paid_by: User;
  paid_to: User;
  amount: string;
  currency: string;
  settled_at: string;
  notes: string;
  created_by: User;
  created_at: string;
}

export interface BalanceEntry {
  user_id: string;
  user_name: string;
  balance: string;
}

export interface LedgerEntry {
  type: 'paid_for_others' | 'owes' | 'received' | 'sent';
  description: string;
  date: string;
  amount: string;
  expense_id?: string;
  settlement_id?: string;
  paid_by?: string;
  from?: string;
  to?: string;
  total_amount?: string;
  your_share?: string;
}

export interface SettlementSuggestion {
  from_id: string;
  from_name: string;
  to_id: string;
  to_name: string;
  amount: string;
}

export interface ImportJob {
  id: string;
  group: string;
  uploaded_by: User;
  file_name: string;
  status: 'pending' | 'processing' | 'needs_review' | 'completed' | 'failed';
  total_rows: number;
  imported_count: number;
  anomaly_count: number;
  rejected_count: number;
  started_at: string | null;
  completed_at: string | null;
  anomaly_summary: {
    total: number;
    pending: number;
    approved: number;
    rejected: number;
    by_severity: { HIGH: number; MEDIUM: number; LOW: number };
  };
  created_at: string;
}

export interface ImportAnomaly {
  id: string;
  row_number: number;
  severity: 'HIGH' | 'MEDIUM' | 'LOW';
  anomaly_type: string;
  raw_row: Record<string, string>;
  suggested_action: string;
  approved_action: string;
  resolution_notes: string;
  resolved_by: User | null;
  resolved_at: string | null;
  status: 'pending' | 'approved' | 'rejected' | 'edited';
  details: Record<string, unknown>;
  created_at: string;
}

export interface ActivityLog {
  id: string;
  actor: User;
  action: string;
  target_id: string;
  target_type: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ExchangeRate {
  id: string;
  from_currency: string;
  to_currency: string;
  rate: string;
  effective_date: string;
  source: string;
}

// API response envelope (Section 11.4)
export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message: string | null;
  errors: Record<string, string[]> | null;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface LoginResponse {
  user: User;
  tokens: AuthTokens;
}

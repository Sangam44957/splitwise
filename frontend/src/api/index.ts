/**
 * API functions for all backend endpoints.
 * Reference: AI_CONTEXT.md Section 11.3
 */
import api from './client';
import type {
  ApiResponse, LoginResponse, User, Group, Expense,
  Settlement, BalanceEntry, LedgerEntry, SettlementSuggestion,
  ImportJob, ImportAnomaly, ActivityLog, ExchangeRate,
} from '@/types';

// ── Auth ────────────────────────────────────────────────────────────────────

export const authApi = {
  register: (data: { email: string; name: string; password: string }) =>
    api.post<ApiResponse<LoginResponse>>('/auth/register/', data),

  login: (data: { email: string; password: string }) =>
    api.post<ApiResponse<LoginResponse>>('/auth/login/', data),

  logout: (refresh: string) =>
    api.post<ApiResponse<null>>('/auth/logout/', { refresh }),

  getMe: () =>
    api.get<ApiResponse<User>>('/auth/me/'),

  updateMe: (data: Partial<User>) =>
    api.patch<ApiResponse<User>>('/auth/me/', data),
};

// ── Groups ──────────────────────────────────────────────────────────────────

export const groupsApi = {
  list: () =>
    api.get<ApiResponse<Group[]>>('/groups/'),

  create: (data: { name: string; description?: string; currency?: string }) =>
    api.post<ApiResponse<Group>>('/groups/', data),

  get: (id: string) =>
    api.get<ApiResponse<Group>>(`/groups/${id}/`),

  update: (id: string, data: Partial<Group>) =>
    api.patch<ApiResponse<Group>>(`/groups/${id}/`, data),

  delete: (id: string) =>
    api.delete<ApiResponse<null>>(`/groups/${id}/`),

  addMember: (groupId: string, data: { user_id: string; joined_at: string }) =>
    api.post(`/groups/${groupId}/members/`, data),

  updateMember: (groupId: string, userId: string, data: { left_at: string }) =>
    api.patch(`/groups/${groupId}/members/${userId}/`, data),

  removeMember: (groupId: string, userId: string) =>
    api.delete(`/groups/${groupId}/members/${userId}/`),

  getActivity: (groupId: string) =>
    api.get<ApiResponse<ActivityLog[]>>(`/groups/${groupId}/activity/`),
};

// ── Expenses ────────────────────────────────────────────────────────────────

export const expensesApi = {
  list: (groupId: string) =>
    api.get<ApiResponse<Expense[]>>(`/groups/${groupId}/expenses/`),

  create: (groupId: string, data: Record<string, unknown>) =>
    api.post<ApiResponse<Expense>>(`/groups/${groupId}/expenses/`, data),

  get: (groupId: string, expenseId: string) =>
    api.get<ApiResponse<Expense>>(`/groups/${groupId}/expenses/${expenseId}/`),

  update: (groupId: string, expenseId: string, data: Record<string, unknown>) =>
    api.patch<ApiResponse<Expense>>(`/groups/${groupId}/expenses/${expenseId}/`, data),

  delete: (groupId: string, expenseId: string) =>
    api.delete(`/groups/${groupId}/expenses/${expenseId}/`),
};

// ── Settlements ─────────────────────────────────────────────────────────────

export const settlementsApi = {
  list: (groupId: string) =>
    api.get<ApiResponse<Settlement[]>>(`/groups/${groupId}/settlements/`),

  create: (groupId: string, data: Record<string, unknown>) =>
    api.post<ApiResponse<Settlement>>(`/groups/${groupId}/settlements/`, data),

  delete: (groupId: string, settlementId: string) =>
    api.delete(`/groups/${groupId}/settlements/${settlementId}/`),

  suggest: (groupId: string) =>
    api.get<ApiResponse<SettlementSuggestion[]>>(`/groups/${groupId}/settlements/suggest/`),
};

// ── Balances ────────────────────────────────────────────────────────────────

export const balancesApi = {
  getAll: (groupId: string) =>
    api.get<ApiResponse<BalanceEntry[]>>(`/groups/${groupId}/balances/`),

  getUser: (groupId: string, userId: string) =>
    api.get<ApiResponse<{ user_id: string; balance: string }>>(`/groups/${groupId}/balances/${userId}/`),

  explain: (groupId: string, userId: string) =>
    api.get<ApiResponse<{ user_id: string; net_balance: string; entries: LedgerEntry[] }>>(
      `/groups/${groupId}/balances/${userId}/explain/`
    ),
};

// ── Imports ─────────────────────────────────────────────────────────────────

export const importsApi = {
  upload: (groupId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('group_id', groupId);
    return api.post<ApiResponse<ImportJob>>('/imports/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  getJob: (jobId: string) =>
    api.get<ApiResponse<ImportJob>>(`/imports/${jobId}/`),

  getAnomalies: (jobId: string, filters?: { status?: string; severity?: string }) =>
    api.get<ApiResponse<ImportAnomaly[]>>(`/imports/${jobId}/anomalies/`, { params: filters }),

  resolveAnomaly: (jobId: string, anomalyId: string, data: {
    action: string; approved_action?: string; resolution_notes?: string;
  }) =>
    api.patch<ApiResponse<ImportAnomaly>>(`/imports/${jobId}/anomalies/${anomalyId}/`, data),

  execute: (jobId: string) =>
    api.post<ApiResponse<ImportJob>>(`/imports/${jobId}/execute/`),

  getReport: (jobId: string) =>
    api.get<ApiResponse<Record<string, unknown>>>(`/imports/${jobId}/report/`),

  downloadReport: (jobId: string) =>
    api.get(`/imports/${jobId}/report/download/`, { responseType: 'blob' }),
};

// ── Exchange Rates ──────────────────────────────────────────────────────────

export const exchangeRatesApi = {
  list: () =>
    api.get<ApiResponse<ExchangeRate[]>>('/exchange-rates/'),
};

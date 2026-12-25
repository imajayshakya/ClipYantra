'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

export type SecurityAuditEventType =
  | 'auth_failure'
  | 'rate_limit_hit'
  | 'suspicious_activity'
  | 'login_success'
  | 'login_attempt'
  | 'permission_denied'
  | 'data_export'
  | 'data_deletion'
  | 'api_key_used'
  | 'token_refresh'
  | 'csrf_validation_failed';

export type SecurityAuditSeverity = 'info' | 'warning' | 'error' | 'critical';

export interface SecurityAuditLogEntry {
  id: string;
  workspace_id: string;
  actor_user_id: string | null;
  event_type: SecurityAuditEventType;
  severity: SecurityAuditSeverity;
  ip_address: string | null;
  user_agent: string | null;
  endpoint: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface SecurityAuditLogListResponse {
  items: SecurityAuditLogEntry[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface SecurityAuditLogCreate {
  event_type: SecurityAuditEventType;
  severity: SecurityAuditSeverity;
  ip_address?: string | null;
  user_agent?: string | null;
  endpoint?: string | null;
  details?: Record<string, unknown> | null;
}

export const securityAuditKeys = {
  all: ['security-audit'] as const,
  logs: () => [...securityAuditKeys.all, 'logs'] as const,
};

const securityAuditApi = {
  listLogs: async (params?: {
    page?: number;
    page_size?: number;
    event_type?: string;
    severity?: string;
  }): Promise<SecurityAuditLogListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    if (params?.event_type) searchParams.set('event_type', params.event_type);
    if (params?.severity) searchParams.set('severity', params.severity);
    const url = `/api/v1/security-audit/logs${
      searchParams.toString() ? '?' + searchParams.toString() : ''
    }`;
    return api.get<SecurityAuditLogListResponse>(url);
  },

  createLog: async (data: SecurityAuditLogCreate): Promise<SecurityAuditLogEntry> => {
    return api.post<SecurityAuditLogEntry>('/api/v1/security-audit/logs', data);
  },
};

// Hooks
export function useSecurityAudit(params?: {
  page?: number;
  page_size?: number;
  event_type?: string;
  severity?: string;
}) {
  return useQuery({
    queryKey: [...securityAuditKeys.logs(), JSON.stringify(params ?? {})],
    queryFn: () => securityAuditApi.listLogs(params),
    staleTime: 30000,
  });
}

export function useCreateSecurityAuditLog() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: SecurityAuditLogCreate) =>
      securityAuditApi.createLog(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityAuditKeys.logs() });
    },
  });
}

export default {
  useSecurityAudit,
  useCreateSecurityAuditLog,
  securityAuditKeys,
};

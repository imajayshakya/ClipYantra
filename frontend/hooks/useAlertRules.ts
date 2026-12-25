'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

export interface AlertRule {
  id: string;
  workspace_id: string;
  name: string;
  description?: string | null;
  metric: string;
  condition: string;
  threshold: number;
  severity: string;
  enabled: boolean;
  notification_channels?: string | null;
  created_at: string;
  updated_at: string;
}

export interface AlertRuleCreate {
  name: string;
  description?: string | null;
  metric: string;
  condition: string;
  threshold: number;
  severity?: string;
  enabled?: boolean;
  notification_channels?: string | null;
}

export interface AlertRuleUpdate {
  name?: string;
  description?: string | null;
  metric?: string;
  condition?: string;
  threshold?: number;
  severity?: string;
  enabled?: boolean;
  notification_channels?: string | null;
}

export interface AlertRuleListResponse {
  items: AlertRule[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export const alertRuleKeys = {
  all: ['alert-rules'] as const,
  list: () => [...alertRuleKeys.all, 'list'] as const,
  detail: (id: string) => [...alertRuleKeys.list(), id] as const,
};

const alertRuleApi = {
  listAlertRules: async (params?: {
    enabled_only?: boolean;
    page?: number;
    page_size?: number;
  }): Promise<AlertRule[]> => {
    const searchParams = new URLSearchParams();
    if (params?.enabled_only) searchParams.set('enabled_only', 'true');
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    const url = `/api/v1/monitoring/alert-rules${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get<AlertRule[]>(url);
  },

  getAlertRule: async (ruleId: string): Promise<AlertRule> => {
    return api.get<AlertRule>(`/api/v1/monitoring/alert-rules/${ruleId}`);
  },

  createAlertRule: async (data: AlertRuleCreate): Promise<AlertRule> => {
    return api.post<AlertRule>('/api/v1/monitoring/alert-rules', data);
  },

  updateAlertRule: async (ruleId: string, data: AlertRuleUpdate): Promise<AlertRule> => {
    return api.put<AlertRule>(`/api/v1/monitoring/alert-rules/${ruleId}`, data);
  },

  deleteAlertRule: async (ruleId: string): Promise<void> => {
    await api.delete(`/api/v1/monitoring/alert-rules/${ruleId}`);
  },
};

// Hooks
export function useAlertRules(params?: { enabled_only?: boolean }) {
  return useQuery({
    queryKey: [...alertRuleKeys.list(), JSON.stringify(params ?? {})],
    queryFn: () => alertRuleApi.listAlertRules(params),
    staleTime: 30000,
  });
}

export function useAlertRule(ruleId: string | null) {
  return useQuery({
    queryKey: alertRuleKeys.detail(ruleId ?? ''),
    queryFn: () => alertRuleApi.getAlertRule(ruleId ?? ''),
    enabled: !!ruleId,
    staleTime: 30000,
  });
}

export function useCreateAlertRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: AlertRuleCreate) => alertRuleApi.createAlertRule(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: alertRuleKeys.list() });
    },
  });
}

export function useUpdateAlertRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ ruleId, data }: { ruleId: string; data: AlertRuleUpdate }) =>
      alertRuleApi.updateAlertRule(ruleId, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: alertRuleKeys.list() });
      queryClient.invalidateQueries({ queryKey: alertRuleKeys.detail(variables.ruleId) });
    },
  });
}

export function useDeleteAlertRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (ruleId: string) => alertRuleApi.deleteAlertRule(ruleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: alertRuleKeys.list() });
    },
  });
}

export default {
  useAlertRules,
  useAlertRule,
  useCreateAlertRule,
  useUpdateAlertRule,
  useDeleteAlertRule,
  alertRuleKeys,
};

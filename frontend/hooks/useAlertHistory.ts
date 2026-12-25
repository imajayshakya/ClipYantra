'use client';

import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

export interface AlertTrigger {
  id: string;
  rule_id: string;
  workspace_id: string;
  metric_value: number;
  fired_at: string;
}

export interface AlertTriggerListResponse {
  items: AlertTrigger[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export const alertTriggerKeys = {
  all: ['alert-triggers'] as const,
  list: () => [...alertTriggerKeys.all, 'list'] as const,
};

const alertTriggerApi = {
  listAlertTriggers: async (params?: {
    rule_id?: string;
    limit?: number;
    page?: number;
    page_size?: number;
  }): Promise<AlertTrigger[]> => {
    const searchParams = new URLSearchParams();
    if (params?.rule_id) searchParams.set('rule_id', params.rule_id);
    if (params?.limit) searchParams.set('limit', String(params.limit));
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    const url = `/api/v1/monitoring/alert-triggers${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get<AlertTrigger[]>(url);
  },
};

// Hook
export function useAlertHistory(params?: { rule_id?: string; limit?: number }) {
  return useQuery({
    queryKey: [...alertTriggerKeys.list(), JSON.stringify(params ?? {})],
    queryFn: () => alertTriggerApi.listAlertTriggers(params),
    staleTime: 30000,
  });
}

export default {
  useAlertHistory,
  alertTriggerKeys,
};

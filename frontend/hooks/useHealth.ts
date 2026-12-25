'use client';

import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

export interface ComponentStatus {
  status: string; // healthy | degraded | unavailable
  detail?: string | null;
}

export interface HealthResponse {
  status: string; // healthy | degraded | unavailable
  service: string;
  version: string;
  components: Record<string, ComponentStatus>;
}

export const healthKeys = {
  all: ['health'] as const,
  detail: () => [...healthKeys.all, 'detail'] as const,
};

const healthApi = {
  getHealth: async (): Promise<HealthResponse> => {
    return api.get<HealthResponse>('/api/v1/monitoring/health');
  },
};

// Hook
export function useHealth() {
  return useQuery({
    queryKey: healthKeys.detail(),
    queryFn: () => healthApi.getHealth(),
    staleTime: 30000,
    refetchInterval: 30000,
  });
}

export default {
  useHealth,
  healthKeys,
};

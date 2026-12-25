'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, endpoints } from '@/lib/api';

export interface FallbackPolicy {
  id: string;
  workspace_id: string;
  enabled: boolean;
  provider_chain: string[];
  max_attempts: number;
  retry_delay_ms: number;
  created_at: string;
  updated_at: string;
}

export interface FallbackPolicyRequest {
  enabled: boolean;
  provider_chain: string[];
  max_attempts: number;
  retry_delay_ms: number;
}

export interface FallbackHistoryItem {
  id: string;
  transcript_id: string;
  attempt_index: number;
  provider: string;
  error_code: string | null;
  timestamp: string;
  outcome: string;
  error_message: string | null;
}

export interface FallbackHistoryListResponse {
  items: FallbackHistoryItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export const fallbackKeys = {
  all: ['transcription-fallback'] as const,
  policy: (mediaAssetId: string) => [...fallbackKeys.all, 'policy', mediaAssetId] as const,
  history: (transcriptId: string) => [...fallbackKeys.all, 'history', transcriptId] as const,
};

const fallbackApi = {
  getFallbackPolicy: async (mediaAssetId: string): Promise<FallbackPolicy> => {
    return api.get<FallbackPolicy>(endpoints.transcripts.fallbackPolicy(mediaAssetId));
  },

  updateFallbackPolicy: async (
    mediaAssetId: string,
    data: FallbackPolicyRequest
  ): Promise<FallbackPolicy> => {
    return api.patch<FallbackPolicy>(endpoints.transcripts.fallbackPolicy(mediaAssetId), data);
  },

  getFallbackHistory: async (transcriptId: string): Promise<FallbackHistoryListResponse> => {
    return api.get<FallbackHistoryListResponse>(
      endpoints.transcripts.fallbackHistory(transcriptId)
    );
  },
};

export function useFallbackPolicy(mediaAssetId: string | null) {
  return useQuery({
    queryKey: fallbackKeys.policy(mediaAssetId ?? ''),
    queryFn: () => fallbackApi.getFallbackPolicy(mediaAssetId ?? ''),
    enabled: !!mediaAssetId,
    staleTime: 30000,
  });
}

export function useUpdateFallbackPolicy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ mediaAssetId, data }: { mediaAssetId: string; data: FallbackPolicyRequest }) =>
      fallbackApi.updateFallbackPolicy(mediaAssetId, data),
  });
}

export function useFallbackHistory(transcriptId: string | null) {
  return useQuery({
    queryKey: fallbackKeys.history(transcriptId ?? ''),
    queryFn: () => fallbackApi.getFallbackHistory(transcriptId ?? ''),
    enabled: !!transcriptId,
    staleTime: 30000,
  });
}

export default {
  useFallbackPolicy,
  useUpdateFallbackPolicy,
  useFallbackHistory,
  fallbackKeys,
};

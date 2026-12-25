'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

export type AnalyticsPlatform = 'youtube' | 'instagram' | 'facebook' | 'tiktok';
export type AnalyticsMetricType =
  'views' | 'engagement' | 'likes' | 'shares' | 'comments' | 'reach';
export type AnalyticsDimension =
  'platform' | 'hook_style' | 'duration_bucket' | 'format' | 'provider' | 'schedule_slot';
export type AnalyticsCategory =
  | 'category'
  | 'hook_style'
  | 'duration_bucket'
  | 'format'
  | 'provider'
  | 'schedule_slot'
  | 'platform';

export interface AnalyticsSnapshot {
  id: string;
  workspace_id: string;
  post_id: string | null;
  candidate_id: string | null;
  source_id: string | null;
  platform: AnalyticsPlatform;
  metric_type: AnalyticsMetricType;
  metric_value: number;
  recorded_at: string;
  snapshot_date: string;
  created_at: string;
}

export interface AnalyticsSnapshotCreate {
  post_id?: string | null;
  candidate_id?: string | null;
  source_id?: string | null;
  platform: AnalyticsPlatform;
  metric_type: AnalyticsMetricType;
  metric_value: number;
  recorded_at: string;
}

export interface AnalyticsSnapshotListResponse {
  items: AnalyticsSnapshot[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface AnalyticsComparisonResponse {
  metric_type: AnalyticsMetricType;
  dimension: AnalyticsDimension;
  recorded_from: string | null;
  recorded_to: string | null;
  breakdown: Array<{
    dimension_value: string | null;
    sample_count: number;
    avg_value: number;
    min_value: number;
    max_value: number;
  }>;
}

export interface AnalyticsRecommendation {
  id: string;
  workspace_id: string;
  category: AnalyticsCategory;
  hook_style: string | null;
  duration_bucket: string | null;
  format: string | null;
  provider: string | null;
  schedule_slot: string | null;
  avg_views: number | null;
  avg_engagement: number | null;
  confidence_score: number;
  sample_count: number;
  generated_at: string;
  valid_until: string | null;
}

export interface AnalyticsRecommendationListResponse {
  items: AnalyticsRecommendation[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface GenerateRecommendationsRequest {
  category: AnalyticsCategory;
  metric_type?: AnalyticsMetricType;
}

export interface GenerateRecommendationsResponse {
  generated_count: number;
  category: AnalyticsCategory;
  metric_type: AnalyticsMetricType;
  signal_disclaimer: string;
}

export const analyticsKeys = {
  all: ['analytics'] as const,
  snapshots: () => [...analyticsKeys.all, 'snapshots'] as const,
  snapshot: (id: string) => [...analyticsKeys.snapshots(), id] as const,
  compare: () => [...analyticsKeys.all, 'compare'] as const,
  recommendations: () => [...analyticsKeys.all, 'recommendations'] as const,
};

// API functions
const analyticsApi = {
  listSnapshots: async (params?: {
    page?: number;
    page_size?: number;
    platform?: string;
    metric_type?: string;
    post_id?: string;
    candidate_id?: string;
    source_id?: string;
    recorded_from?: string;
    recorded_to?: string;
  }): Promise<AnalyticsSnapshotListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    if (params?.platform) searchParams.set('platform', params.platform);
    if (params?.metric_type) searchParams.set('metric_type', params.metric_type);
    if (params?.post_id) searchParams.set('post_id', params.post_id);
    if (params?.candidate_id) searchParams.set('candidate_id', params.candidate_id);
    if (params?.source_id) searchParams.set('source_id', params.source_id);
    if (params?.recorded_from) searchParams.set('recorded_from', params.recorded_from);
    if (params?.recorded_to) searchParams.set('recorded_to', params.recorded_to);
    const analyticsUrl = `/api/v1/analytics/snapshots${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get(analyticsUrl);
  },

  createSnapshot: async (data: AnalyticsSnapshotCreate): Promise<AnalyticsSnapshot> => {
    return api.post('/api/v1/analytics/snapshots', data);
  },

  getSnapshot: async (id: string): Promise<AnalyticsSnapshot> => {
    return api.get(`/api/v1/analytics/snapshots/${id}`);
  },

  comparePerformance: async (params: {
    metric_type: AnalyticsMetricType;
    dimension: AnalyticsDimension;
    recorded_from?: string;
    recorded_to?: string;
  }): Promise<AnalyticsComparisonResponse> => {
    const searchParams = new URLSearchParams();
    searchParams.set('metric_type', params.metric_type);
    searchParams.set('dimension', params.dimension);
    if (params.recorded_from) searchParams.set('recorded_from', params.recorded_from);
    if (params.recorded_to) searchParams.set('recorded_to', params.recorded_to);
    const url = `/api/v1/analytics/compare?${searchParams.toString()}`;
    return api.get(url);
  },

  listRecommendations: async (params?: {
    page?: number;
    page_size?: number;
    category?: string;
  }): Promise<AnalyticsRecommendationListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', String(params.page));
    if (params?.page_size) searchParams.set('page_size', String(params.page_size));
    if (params?.category) searchParams.set('category', params.category);
    const url = `/api/v1/analytics/recommendations${searchParams.toString() ? '?' + searchParams.toString() : ''}`;
    return api.get(url);
  },

  generateRecommendations: async (
    data: GenerateRecommendationsRequest
  ): Promise<GenerateRecommendationsResponse> => {
    return api.post('/api/v1/analytics/recommendations/generate', data);
  },
};

// Hooks
export function useSnapshots(params?: {
  page?: number;
  page_size?: number;
  platform?: string;
  metric_type?: string;
  post_id?: string;
  candidate_id?: string;
  source_id?: string;
  recorded_from?: string;
  recorded_to?: string;
}) {
  return useQuery({
    queryKey: [...analyticsKeys.snapshots(), JSON.stringify(params ?? {})],
    queryFn: () => analyticsApi.listSnapshots(params),
    staleTime: 30000,
  });
}

export function useSnapshot(id: string | null) {
  return useQuery({
    queryKey: analyticsKeys.snapshot(id ?? ''),
    queryFn: () => analyticsApi.getSnapshot(id ?? ''),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useCreateSnapshot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: AnalyticsSnapshotCreate) => analyticsApi.createSnapshot(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: analyticsKeys.snapshots() });
    },
  });
}

export function useComparePerformance() {
  return useMutation({
    mutationFn: (params: {
      metric_type: AnalyticsMetricType;
      dimension: AnalyticsDimension;
      recorded_from?: string;
      recorded_to?: string;
    }) => analyticsApi.comparePerformance(params),
  });
}

export function useRecommendations(params?: {
  page?: number;
  page_size?: number;
  category?: string;
}) {
  return useQuery({
    queryKey: [...analyticsKeys.recommendations(), JSON.stringify(params ?? {})],
    queryFn: () => analyticsApi.listRecommendations(params),
    staleTime: 30000,
  });
}

export function useGenerateRecommendations() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: GenerateRecommendationsRequest) =>
      analyticsApi.generateRecommendations(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: analyticsKeys.recommendations() });
    },
  });
}

export default {
  useSnapshots,
  useSnapshot,
  useCreateSnapshot,
  useComparePerformance,
  useRecommendations,
  useGenerateRecommendations,
  analyticsKeys,
};

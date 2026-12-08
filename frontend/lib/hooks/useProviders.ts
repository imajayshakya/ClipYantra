/** React Query hooks for provider data fetching. */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { endpoints } from '@/lib/api';
import type {
  ProvidersListResponse,
  HealthCheckAllResponse,
  UserPreferencesResponse,
  UserPreferencesRequest,
  ProviderWithMeta,
  SourceGroup,
} from '@/types/providers';
import { getSourceFromProviderId, SOURCE_ORDER } from '@/types/providers';

// Query keys
export const providerKeys = {
  all: ['providers'] as const,
  list: () => [...providerKeys.all, 'list'] as const,
  health: () => [...providerKeys.all, 'health'] as const,
  preferences: () => ['user', 'preferences'] as const,
};

/** Fetch all evaluation providers with capabilities. */
export function useProviders() {
  return useQuery({
    queryKey: providerKeys.list(),
    queryFn: async () => {
      const response = await api.get<ProvidersListResponse>(endpoints.providers.evaluation);
      return response;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/** Fetch health status for all providers (auto-refreshes every 30s). */
export function useProviderHealth() {
  return useQuery({
    queryKey: providerKeys.health(),
    queryFn: async () => {
      const response = await api.get<HealthCheckAllResponse>(endpoints.providers.evaluationHealth);
      return response;
    },
    refetchInterval: 30 * 1000, // 30 seconds
    staleTime: 10 * 1000, // 10 seconds
  });
}

/** Fetch user preferences (default provider). */
export function useUserPreferences() {
  return useQuery({
    queryKey: providerKeys.preferences(),
    queryFn: async () => {
      const response = await api.get<UserPreferencesResponse>(endpoints.users.preferences);
      return response;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/** Update user preferences (default provider). */
export function useUpdateUserPreferences() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (request: UserPreferencesRequest) => {
      const response = await api.patch<UserPreferencesResponse>(
        endpoints.users.preferences,
        request
      );
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: providerKeys.preferences() });
    },
  });
}

/** Combined hook: providers + health + preferences merged into UI-ready format. */
export function useProvidersWithMeta() {
  const {
    data: providersData,
    isLoading: providersLoading,
    error: providersError,
  } = useProviders();
  const { data: healthData, isLoading: healthLoading } = useProviderHealth();
  const { data: preferencesData } = useUserPreferences();

  // Merge health into providers
  const providersWithHealth: ProviderWithMeta[] =
    providersData?.providers.map((p) => {
      const providerId = p.model_id;
      // Backend health uses provider_id which includes source prefix (e.g., 'azure/gpt-4o-mini')
      // We need to match by finding the health entry that matches
      const healthEntry = healthData?.providers.find(
        (h) => h.provider_id === providerId || h.provider_id.includes(providerId)
      );

      let health: 'healthy' | 'degraded' | 'unavailable' | 'unknown' = 'unknown';
      if (healthEntry) {
        health = healthEntry.healthy ? 'healthy' : 'unavailable';
      }

      return {
        ...p,
        source: getSourceFromProviderId(providerId),
        health,
        isDefault: preferencesData?.default_evaluation_provider === providerId,
      };
    }) ?? [];

  // Sort by source order
  const sortedProviders = [...providersWithHealth].sort((a, b) => {
    const orderA = SOURCE_ORDER.indexOf(a.source);
    const orderB = SOURCE_ORDER.indexOf(b.source);
    return orderA - orderB;
  });

  return {
    providers: sortedProviders,
    isLoading: providersLoading || healthLoading,
    error: providersError,
    defaultProviderId: preferencesData?.default_evaluation_provider ?? null,
  };
}

'use client';

import { useState } from 'react';
import { Loader2, AlertCircle, Info, Brain, type LucideIcon } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { ProviderGroup } from './ProviderGroup';
import { HealthIndicator } from './HealthIndicator';
import { SourceBadge } from './SourceBadge';
import { useProvidersWithMeta, useUpdateUserPreferences } from '@/lib/hooks/useProviders';
import type { ProviderWithMeta, SourceGroup } from '@/types/providers';
import { SOURCE_ORDER } from '@/types/providers';

const EMPTY_STATE_ICONS: Record<string, LucideIcon> = {
  default: Brain,
};

function SkeletonCard() {
  return (
    <div className="border-border-default animate-pulse rounded-xl border bg-surface-50/50 p-4 dark:bg-surface-900/30">
      <div className="mb-4 flex items-start justify-between gap-3">
        <div className="h-5 w-24 rounded bg-surface-200 dark:bg-surface-700" />
        <div className="h-5 w-20 rounded-full bg-surface-200 dark:bg-surface-700" />
      </div>
      <div className="mb-3 h-4 w-32 rounded bg-surface-200 dark:bg-surface-700" />
      <div className="mb-4 grid gap-3 sm:grid-cols-2">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="h-4 w-full rounded bg-surface-200 dark:bg-surface-700" />
        ))}
      </div>
      <div className="mb-4 flex flex-wrap gap-2">
        {[...Array(3)].map((_, i) => (
          <div key={i} className="h-5 w-24 rounded-full bg-surface-200 dark:bg-surface-700" />
        ))}
      </div>
    </div>
  );
}

function LoadingState() {
  return (
    <div className="space-y-6" role="status" aria-label="Loading providers">
      <div className="flex items-center gap-3">
        <Loader2 className="h-6 w-6 animate-spin text-brand-600" aria-hidden="true" />
        <span className="text-heading-md font-semibold text-text-primary">
          Loading providers...
        </span>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[...Array(6)].map((_, i) => (
          <SkeletonCard key={i} />
        ))}
      </div>
    </div>
  );
}

function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="rounded-xl border border-error/20 bg-error/5 p-6 text-center" role="alert">
      <AlertCircle className="mx-auto h-10 w-10 text-error" aria-hidden="true" />
      <h3 className="mt-4 text-heading-md font-semibold text-error">Failed to load providers</h3>
      <p className="mt-2 text-body-md text-text-secondary">{message}</p>
      <Button
        variant="primary"
        onClick={onRetry}
        className="mt-4"
        aria-label="Retry loading providers"
      >
        <Loader2 className="h-4 w-4" aria-hidden="true" />
        <span>Retry</span>
      </Button>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="border-border-default rounded-xl border-2 border-dashed bg-surface-50/50 p-8 text-center dark:bg-surface-900/30">
      <Brain className="mx-auto h-12 w-12 text-text-muted" aria-hidden="true" />
      <h3 className="mt-4 text-heading-md font-semibold text-text-primary">
        No providers available
      </h3>
      <p className="mt-2 text-body-md text-text-secondary">
        No AI evaluation providers are configured. Please check your environment variables or
        contact your administrator.
      </p>
      <div className="mt-4 text-body-sm text-text-muted">
        Required: At least one of GOOGLE_AI_API_KEY, OPENAI_API_KEY, AZURE_OPENAI_API_KEY, or Vertex
        AI credentials
      </div>
    </div>
  );
}

function ProviderLegend() {
  const healthItems = [
    { status: 'healthy' as const, label: 'Healthy' },
    { status: 'degraded' as const, label: 'Degraded' },
    { status: 'unavailable' as const, label: 'Unavailable' },
  ];

  return (
    <div className="border-border-default rounded-lg border bg-surface-50 p-4 dark:bg-surface-900/30">
      <h4 className="mb-3 text-body-sm font-semibold text-text-primary">Health Status</h4>
      <div className="flex flex-wrap items-center gap-4 text-body-sm">
        {healthItems.map(({ status, label }) => (
          <div key={status} className="flex items-center gap-1.5">
            <HealthIndicator status={status} showLabel />
            <span className="text-text-secondary">{label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AIProvidersTab() {
  const [isSaving, setIsSaving] = useState(false);

  const { providers, isLoading, error, defaultProviderId } = useProvidersWithMeta();

  const updatePreferences = useUpdateUserPreferences();

  const handleSelectProvider = async (providerId: string) => {
    setIsSaving(true);
    try {
      await updatePreferences.mutateAsync({ default_evaluation_provider: providerId });
    } catch (err) {
      console.error('Failed to update default provider:', err);
      // Could show toast here
    } finally {
      setIsSaving(false);
    }
  };

  const handleRetry = () => {
    // React Query will refetch automatically when we invalidate
    window.location.reload();
  };

  // Group providers by source
  const providersBySource = providers.reduce(
    (acc, provider) => {
      const source = provider.source;
      if (!acc[source]) acc[source] = [];
      acc[source].push(provider);
      return acc;
    },
    {} as Record<SourceGroup, ProviderWithMeta[]>
  );

  // Sort sources by SOURCE_ORDER
  const sortedSources = SOURCE_ORDER.filter(
    (source) => providersBySource[source] && providersBySource[source].length > 0
  );

  if (isLoading) {
    return <LoadingState />;
  }

  if (error) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : 'Unknown error occurred'}
        onRetry={handleRetry}
      />
    );
  }

  if (providers.length === 0) {
    return <EmptyState />;
  }

  return (
    <div className="max-w-6xl space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-3">
          <Brain className="h-7 w-7 text-brand-600" aria-hidden="true" />
          <div>
            <h2 className="text-display-sm font-bold text-text-primary">AI Providers</h2>
            <p className="mt-1 text-body-md text-text-secondary">
              Choose your default AI model for clip evaluation. Providers are grouped by source.
              Health status updates automatically every 30 seconds.
            </p>
          </div>
        </div>

        {/* Legend */}
        <ProviderLegend />
      </div>

      {/* Provider cards grouped by source */}
      <div className="space-y-8" role="radiogroup" aria-label="AI evaluation providers">
        {sortedSources.map((source) => (
          <ProviderGroup
            key={source}
            providers={providersBySource[source]}
            selectedProviderId={defaultProviderId}
            onSelect={handleSelectProvider}
            disabled={isSaving}
          />
        ))}
      </div>

      {/* Save indicator */}
      {isSaving && (
        <div className="animate-in slide-in-from-bottom-4 fixed bottom-4 right-4 z-50 flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-white shadow-lg">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          <span className="font-medium">Saving default provider...</span>
        </div>
      )}
    </div>
  );
}

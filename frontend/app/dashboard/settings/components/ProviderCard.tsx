'use client';

import { cn } from '@/lib/utils';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Check, Sparkles, Zap, Globe, Database, type LucideIcon } from 'lucide-react';
import { HealthIndicator } from './HealthIndicator';
import { SourceBadge } from './SourceBadge';
import type { ProviderWithMeta } from '@/types/providers';
import { formatTokens, formatCost } from '@/types/providers';

interface ProviderCardProps {
  provider: ProviderWithMeta;
  selectedProviderId: string | null;
  onSelect: (providerId: string) => void;
  disabled?: boolean;
}

const MODALITY_ICONS: Record<string, LucideIcon> = {
  text: Database,
  image: Sparkles,
  video: Zap,
  audio: Globe,
};

const MODALITY_LABELS: Record<string, string> = {
  text: 'Text',
  image: 'Image',
  video: 'Video',
  audio: 'Audio',
};

export function ProviderCard({
  provider,
  selectedProviderId,
  onSelect,
  disabled = false,
}: ProviderCardProps) {
  const isSelected = selectedProviderId === provider.model_id;
  const isHealthy = provider.health === 'healthy';
  const canSelect = !disabled && isHealthy;

  return (
    <div
      className={cn(
        'relative rounded-xl border p-4 transition-all',
        isSelected
          ? 'border-brand-500 bg-brand-50/50 shadow-lg dark:bg-brand-900/20'
          : 'border-border-default bg-surface-50/50 hover:border-brand-300/50 dark:bg-surface-900/30 dark:hover:border-brand-700/50',
        !canSelect && 'cursor-not-allowed opacity-60'
      )}
      role="radio"
      aria-checked={isSelected}
      aria-disabled={!canSelect}
      tabIndex={canSelect ? 0 : -1}
      onKeyDown={(e) => {
        if ((e.key === 'Enter' || e.key === ' ') && canSelect) {
          e.preventDefault();
          onSelect(provider.model_id);
        }
      }}
      onClick={() => canSelect && onSelect(provider.model_id)}
    >
      {/* Selection indicator */}
      <div className="absolute right-3 top-3">
        <RadioGroup
          value={selectedProviderId}
          onValueChange={onSelect}
          disabled={!canSelect}
          className="sr-only"
        >
          <RadioGroupItem value={provider.model_id} />
        </RadioGroup>
        <div
          className={cn(
            'flex h-5 w-5 items-center justify-center rounded-full border-2 transition-colors',
            isSelected
              ? 'border-brand-600 bg-brand-600'
              : canSelect
                ? 'border-surface-400 hover:border-brand-400'
                : 'border-surface-300'
          )}
          aria-hidden="true"
        >
          {isSelected && <Check className="h-3 w-3 text-white" aria-hidden="true" />}
        </div>
      </div>

      {/* Header: Source badge + Provider name + Health */}
      <div className="mb-4 flex items-start justify-between gap-3">
        <div className="flex min-w-0 flex-1 items-center gap-2">
          <SourceBadge source={provider.source} />
          <h3 className="truncate font-semibold text-text-primary">{provider.provider_name}</h3>
        </div>
        <HealthIndicator status={provider.health ?? 'unknown'} showLabel />
      </div>

      {/* Model ID */}
      <div className="mb-3 text-body-sm text-text-secondary">
        <span className="font-mono text-text-muted">Model:</span>{' '}
        <span className="font-medium text-text-primary">{provider.model_id}</span>
      </div>

      {/* Key specs grid */}
      <div className="mb-4 grid gap-3 text-body-sm sm:grid-cols-2">
        <div className="flex items-center gap-2">
          <span className="text-text-muted">Context:</span>
          <span className="font-mono font-medium text-text-primary">
            {formatTokens(provider.max_context_tokens)}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-text-muted">Modalities:</span>
          <div className="flex flex-wrap gap-1">
            {provider.supported_modalities.map((modality) => {
              const Icon = MODALITY_ICONS[modality] ?? Database;
              return (
                <span
                  key={modality}
                  className="inline-flex items-center gap-1 rounded bg-surface-200 px-1.5 py-0.5 text-xs text-text-secondary dark:bg-surface-700"
                >
                  <Icon className="h-3 w-3" aria-hidden="true" />
                  <span>{MODALITY_LABELS[modality] ?? modality}</span>
                </span>
              );
            })}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-text-muted">Languages:</span>
          <span className="truncate font-mono text-text-primary">
            {provider.supported_languages.slice(0, 5).join(', ')}
            {provider.supported_languages.length > 5 && (
              <span className="text-text-muted">
                {' '}
                +{provider.supported_languages.length - 5} more
              </span>
            )}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-text-muted">Cost (1M):</span>
          <span className="font-mono font-medium text-text-primary">
            {formatCost(provider.cost_per_1m_input_usd)} in /{' '}
            {formatCost(provider.cost_per_1m_output_usd)} out
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-text-muted">Rate limits:</span>
          <span className="font-mono text-text-primary">
            {provider.rate_limit_rpm.toLocaleString()} RPM / {formatTokens(provider.rate_limit_tpm)}{' '}
            TPM
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-text-muted">Retention:</span>
          <span className="text-text-primary">{provider.data_retention}</span>
        </div>
      </div>

      {/* Feature flags */}
      <div className="mb-4 flex flex-wrap gap-2">
        {provider.supports_structured_output && (
          <span className="inline-flex items-center gap-1 rounded bg-green-100 px-2 py-0.5 text-xs text-green-700 dark:bg-green-900/30 dark:text-green-300">
            <Check className="h-3 w-3" aria-hidden="true" />
            Structured Output
          </span>
        )}
        {provider.supports_streaming && (
          <span className="inline-flex items-center gap-1 rounded bg-blue-100 px-2 py-0.5 text-xs text-blue-700 dark:bg-blue-900/30 dark:text-blue-300">
            <Zap className="h-3 w-3" aria-hidden="true" />
            Streaming
          </span>
        )}
        {provider.zero_retention_available && (
          <span className="inline-flex items-center gap-1 rounded bg-purple-100 px-2 py-0.5 text-xs text-purple-700 dark:bg-purple-900/30 dark:text-purple-300">
            <Database className="h-3 w-3" aria-hidden="true" />
            Zero Retention
          </span>
        )}
      </div>

      {/* Selection label for screen readers */}
      <span className="sr-only">
        {isSelected ? 'Selected as default' : 'Select as default provider'}
        {provider.health !== 'healthy' && ` (${provider.health})`}
      </span>
    </div>
  );
}

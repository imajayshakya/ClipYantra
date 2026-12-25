'use client';

import { ProviderCard } from './ProviderCard';
import type { ProviderWithMeta, SourceGroup } from '@/types/providers';
import { getSourceLabel } from '@/types/providers';

interface ProviderGroupProps {
  providers: ProviderWithMeta[];
  selectedProviderId: string | null;
  onSelect: (providerId: string) => void;
  disabled?: boolean;
}

export function ProviderGroup({
  providers,
  selectedProviderId,
  onSelect,
  disabled = false,
}: ProviderGroupProps) {
  if (providers.length === 0) return null;

  // We know providers[0] exists because we checked length > 0
  // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
  const firstProvider = providers[0]!;
  const source = firstProvider.source ?? 'unknown';
  // Type-safe access: SOURCE_LABELS is exhaustive for SourceGroup
  const sourceLabel = getSourceLabel(source as SourceGroup);

  return (
    <section className="space-y-4" aria-labelledby={`source-${source}-heading`}>
      <h3
        id={`source-${source}-heading`}
        className="flex items-center gap-2 text-heading-sm font-semibold text-text-primary"
      >
        <span className="text-body-sm uppercase tracking-wider text-text-muted">{sourceLabel}</span>
      </h3>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {providers.map((provider) => (
          <ProviderCard
            key={provider.model_id}
            provider={provider}
            selectedProviderId={selectedProviderId}
            onSelect={onSelect}
            disabled={disabled}
          />
        ))}
      </div>
    </section>
  );
}

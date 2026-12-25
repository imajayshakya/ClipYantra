'use client';

import { useState } from 'react';
import { Loader2, Settings } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import {
  useFallbackPolicy,
  useUpdateFallbackPolicy,
  FallbackPolicyRequest,
} from '@/hooks/useTranscriptionFallback';

interface TranscriptionFallbackPolicyProps {
  className?: string;
  mediaAssetId?: string | null;
}

const DEFAULT_PROVIDER_CHAIN = ['whisperx', 'deepgram'];

export function TranscriptionFallbackPolicy({
  className,
  mediaAssetId,
}: TranscriptionFallbackPolicyProps) {
  const { data: policy, isLoading, error, refetch } = useFallbackPolicy(mediaAssetId ?? '');
  const updateMutation = useUpdateFallbackPolicy();

  const [editing, setEditing] = useState(false);
  const [enabled, setEnabled] = useState(policy?.enabled ?? true);
  const [providerChain, setProviderChain] = useState(
    policy?.provider_chain ?? DEFAULT_PROVIDER_CHAIN
  );
  const [maxAttempts, setMaxAttempts] = useState(policy?.max_attempts ?? 3);
  const [retryDelayMs, setRetryDelayMs] = useState(policy?.retry_delay_ms ?? 1000);

  const providerOptions = [
    { value: 'whisperx', label: 'WhisperX' },
    { value: 'deepgram', label: 'Deepgram' },
    { value: 'openai-whisper', label: 'OpenAI Whisper' },
    { value: 'azure-speech', label: 'Azure Speech' },
  ];

  const handleToggleProvider = (provider: string) => {
    setProviderChain((prev) =>
      prev.includes(provider) ? prev.filter((p) => p !== provider) : [...prev, provider]
    );
  };

  const handleUpdatePolicy = async () => {
    setEditing(false);
    try {
      const request: FallbackPolicyRequest = {
        enabled,
        provider_chain: providerChain,
        max_attempts: Math.max(1, maxAttempts),
        retry_delay_ms: Math.max(100, retryDelayMs),
      };
      await updateMutation.mutateAsync({
        mediaAssetId: mediaAssetId!,
        data: request,
      });
      refetch();
    } catch (err) {
      // Error handled by mutation state; form values remain for retry
    }
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" />
          <span>Loading fallback policy...</span>
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <Settings className="h-5 w-5 text-red-600" />
          <span>Failed to load fallback policy</span>
        </div>
      </Card>
    );
  }

  const currentPolicy: FallbackPolicyRequest = {
    enabled,
    provider_chain: providerChain,
    max_attempts: Math.max(1, maxAttempts),
    retry_delay_ms: Math.max(100, retryDelayMs),
  };

  const isPolicyChanged =
    enabled !== policy?.enabled ||
    JSON.stringify(providerChain) !== JSON.stringify(policy?.provider_chain) ||
    maxAttempts !== policy?.max_attempts ||
    retryDelayMs !== policy?.retry_delay_ms;

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Transcription Fallback Policy
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Configure automatic fallback to alternate transcription providers when the primary
            provider fails.
          </p>
        </div>

        {/* Policy settings */}
        <div className="rounded-xl border border-surface-200 p-4 dark:border-surface-700">
          <div className="mb-4 flex items-center justify-between">
            <Label className="mb-0 text-sm font-medium text-surface-600 dark:text-surface-400">
              Enable automatic fallback
            </Label>
            <button
              type="button"
              role="switch"
              aria-checked={enabled}
              aria-label="Enable automatic fallback"
              onClick={() => setEnabled(!enabled)}
              className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2 ${enabled ? 'bg-brand-600' : 'bg-surface-300'}`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${enabled ? 'translate-x-7' : 'translate-x-1'}`}
                aria-hidden="true"
              />
            </button>
          </div>

          <div className="space-y-4">
            <div>
              <Label className="mb-2 block text-sm font-medium text-surface-600 dark:text-surface-400">
                Provider fallback chain (in order)
              </Label>
              <div className="flex flex-wrap gap-2">
                {providerOptions.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => handleToggleProvider(option.value)}
                    aria-pressed={providerChain.includes(option.value)}
                    className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-xs font-medium transition-colors ${
                      providerChain.includes(option.value)
                        ? 'border-brand-600 bg-brand-600 text-white'
                        : 'border-surface-300 bg-surface-100 text-surface-600 hover:bg-surface-200 dark:border-surface-600 dark:bg-surface-700 dark:text-surface-300'
                    }`}
                  >
                    {option.label}
                  </button>
                ))}
                <p className="mt-1 text-xs text-surface-500 dark:text-surface-400">
                  Providers are attempted in the listed order. The chain is limited to max attempts.
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label
                  htmlFor="fallback-max-attempts"
                  className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400"
                >
                  Max attempts
                </Label>
                <input
                  id="fallback-max-attempts"
                  type="number"
                  min="1"
                  max="10"
                  value={maxAttempts}
                  onChange={(e) => setMaxAttempts(Number(e.target.value))}
                  className="border-input bg-background w-full rounded-lg border px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-1 focus:ring-brand-600"
                />
              </div>
              <div>
                <Label
                  htmlFor="fallback-retry-delay"
                  className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400"
                >
                  Retry delay (ms)
                </Label>
                <input
                  id="fallback-retry-delay"
                  type="number"
                  min="100"
                  max="30000"
                  step="100"
                  value={retryDelayMs}
                  onChange={(e) => setRetryDelayMs(Number(e.target.value))}
                  className="border-input bg-background w-full rounded-lg border px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-1 focus:ring-brand-600"
                />
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 pt-4">
            <Button
              onClick={handleUpdatePolicy}
              disabled={updateMutation.isPending || !isPolicyChanged}
              size="sm"
            >
              {updateMutation.isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Saving...
                </>
              ) : (
                'Save Policy'
              )}
            </Button>
            {isPolicyChanged && (
              <Button variant="outline" onClick={() => setEditing(false)} size="sm">
                Cancel
              </Button>
            )}
          </div>
        </div>

        {updateMutation.isError && (
          <div className="flex items-center gap-2 rounded-lg border border-red-100 bg-red-50 p-3 dark:border-red-800/30 dark:bg-red-900/10">
            <Settings className="h-4 w-4 text-red-600" />
            <span className="text-sm text-red-700 dark:text-red-400">
              Failed to save fallback policy. Please try again.
            </span>
          </div>
        )}
      </div>
    </Card>
  );
}

export default TranscriptionFallbackPolicy;

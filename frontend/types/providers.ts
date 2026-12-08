/** Provider API types matching backend contracts. */

export interface ProviderCapabilityResponse {
  provider_name: string;
  model_id: string;
  supported_modalities: string[];
  supported_languages: string[];
  max_context_tokens: number;
  supports_structured_output: boolean;
  supports_streaming: boolean;
  cost_per_1m_input_usd: number;
  cost_per_1m_output_usd: number;
  rate_limit_rpm: number;
  rate_limit_tpm: number;
  data_retention: string;
  zero_retention_available: boolean;
}

export interface ProvidersListResponse {
  providers: ProviderCapabilityResponse[];
  default_provider: string | null;
}

export interface ProviderHealthResponse {
  provider_id: string;
  healthy: boolean;
}

export interface HealthCheckAllResponse {
  providers: ProviderHealthResponse[];
}

export interface UserPreferencesRequest {
  default_evaluation_provider?: string;
}

export interface UserPreferencesResponse {
  default_evaluation_provider: string | null;
}

/** Frontend-specific types for UI grouping. */
export type SourceGroup = 
  | 'google_ai_studio'
  | 'openai_direct'
  | 'azure'
  | 'vertex_ai'
  | 'unknown';

export type HealthStatus = 'healthy' | 'degraded' | 'unavailable' | 'unknown';

export interface ProviderWithMeta extends ProviderCapabilityResponse {
  /** Extracted source group from provider_id */
  source: SourceGroup;
  /** Health status from health endpoint */
  health?: 'healthy' | 'degraded' | 'unavailable' | 'unknown';
  /** Whether this provider is the user's default */
  isDefault: boolean;
}

export const SOURCE_ORDER: SourceGroup[] = [
  'google_ai_studio',
  'openai_direct',
  'azure',
  'vertex_ai',
];

export const SOURCE_LABELS: Record<SourceGroup, string> = {
  google_ai_studio: 'Google AI Studio',
  openai_direct: 'OpenAI',
  azure: 'Azure OpenAI',
  vertex_ai: 'Vertex AI',
  unknown: 'Unknown',
};

export const SOURCE_BADGE_STYLES: Record<SourceGroup, string> = {
  google_ai_studio: 'bg-brand-100 text-brand-700 dark:bg-brand-900/30 dark:text-brand-300',
  openai_direct: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
  azure: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
  vertex_ai: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
  unknown: 'bg-surface-200 text-surface-700 dark:bg-surface-700 dark:text-surface-300',
};

export const HEALTH_STYLES = {
  healthy: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300',
  degraded: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
  unavailable: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300',
  unknown: 'bg-surface-200 text-surface-700 dark:bg-surface-700 dark:text-surface-300',
} as const;

export const HEALTH_ICONS = {
  healthy: 'check-circle',
  degraded: 'alert-triangle',
  unavailable: 'x-circle',
  unknown: 'help-circle',
} as const;

/** Extract source group from provider ID. */
export function getSourceFromProviderId(providerId: string): SourceGroup {
  if (providerId.startsWith('azure/')) return 'azure';
  if (providerId.startsWith('vertex_ai/')) return 'vertex_ai';
  if (providerId.startsWith('gemini')) return 'google_ai_studio';
  if (providerId.startsWith('gpt')) return 'openai_direct';
  return 'unknown';
}

/** Get human-readable label for a source group. */
export function getSourceLabel(source: SourceGroup): string {
  // Exhaustive lookup - all SourceGroup values are keys in SOURCE_LABELS
  return (SOURCE_LABELS as Record<SourceGroup, string>)[source];
}

/** Format token count for display. */
export function formatTokens(tokens: number): string {
  if (tokens >= 1_000_000) {
    return `${(tokens / 1_000_000).toFixed(1)}M`;
  }
  if (tokens >= 1_000) {
    return `${(tokens / 1_000).toFixed(0)}K`;
  }
  return tokens.toString();
}

/** Format cost for display. */
export function formatCost(cost: number): string {
  if (cost >= 1) {
    return `$${cost.toFixed(2)}`;
  }
  if (cost >= 0.01) {
    return `$${cost.toFixed(2)}`;
  }
  return `$${cost.toFixed(4)}`;
}
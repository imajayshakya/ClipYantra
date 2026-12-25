'use client';

import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

export interface MetricSample {
  metric: string;
  labels: Record<string, string>;
  value: number;
  timestamp?: number;
}

export interface MetricFamily {
  name: string;
  type: 'counter' | 'gauge' | 'histogram' | 'summary' | 'unknown';
  help?: string;
  samples: MetricSample[];
}

export interface MetricsData {
  raw: string;
  families: MetricFamily[];
}

export const metricsKeys = {
  all: ['metrics'] as const,
  detail: () => [...metricsKeys.all, 'detail'] as const,
};

// Simple Prometheus text-format parser
function parsePrometheusText(text: string): MetricFamily[] {
  const families: MetricFamily[] = [];
  const lines = text.split('\n');

  let currentName = '';
  let currentType: 'counter' | 'gauge' | 'histogram' | 'summary' | 'unknown' = 'unknown';
  let currentHelp: string | undefined;
  const samples: MetricSample[] = [];

  const typeMap: Record<string, 'counter' | 'gauge' | 'histogram' | 'summary' | 'unknown'> = {
    counter: 'counter',
    gauge: 'gauge',
    histogram: 'histogram',
    summary: 'summary',
    unknown: 'unknown',
  };

  function flush() {
    if (currentName) {
      families.push({
        name: currentName,
        type: currentType,
        help: currentHelp,
        samples: [...samples],
      });
    }
    currentName = '';
    currentType = 'unknown';
    currentHelp = undefined;
    samples.length = 0;
  }

  for (const line of lines) {
    const trimmed = line.trim();

    // # HELP name doc
    if (trimmed.startsWith('# HELP ')) {
      const match = trimmed.match(/^# HELP (\S+)\s(.*)$/);
      if (match) {
        currentHelp = match[2];
      }
      continue;
    }

    // # TYPE name type
    if (trimmed.startsWith('# TYPE ')) {
      const match = trimmed.match(/^# TYPE (\S+)\s+(\S+)$/);
      if (match) {
        currentName = match[1] ?? '';
        const typeKey = match[2] ?? 'unknown';
        currentType =
          (typeMap as Record<string, 'counter' | 'gauge' | 'histogram' | 'summary' | 'unknown'>)[
            typeKey
          ] ?? 'unknown';
      }
      continue;
    }

    // sample: metric{label="value",...} value [timestamp]
    const sampleMatch = trimmed.match(/^([\w:]+)\{([^}]*)\}\s+([-+0-9.eE]+)(?:\s+(\d+))?$/);
    if (sampleMatch) {
      const [, metricName, labelsStr, valueStr, timestampStr] = sampleMatch;
      const labels: Record<string, string> = {};
      if (labelsStr) {
        for (const kv of labelsStr.split(',')) {
          const eqIdx = kv.indexOf('=');
          if (eqIdx > 0) {
            const key = kv.slice(0, eqIdx).trim();
            const val = kv
              .slice(eqIdx + 1)
              .replace(/^"|"$/g, '')
              .trim();
            labels[key] = val;
          }
        }
      }
      samples.push({
        metric: metricName ?? '',
        labels,
        value: parseFloat(valueStr ?? '0'),
        timestamp: timestampStr ? parseInt(timestampStr, 10) : undefined,
      });
      continue;
    }

    // plain sample: metric value [timestamp]
    const plainMatch = trimmed.match(/^([\w:]+)\s+([-+0-9.eE]+)(?:\s+(\d+))?$/);
    if (plainMatch) {
      const [, metricName, valueStr, timestampStr] = plainMatch;
      samples.push({
        metric: metricName ?? '',
        labels: {},
        value: parseFloat(valueStr ?? '0'),
        timestamp: timestampStr ? parseInt(timestampStr, 10) : undefined,
      });
    }
  }

  flush();
  return families;
}

const metricsApi = {
  getMetrics: async (): Promise<MetricsData> => {
    const raw = await api.get<string>('/api/v1/monitoring/metrics');
    const families = parsePrometheusText(raw);
    return { raw, families };
  },
};

// Hook
export function useMetrics() {
  return useQuery({
    queryKey: metricsKeys.detail(),
    queryFn: () => metricsApi.getMetrics(),
    staleTime: 15000,
    refetchInterval: 15000,
  });
}

export function useMetricFamily(name: string) {
  const { data } = useMetrics();
  return {
    data: data?.families.find((f) => f.name === name) ?? null,
    isLoading: !data,
  };
}

export default {
  useMetrics,
  useMetricFamily,
  metricsKeys,
  parsePrometheusText,
};

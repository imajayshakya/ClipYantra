'use client';

import React from 'react';
import { RefreshCw } from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import {
  useComparePerformance,
  AnalyticsMetricType,
  AnalyticsDimension,
} from '@/hooks/useAnalytics';

const METRIC_OPTIONS: Array<{ value: AnalyticsMetricType; label: string }> = [
  { value: 'views', label: 'Views' },
  { value: 'engagement', label: 'Engagement' },
  { value: 'likes', label: 'Likes' },
  { value: 'shares', label: 'Shares' },
  { value: 'comments', label: 'Comments' },
  { value: 'reach', label: 'Reach' },
];

const DIMENSION_OPTIONS: Array<{ value: AnalyticsDimension; label: string }> = [
  { value: 'platform', label: 'Platform' },
  { value: 'hook_style', label: 'Hook Style' },
  { value: 'duration_bucket', label: 'Duration Bucket' },
  { value: 'format', label: 'Format' },
  { value: 'provider', label: 'Provider' },
  { value: 'schedule_slot', label: 'Schedule Slot' },
];

export function AnalyticsComparison() {
  const [metricType, setMetricType] = React.useState<AnalyticsMetricType>('views');
  const [dimension, setDimension] = React.useState<AnalyticsDimension>('platform');
  const [recordedFrom, setRecordedFrom] = React.useState<string>('');
  const [recordedTo, setRecordedTo] = React.useState<string>('');
  const [comparisonData, setComparisonData] = React.useState<{
    breakdown: Array<{
      dimension_value: string | null;
      sample_count: number;
      avg_value: number;
      min_value: number;
      max_value: number;
    }>;
  } | null>(null);

  const {
    mutateAsync: comparePerformance,
    isPending: comparing,
    error,
    data: hookData,
  } = useComparePerformance();

  const breakdown = hookData?.breakdown ?? comparisonData?.breakdown ?? [];

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    const result = await comparePerformance({
      metric_type: metricType,
      dimension: dimension,
      recorded_from: recordedFrom || undefined,
      recorded_to: recordedTo || undefined,
    });
    setComparisonData(result);
  };

  const avgAcross =
    breakdown.length > 0
      ? breakdown.reduce((sum, item) => sum + item.avg_value, 0) / breakdown.length
      : 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-surface-900 dark:text-surface-100">
            Performance Comparison
          </h1>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Compare analytics metrics across dimensions like platform, hook style, or format.
          </p>
        </div>
        <Button onClick={handleCompare} disabled={comparing} variant="primary">
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          {comparing ? 'Comparing...' : 'Compare Performance'}
        </Button>
      </div>

      {error && (
        <Card variant="outlined" className="rounded-lg border border-red-200 p-4">
          <CardHeader>
            <CardTitle>Comparison Error</CardTitle>
          </CardHeader>
          <CardContent>{error instanceof Error ? error.message : 'Comparison Failed'}</CardContent>
        </Card>
      )}

      {/* Controls */}
      <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
        <CardHeader>
          <CardTitle>Comparison Controls</CardTitle>
          <CardDescription>
            Select metric, dimension, and optional time range to compare performance.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCompare} className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <Label htmlFor="compare-metric-type">Metric Type</Label>
                <Select
                  id="compare-metric-type"
                  value={metricType}
                  onValueChange={(value) => setMetricType(value as AnalyticsMetricType)}
                  options={METRIC_OPTIONS}
                />
              </div>
              <div>
                <Label htmlFor="compare-dimension">Dimension</Label>
                <Select
                  id="compare-dimension"
                  value={dimension}
                  onValueChange={(value) => setDimension(value as AnalyticsDimension)}
                  options={DIMENSION_OPTIONS}
                />
              </div>
              <div>
                <Label htmlFor="compare-recorded-from">Recorded From</Label>
                <Input
                  id="compare-recorded-from"
                  type="datetime-local"
                  value={recordedFrom}
                  onChange={(e) => setRecordedFrom(e.target.value)}
                  placeholder="YYYY-MM-DDTHH:MM"
                />
              </div>
              <div>
                <Label htmlFor="compare-recorded-to">Recorded To</Label>
                <Input
                  id="compare-recorded-to"
                  type="datetime-local"
                  value={recordedTo}
                  onChange={(e) => setRecordedTo(e.target.value)}
                  placeholder="YYYY-MM-DDTHH:MM"
                />
              </div>
            </div>
            <CardFooter className="flex justify-end border-t pt-4">
              <Button type="submit" disabled={comparing}>
                {comparing ? 'Comparing metrics...' : 'Run Comparison'}
              </Button>
            </CardFooter>
          </form>
        </CardContent>
      </Card>

      {/* Results */}
      <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
        <CardHeader>
          <CardTitle>Comparison Results</CardTitle>
          <CardDescription>
            Breakdown of {metricType} by {dimension}.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {comparing ? (
            <div className="flex h-64 items-center justify-center">
              <div className="h-8 w-32 animate-pulse rounded-lg bg-surface-200 dark:bg-surface-700" />
            </div>
          ) : breakdown.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
              <svg
                className="mb-2 h-6 w-6 opacity-50"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4"
                />
              </svg>
              <p>No comparison data available.</p>
              <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
                Run a comparison to see breakdown results.
              </p>
            </div>
          ) : (
            <div className="space-y-2">
              {breakdown.map((item, index) => (
                <div key={index} className="flex items-center gap-3">
                  <span className="w-24 shrink-0 text-sm text-surface-700 dark:text-surface-300">
                    {item.dimension_value ?? '(unknown)'}
                  </span>
                  <div className="h-8 flex-1 overflow-hidden rounded-full bg-surface-200 dark:bg-surface-700">
                    <div
                      className="h-full bg-indigo-600"
                      style={{
                        width: `${
                          Math.min(
                            item.avg_value / Math.max(...breakdown.map((b) => b.avg_value)),
                            1
                          ) * 100
                        }%`,
                      }}
                    />
                  </div>
                  <span className="w-32 text-right font-mono text-sm text-surface-900 dark:text-surface-100">
                    avg {item.avg_value.toFixed(1)} • n={item.sample_count}
                  </span>
                </div>
              ))}
              <div className="mt-4 border-t border-surface-200 pt-4 dark:border-surface-700">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-surface-700 dark:text-surface-300">
                    Overall Average {metricType.charAt(0).toUpperCase() + metricType.slice(1)}
                  </span>
                  <span className="font-mono font-semibold text-surface-900 dark:text-surface-100">
                    {avgAcross.toFixed(1)}
                  </span>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default AnalyticsComparison;

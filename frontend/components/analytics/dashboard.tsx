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
import { Skeleton } from '@/components/ui/skeleton';
import {
  useSnapshots,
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

export function AnalyticsDashboard() {
  const [metricType, setMetricType] = React.useState<AnalyticsMetricType>('views');
  const [dimension, setDimension] = React.useState<AnalyticsDimension>('platform');

  const { data: snapshots, isLoading: snapshotsLoading } = useSnapshots({
    page_size: 100,
    metric_type: metricType,
  });

  const {
    mutateAsync: comparePerformance,
    isPending: comparing,
    error: compareError,
  } = useComparePerformance();

  const snapshotItems = snapshots?.items ?? [];
  const totalSnapshots = snapshotItems.length;
  const avgValue =
    snapshotItems.length > 0
      ? snapshotItems.reduce((sum, s) => sum + s.metric_value, 0) / snapshotItems.length
      : 0;

  const handleRunComparison = async () => {
    await comparePerformance({
      metric_type: metricType,
      dimension: dimension,
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-surface-900 dark:text-surface-100">
            Analytics Dashboard
          </h1>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Performance snapshots, comparisons, and historical recommendations.
          </p>
        </div>
        <Button onClick={handleRunComparison} disabled={comparing} variant="primary">
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          {comparing ? 'Comparing...' : 'Run Comparison'}
        </Button>
      </div>

      {compareError && (
        <Card variant="outlined" className="rounded-lg border border-red-200 p-4">
          <CardHeader>
            <CardTitle>Comparison Error</CardTitle>
          </CardHeader>
          <CardContent>
            {compareError instanceof Error ? compareError.message : 'Comparison failed'}
          </CardContent>
        </Card>
      )}

      {/* Key Metrics */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-surface-500 dark:text-surface-400">
              Total Snapshots
            </CardTitle>
            <svg
              className="h-4 w-4 text-surface-500 dark:text-surface-400"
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
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {totalSnapshots}
            </div>
            <CardDescription>Recorded analytics snapshots for {metricType}.</CardDescription>
          </CardContent>
        </Card>

        <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-surface-500 dark:text-surface-400">
              Average {metricType.charAt(0).toUpperCase() + metricType.slice(1)}
            </CardTitle>
            <svg
              className="h-4 w-4 text-emerald-500 dark:text-emerald-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
              />
            </svg>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {avgValue.toFixed(1)}
            </div>
            <CardDescription>Across {totalSnapshots} snapshots</CardDescription>
          </CardContent>
        </Card>

        <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-surface-500 dark:text-surface-400">
              Dimension
            </CardTitle>
            <svg
              className="h-4 w-4 text-surface-500 dark:text-surface-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 15l7-7 7 7"
              />
            </svg>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {dimension.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
            </div>
            <CardDescription>Comparison breakdown by {dimension}.</CardDescription>
          </CardContent>
        </Card>
      </div>

      {/* Comparison Chart (CSS bar chart) */}
      <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
        <CardHeader>
          <CardTitle>Performance Comparison by {dimension}</CardTitle>
          <CardDescription>
            Compare {metricType} across different {dimension} values.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {snapshotItems.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
              <p>No snapshot data available.</p>
              <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
                Record snapshots to see comparison trends.
              </p>
            </div>
          ) : snapshotsLoading ? (
            <div className="flex h-64 items-center justify-center">
              <Skeleton className="h-8 w-32" />
            </div>
          ) : (
            <div className="space-y-2">
              {snapshotItems.slice(0, 10).map((snapshot) => (
                <div key={snapshot.id} className="flex items-center gap-3">
                  <span className="w-24 shrink-0 text-sm text-surface-700 dark:text-surface-300">
                    {snapshot.platform}
                  </span>
                  <div className="h-8 flex-1 overflow-hidden rounded-full bg-surface-200 dark:bg-surface-700">
                    <div
                      className="h-full bg-indigo-600"
                      style={{
                        width: `${
                          Math.min(
                            snapshot.metric_value /
                              Math.max(...snapshotItems.map((s) => s.metric_value)),
                            1
                          ) * 100
                        }%`,
                      }}
                    />
                  </div>
                  <span className="w-16 text-right font-mono text-sm text-surface-900 dark:text-surface-100">
                    {snapshot.metric_value.toFixed(1)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Filters */}
      <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
        <CardHeader>
          <CardTitle>Filters</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-medium text-surface-700 dark:text-surface-300">
              Metric Type
            </label>
            <div className="flex gap-2">
              {METRIC_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  onClick={() => setMetricType(option.value)}
                  className={`rounded-md border px-3 py-1.5 text-sm font-medium transition-colors ${
                    metricType === option.value
                      ? 'border-indigo-600 bg-indigo-600 text-white'
                      : 'border-surface-200 bg-surface-100 text-surface-700 hover:bg-surface-200 dark:border-surface-700 dark:bg-surface-800 dark:text-surface-300 dark:hover:bg-surface-700'
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="mb-2 block text-sm font-medium text-surface-700 dark:text-surface-300">
              Dimension
            </label>
            <div className="flex flex-wrap gap-2">
              {DIMENSION_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  onClick={() => setDimension(option.value)}
                  className={`rounded-md border px-3 py-1.5 text-sm font-medium transition-colors ${
                    dimension === option.value
                      ? 'border-indigo-600 bg-indigo-600 text-white'
                      : 'border-surface-200 bg-surface-100 text-surface-700 hover:bg-surface-200 dark:border-surface-700 dark:bg-surface-800 dark:text-surface-300 dark:hover:bg-surface-700'
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default AnalyticsDashboard;

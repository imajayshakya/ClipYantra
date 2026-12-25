'use client';

import React from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useMetrics } from '@/hooks/useMetrics';
import { formatBytes } from '@/lib/utils';

export function MetricsDashboard() {
  const { data, isLoading, error } = useMetrics();

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Metrics</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-24 w-3/4 animate-pulse rounded bg-surface-200 dark:bg-surface-700" />
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Metrics</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-red-500 dark:text-red-400">
            Failed to load metrics: {(error as Error).message}
          </div>
        </CardContent>
      </Card>
    );
  }

  const families = data?.families ?? [];

  const findSample = (
    metricName: string,
    labelPredicate?: (labels: Record<string, string>) => boolean
  ) => {
    for (const family of families) {
      for (const sample of family.samples) {
        if (sample.metric === metricName && (!labelPredicate || labelPredicate(sample.labels))) {
          return sample;
        }
      }
    }
    return null;
  };

  const httpRequests = findSample('clipyantra_http_requests_total');
  const queueDepth = findSample('clipyantra_celery_queue_depth');
  const storageUsage = findSample('clipyantra_storage_usage_bytes');
  const dbPool = findSample('clipyantra_db_pool_connections');

  const formatNumber = (value: number | null | undefined) =>
    value == null ? 'n/a' : value.toLocaleString();

  return (
    <section aria-labelledby="metrics-heading">
      <h2 id="metrics-heading" className="mb-4 text-lg font-semibold text-text-primary">
        Metrics Overview
      </h2>

      {/* Key metric stat cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card variant="outlined">
          <CardHeader>
            <CardTitle>HTTP Requests</CardTitle>
            <CardDescription>Total request count</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-text-primary">
                  {formatNumber(httpRequests?.value)}
                </p>
                <p className="text-sm text-text-secondary">
                  {httpRequests?.labels.endpoint ?? 'all endpoints'}
                </p>
              </div>
              <Badge variant="default" className="text-xs md:text-sm">
                counter
              </Badge>
            </div>
          </CardContent>
        </Card>

        <Card variant="outlined">
          <CardHeader>
            <CardTitle>Queue Depth</CardTitle>
            <CardDescription>Celery jobs waiting</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-text-primary">
                  {formatNumber(queueDepth?.value)}
                </p>
                <p className="text-sm text-text-secondary">
                  {queueDepth?.labels.queue_name ?? 'default'}
                </p>
              </div>
              <Badge
                variant={
                  queueDepth?.value != null && queueDepth.value > 100 ? 'destructive' : 'success'
                }
                className="text-xs md:text-sm"
              >
                {queueDepth?.value != null && queueDepth.value > 100 ? 'High' : 'Normal'}
              </Badge>
            </div>
          </CardContent>
        </Card>

        <Card variant="outlined">
          <CardHeader>
            <CardTitle>Storage Usage</CardTitle>
            <CardDescription>Current storage consumed</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-text-primary">
                  {storageUsage != null ? formatBytes(storageUsage.value ?? 0) : 'n/a'}
                </p>
                <p className="text-sm text-text-secondary">
                  {storageUsage?.labels.storage_type ?? 'primary'}
                </p>
              </div>
              <Badge
                variant={
                  storageUsage != null && storageUsage.value > 85 * 1024 * 1024 * 1024
                    ? 'warning'
                    : 'success'
                }
                className="text-xs md:text-sm"
              >
                {storageUsage != null && storageUsage.value > 85 * 1024 * 1024 * 1024
                  ? 'High'
                  : 'OK'}
              </Badge>
            </div>
          </CardContent>
        </Card>

        <Card variant="outlined">
          <CardHeader>
            <CardTitle>DB Connections</CardTitle>
            <CardDescription>Connection pool state</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-text-primary">
                  {formatNumber(dbPool?.value)}
                </p>
                <p className="text-sm text-text-secondary">{dbPool?.labels.state ?? 'used'}</p>
              </div>
              <Badge variant="default" className="text-xs md:text-sm">
                gauge
              </Badge>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* All metric families list */}
      <section aria-labelledby="families-heading" className="mt-8">
        <h3 id="families-heading" className="mb-3 text-base font-semibold text-text-primary">
          All Metric Families
        </h3>
        <div className="space-y-2">
          {families.map((family) => (
            <div
              key={family.name}
              className="flex items-center justify-between rounded-lg border border-surface-200 bg-surface-50 p-3 dark:border-surface-700 dark:bg-surface-800/50"
            >
              <div>
                <p className="font-medium text-text-primary">{family.name}</p>
                <p className="text-xs text-text-muted">
                  {family.type} {family.help ? `• ${family.help}` : ''}
                </p>
              </div>
              <Badge variant="secondary" className="text-xs md:text-sm">
                {family.samples.length} sample{family.samples.length !== 1 ? 's' : ''}
              </Badge>
            </div>
          ))}
          {families.length === 0 && (
            <div className="p-4 text-center text-text-muted">No metrics available</div>
          )}
        </div>
      </section>
    </section>
  );
}

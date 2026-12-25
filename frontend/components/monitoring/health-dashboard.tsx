'use client';

import React from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useHealth } from '@/hooks/useHealth';

export function HealthDashboard() {
  const { data, isLoading, error } = useHealth();

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>System Health</CardTitle>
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
          <CardTitle>System Health</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-red-500 dark:text-red-400">
            Failed to load health status: {(error as Error).message}
          </div>
        </CardContent>
      </Card>
    );
  }

  const components = data?.components ?? {};
  const overallStatus = data?.status ?? 'unknown';

  const statusVariant = (
    status: string | undefined
  ): 'default' | 'secondary' | 'destructive' | 'success' | 'warning' => {
    switch (status) {
      case 'healthy':
        return 'success';
      case 'degraded':
        return 'warning';
      case 'unavailable':
        return 'destructive';
      default:
        return 'secondary';
    }
  };

  return (
    <section aria-labelledby="health-heading">
      <h2 id="health-heading" className="mb-4 text-lg font-semibold text-text-primary">
        System Health
      </h2>

      {/* Overall status card */}
      <Card>
        <CardHeader>
          <CardTitle>Overall Status</CardTitle>
          <CardDescription>
            Combined liveness and readiness across all system components
          </CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between gap-4">
          <div>
            <p className="text-lg font-medium text-text-primary">
              {overallStatus.charAt(0).toUpperCase() + overallStatus.slice(1)}
            </p>
            <p className="text-sm text-text-secondary">
              Service: {data?.service ?? 'ClipYantra'} • Version: {data?.version ?? 'n/a'}
            </p>
          </div>
          <Badge variant={statusVariant(overallStatus)} className="text-xs md:text-sm">
            {overallStatus.charAt(0).toUpperCase() + overallStatus.slice(1)}
          </Badge>
        </CardContent>
      </Card>

      {/* Component status grid */}
      <section aria-labelledby="components-heading">
        <h3 id="components-heading" className="mb-3 mt-6 text-base font-semibold text-text-primary">
          Component Status
        </h3>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(components).map(([name, status]) => (
            <Card key={name} variant="outlined">
              <CardHeader>
                <CardTitle className="text-sm">{name}</CardTitle>
              </CardHeader>
              <CardContent className="flex items-center justify-between gap-3">
                <span className="text-text-secondary">{status.detail ?? '-'}</span>
                <Badge variant={statusVariant(status.status)} className="text-xs md:text-sm">
                  {status.status.charAt(0).toUpperCase() + status.status.slice(1)}
                </Badge>
              </CardContent>
            </Card>
          ))}
          {Object.keys(components).length === 0 && (
            <Card>
              <CardContent className="py-4 text-center">
                <p className="text-text-muted">No component status available</p>
              </CardContent>
            </Card>
          )}
        </div>
      </section>
    </section>
  );
}

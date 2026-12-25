'use client';

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useAlertHistory } from '@/hooks/useAlertHistory';

export function AlertHistory() {
  const { data, isLoading, error } = useAlertHistory({ limit: 50 });

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Alert History</CardTitle>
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
          <CardTitle>Alert History</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-red-500 dark:text-red-400">
            Failed to load alert history: {(error as Error).message}
          </div>
        </CardContent>
      </Card>
    );
  }

  const triggers = data ?? [];

  return (
    <section aria-labelledby="alert-history-heading">
      <div className="mb-4">
        <h2 id="alert-history-heading" className="text-lg font-semibold text-text-primary">
          Alert History
        </h2>
        <p className="text-sm text-text-secondary">Recent alert firing events for your workspace</p>
      </div>

      <div className="overflow-hidden rounded-lg border border-surface-200 bg-surface-50 dark:border-surface-700 dark:bg-surface-800/50">
        {triggers.length === 0 ? (
          <div className="p-6 text-center text-text-muted">No alert triggers recorded yet.</div>
        ) : (
          <table className="w-full caption-bottom text-sm text-surface-700 dark:text-surface-300">
            <thead>
              <tr className="border-b border-surface-200 dark:border-surface-700">
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Rule ID
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Metric Value
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Fired At
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-200 dark:divide-surface-700">
              {triggers.map((trigger) => (
                <tr
                  key={trigger.id}
                  className="border-b border-surface-200 hover:bg-surface-100 dark:border-surface-700 dark:hover:bg-surface-800/50"
                >
                  <td className="px-4 py-3 text-text-secondary">{trigger.rule_id}</td>
                  <td className="px-4 py-3 text-text-primary">
                    {trigger.metric_value.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-text-secondary">
                    {new Date(trigger.fired_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}

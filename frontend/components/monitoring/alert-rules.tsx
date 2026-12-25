'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { useAlertRules, useCreateAlertRule, useDeleteAlertRule } from '@/hooks/useAlertRules';
import type { AlertRuleCreate } from '@/hooks/useAlertRules';

export function AlertRules() {
  const [createOpen, setCreateOpen] = useState(false);
  const [newRule, setNewRule] = useState<Partial<AlertRuleCreate>>({
    name: '',
    metric: '',
    condition: 'gt',
    threshold: 0,
    severity: 'warning',
    enabled: true,
  });

  const { data: rules, isLoading, error } = useAlertRules();
  const createMutation = useCreateAlertRule();
  const deleteMutation = useDeleteAlertRule();

  const severityVariant = (
    severity: string | undefined
  ): 'default' | 'secondary' | 'destructive' | 'warning' => {
    switch (severity) {
      case 'critical':
        return 'destructive';
      case 'warning':
        return 'warning';
      default:
        return 'secondary';
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRule.name || !newRule.metric || newRule.threshold == null) return;
    await createMutation.mutateAsync({
      name: newRule.name,
      metric: newRule.metric,
      condition: newRule.condition ?? 'gt',
      threshold: newRule.threshold,
      severity: newRule.severity ?? 'warning',
      enabled: newRule.enabled ?? true,
      notification_channels: newRule.notification_channels ?? null,
    });
    setNewRule({
      name: '',
      metric: '',
      condition: 'gt',
      threshold: 0,
      severity: 'warning',
      enabled: true,
    });
    setCreateOpen(false);
  };

  const handleDelete = async (ruleId: string) => {
    if (!window.confirm('Delete this alert rule?')) return;
    await deleteMutation.mutateAsync(ruleId);
  };

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Alert Rules</CardTitle>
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
          <CardTitle>Alert Rules</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-red-500 dark:text-red-400">
            Failed to load alert rules: {(error as Error).message}
          </div>
        </CardContent>
      </Card>
    );
  }

  const ruleList = rules ?? [];

  return (
    <section aria-labelledby="alert-rules-heading">
      <div className="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 id="alert-rules-heading" className="text-lg font-semibold text-text-primary">
            Alert Rules
          </h2>
          <p className="text-sm text-text-secondary">
            Configure threshold-based alerts for your workspace
          </p>
        </div>
        <Button onClick={() => setCreateOpen(true)} variant="primary" size="sm">
          Add Rule
        </Button>
      </div>

      {/* Create rule form (inline) */}
      {createOpen && (
        <Card variant="outlined">
          <CardHeader>
            <CardTitle>Create Alert Rule</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <label className="text-xs font-medium text-text-secondary">Rule name</label>
                  <Input
                    value={newRule.name ?? ''}
                    onChange={(e) => setNewRule({ ...newRule, name: e.target.value })}
                    placeholder="e.g. High error rate"
                    required
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-text-secondary">Metric</label>
                  <Input
                    value={newRule.metric ?? ''}
                    onChange={(e) => setNewRule({ ...newRule, metric: e.target.value })}
                    placeholder="e.g. clipyantra_errors_total"
                    required
                  />
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <label className="text-xs font-medium text-text-secondary">Condition</label>
                  <Input
                    value={newRule.condition ?? 'gt'}
                    onChange={(e) => setNewRule({ ...newRule, condition: e.target.value })}
                    placeholder="gt, lt, eq"
                    required
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-text-secondary">Threshold</label>
                  <Input
                    type="number"
                    value={newRule.threshold ?? ''}
                    onChange={(e) =>
                      setNewRule({ ...newRule, threshold: parseFloat(e.target.value) || 0 })
                    }
                    required
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium text-text-secondary">Severity</label>
                  <Input
                    value={newRule.severity ?? 'warning'}
                    onChange={(e) => setNewRule({ ...newRule, severity: e.target.value })}
                    placeholder="warning, critical"
                  />
                </div>
              </div>
              <div className="flex items-center gap-2">
                <input
                  id="rule-enabled"
                  type="checkbox"
                  checked={newRule.enabled ?? true}
                  onChange={(e) => setNewRule({ ...newRule, enabled: e.target.checked })}
                />
                <label htmlFor="rule-enabled" className="text-sm text-text-secondary">
                  Enabled
                </label>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setCreateOpen(false);
                    setNewRule({
                      name: '',
                      metric: '',
                      condition: 'gt',
                      threshold: 0,
                      severity: 'warning',
                      enabled: true,
                    });
                  }}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="primary"
                  size="sm"
                  disabled={createMutation.isPending}
                >
                  {createMutation.isPending ? 'Creating...' : 'Create Rule'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Rules list */}
      <div className="overflow-hidden rounded-lg border border-surface-200 bg-surface-50 dark:border-surface-700 dark:bg-surface-800/50">
        {ruleList.length === 0 ? (
          <div className="p-6 text-center text-text-muted">
            No alert rules configured. Create your first rule above.
          </div>
        ) : (
          <table className="w-full caption-bottom text-sm text-surface-700 dark:text-surface-300">
            <thead>
              <tr className="border-b border-surface-200 dark:border-surface-700">
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Name
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Metric
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Condition
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Threshold
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Severity
                </th>
                <th className="h-10 px-4 text-left align-middle font-medium text-surface-900 dark:text-surface-300">
                  Status
                </th>
                <th className="h-10 px-4 text-right align-middle font-medium text-surface-900 dark:text-surface-300">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-200 dark:divide-surface-700">
              {ruleList.map((rule) => (
                <tr
                  key={rule.id}
                  className="border-b border-surface-200 hover:bg-surface-100 dark:border-surface-700 dark:hover:bg-surface-800/50"
                >
                  <td className="px-4 py-3">
                    <p className="font-medium text-text-primary">{rule.name}</p>
                    {rule.description && (
                      <p className="text-xs text-text-muted">{rule.description}</p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-text-secondary">{rule.metric}</td>
                  <td className="px-4 py-3 text-text-secondary">{rule.condition}</td>
                  <td className="px-4 py-3 text-text-secondary">{rule.threshold}</td>
                  <td className="px-4 py-3">
                    <Badge variant={severityVariant(rule.severity)} className="text-xs md:text-sm">
                      {rule.severity.charAt(0).toUpperCase() + rule.severity.slice(1)}
                    </Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge
                      variant={rule.enabled ? 'success' : 'secondary'}
                      className="text-xs md:text-sm"
                    >
                      {rule.enabled ? 'Enabled' : 'Disabled'}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Button
                      variant="destructive"
                      size="icon"
                      onClick={() => handleDelete(rule.id)}
                      disabled={deleteMutation.isPending}
                      aria-label={`Delete ${rule.name}`}
                    >
                      <svg
                        className="h-4 w-4"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                        />
                      </svg>
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {createMutation.isError && (
        <div className="mt-3 rounded bg-red-50 p-3 text-sm text-red-700 dark:bg-red-900/30 dark:text-red-400">
          Failed to create alert rule: {(createMutation.error as Error)?.message}
        </div>
      )}
    </section>
  );
}

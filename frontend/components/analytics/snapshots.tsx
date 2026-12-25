'use client';

import React from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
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
import { Search } from 'lucide-react';
import {
  useSnapshots,
  useCreateSnapshot,
  AnalyticsSnapshot,
  AnalyticsPlatform,
  AnalyticsMetricType,
} from '@/hooks/useAnalytics';

const PLATFORM_OPTIONS: Array<{ value: AnalyticsPlatform; label: string }> = [
  { value: 'youtube', label: 'YouTube' },
  { value: 'instagram', label: 'Instagram' },
  { value: 'facebook', label: 'Facebook' },
  { value: 'tiktok', label: 'TikTok' },
];

const METRIC_OPTIONS: Array<{ value: AnalyticsMetricType; label: string }> = [
  { value: 'views', label: 'Views' },
  { value: 'engagement', label: 'Engagement' },
  { value: 'likes', label: 'Likes' },
  { value: 'shares', label: 'Shares' },
  { value: 'comments', label: 'Comments' },
  { value: 'reach', label: 'Reach' },
];

export function AnalyticsSnapshots() {
  const { data, isLoading, error } = useSnapshots({ page_size: 50 });
  const createSnapshot = useCreateSnapshot();

  const snapshots: AnalyticsSnapshot[] = data?.items ?? [];

  const [openCreate, setOpenCreate] = React.useState(false);
  const [formData, setFormData] = React.useState<{
    platform: AnalyticsPlatform;
    metric_type: AnalyticsMetricType;
    metric_value: string;
    recorded_at: string;
  }>({
    platform: 'youtube',
    metric_type: 'views',
    metric_value: '',
    recorded_at: '',
  });

  const [createError, setCreateError] = React.useState<string | null>(null);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError(null);
    try {
      await createSnapshot.mutateAsync({
        platform: formData.platform,
        metric_type: formData.metric_type,
        metric_value: parseFloat(formData.metric_value),
        recorded_at: formData.recorded_at || new Date().toISOString(),
      });
      setOpenCreate(false);
      setFormData({
        platform: 'youtube',
        metric_type: 'views',
        metric_value: '',
        recorded_at: '',
      });
    } catch {
      setCreateError('Failed to create snapshot');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-surface-900 dark:text-surface-100">
            Analytics Snapshots
          </h1>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            View and record platform performance snapshots.
          </p>
        </div>
        <Button onClick={() => setOpenCreate(true)} variant="primary">
          <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 6v6m0 0v6m0-6h6m-6 0H6"
            />
          </svg>
          Record Snapshot
        </Button>
      </div>

      {error && (
        <Card variant="outlined" className="rounded-lg border border-red-200 p-4">
          <CardHeader>
            <CardTitle>Load Failed</CardTitle>
          </CardHeader>
          <CardContent>
            {error instanceof Error ? error.message : 'Failed to load snapshots'}
          </CardContent>
        </Card>
      )}

      {/* Create Snapshot Card */}
      {openCreate && (
        <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
          <CardHeader>
            <CardTitle>Record New Snapshot</CardTitle>
            <CardDescription>
              Enter a platform metric snapshot for workspace tracking.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-4">
              {createError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                  {createError}
                </div>
              )}
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <Label htmlFor="snapshot-platform">Platform</Label>
                  <Select
                    id="snapshot-platform"
                    value={formData.platform}
                    onValueChange={(value) =>
                      setFormData((prev) => ({ ...prev, platform: value as AnalyticsPlatform }))
                    }
                    options={PLATFORM_OPTIONS}
                  />
                </div>
                <div>
                  <Label htmlFor="snapshot-metric-type">Metric Type</Label>
                  <Select
                    id="snapshot-metric-type"
                    value={formData.metric_type}
                    onValueChange={(value) =>
                      setFormData((prev) => ({
                        ...prev,
                        metric_type: value as AnalyticsMetricType,
                      }))
                    }
                    options={METRIC_OPTIONS}
                  />
                </div>
                <div>
                  <Label htmlFor="snapshot-metric-value">Metric Value</Label>
                  <Input
                    id="snapshot-metric-value"
                    type="number"
                    value={formData.metric_value}
                    onChange={(e) =>
                      setFormData((prev) => ({ ...prev, metric_value: e.target.value }))
                    }
                    placeholder="e.g. 1250.5"
                  />
                </div>
                <div>
                  <Label htmlFor="snapshot-recorded-at">Recorded At (UTC)</Label>
                  <Input
                    id="snapshot-recorded-at"
                    type="datetime-local"
                    value={formData.recorded_at}
                    onChange={(e) =>
                      setFormData((prev) => ({ ...prev, recorded_at: e.target.value }))
                    }
                  />
                </div>
              </div>
              <CardFooter className="flex justify-end gap-2 border-t pt-4">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setOpenCreate(false);
                    setCreateError(null);
                  }}
                  disabled={createSnapshot.isPending}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={createSnapshot.isPending || !formData.metric_value}>
                  {createSnapshot.isPending ? 'Recording...' : 'Record Snapshot'}
                </Button>
              </CardFooter>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Snapshot List */}
      <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
        <CardHeader>
          <CardTitle>Snapshots</CardTitle>
          <CardDescription>{snapshots.length} snapshot(s) recorded.</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex h-64 items-center justify-center">
              <div className="h-8 w-32 animate-pulse rounded-lg bg-surface-200 dark:bg-surface-700" />
            </div>
          ) : snapshots.length === 0 ? (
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
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                />
              </svg>
              <p>No snapshots recorded yet.</p>
              <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
                Use &quot;Record Snapshot&quot; to add your first metric snapshot.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Platform</TableHead>
                    <TableHead>Metric Type</TableHead>
                    <TableHead>Metric Value</TableHead>
                    <TableHead className="text-right">Recorded At</TableHead>
                    <TableHead className="text-right">Snapshot Date</TableHead>
                    <TableHead className="text-right">Created At</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {snapshots.map((snapshot) => (
                    <TableRow key={snapshot.id}>
                      <TableCell>
                        <Badge variant="secondary">{snapshot.platform}</Badge>
                      </TableCell>
                      <TableCell>{snapshot.metric_type}</TableCell>
                      <TableCell className="font-mono text-sm">
                        {snapshot.metric_value.toFixed(1)}
                      </TableCell>
                      <TableCell className="text-right text-xs text-surface-500 dark:text-surface-400">
                        {new Date(snapshot.recorded_at).toLocaleString()}
                      </TableCell>
                      <TableCell className="text-right text-xs text-surface-500 dark:text-surface-400">
                        {new Date(snapshot.snapshot_date).toLocaleDateString()}
                      </TableCell>
                      <TableCell className="text-right text-xs text-surface-500 dark:text-surface-400">
                        {new Date(snapshot.created_at).toLocaleString()}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default AnalyticsSnapshots;

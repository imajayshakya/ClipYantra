'use client';

import { useEffect, useState } from 'react';
import { Clock, ArrowLeft, Trash2, Pause, Play, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import {
  useSchedule,
  useUpdateSchedule,
  useDeleteSchedule,
  PublishingSchedule,
  PublishingScheduleUpdate,
} from '@/hooks/usePublishing';

const STATE_LABELS: Record<string, string> = {
  active: 'Active',
  paused: 'Paused',
  completed: 'Completed',
  expired: 'Expired',
};

const STATE_VARIANTS: Record<string, 'default' | 'secondary' | 'outline' | 'destructive'> = {
  active: 'default',
  paused: 'secondary',
  completed: 'outline',
  expired: 'destructive',
};

interface ScheduleDetailProps {
  scheduleId: string | null;
  onBack?: () => void;
  onDelete?: () => void;
  className?: string;
}

export function ScheduleDetail({ scheduleId, onBack, onDelete, className }: ScheduleDetailProps) {
  const { data: schedule, isLoading, error, refetch } = useSchedule(scheduleId);
  const updateMutation = useUpdateSchedule();
  const deleteMutation = useDeleteSchedule();

  const [editing, setEditing] = useState(false);
  const [formData, setFormData] = useState<PublishingScheduleUpdate>({});
  const [editError, setEditError] = useState<string | null>(null);

  const handlePauseResume = async () => {
    if (!schedule) return;
    try {
      await updateMutation.mutateAsync({
        id: schedule.id,
        data: { state: schedule.state === 'active' ? 'paused' : 'active' },
      });
      setEditing(false);
      refetch();
    } catch {
      // Error handled by mutation state
    }
  };

  const handleCancel = async () => {
    if (!schedule) return;
    if (!window.confirm('Are you sure you want to cancel this schedule?')) return;
    try {
      await deleteMutation.mutateAsync(schedule.id);
      onDelete?.();
    } catch {
      // Error handled by mutation state
    }
  };

  const handleSave = async () => {
    setEditError(null);
    const updates: PublishingScheduleUpdate = { ...formData };
    if (updates.recurrence_count !== undefined && updates.recurrence_count !== null) {
      updates.recurrence_count = parseInt(String(updates.recurrence_count), 10) || undefined;
    }
    try {
      if (!schedule) return;
      await updateMutation.mutateAsync({ id: schedule.id, data: updates });
      setEditing(false);
      refetch();
    } catch {
      setEditError('Failed to update schedule');
    }
  };

  useEffect(() => {
    if (schedule) {
      setFormData({
        cron_expression: schedule.cron_expression,
        next_run_at: schedule.next_run_at,
        state: schedule.state,
        category: schedule.category,
        social_account_id: schedule.social_account_id,
        clip_version_id: schedule.clip_version_id,
        metadata: schedule.metadata,
      });
    }
  }, [schedule]);

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          Loading schedule...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <Trash2 className="h-5 w-5" />
          <span>Schedule not found</span>
        </div>
      </Card>
    );
  }

  if (!schedule) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-surface-500 dark:text-surface-400">
          <ArrowLeft className="h-5 w-5" />
          <span onClick={onBack} className="cursor-pointer underline">
            Back to schedules
          </span>
          <span>Schedule not found</span>
        </div>
      </Card>
    );
  }

  const accountName = schedule.social_account_id;
  const nextRun = schedule.next_run_at ? new Date(schedule.next_run_at).toLocaleString() : '—';

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {onBack && (
              <Button variant="outline" size="sm" onClick={onBack} aria-label="Back to schedules">
                <ArrowLeft className="h-4 w-4" />
                Back
              </Button>
            )}
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => handlePauseResume()}
              disabled={updateMutation.isPending}
              aria-label={schedule.state === 'active' ? 'Pause schedule' : 'Resume schedule'}
            >
              {schedule.state === 'active' ? (
                <Pause className="h-4 w-4" />
              ) : (
                <Play className="h-4 w-4" />
              )}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleCancel}
              disabled={deleteMutation.isPending}
              aria-label="Cancel schedule"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Schedule Details
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Recurring cron-based publishing schedule.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Account
            </Label>
            <p className="truncate text-sm text-surface-900 dark:text-surface-100">{accountName}</p>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Category
            </Label>
            <p className="text-sm text-surface-900 dark:text-surface-100">{schedule.category}</p>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Cron Expression
            </Label>
            <p className="font-mono text-sm text-surface-900 dark:text-surface-100">
              {schedule.cron_expression}
            </p>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Next Run
            </Label>
            <p className="text-sm text-surface-900 dark:text-surface-100">{nextRun}</p>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Recurrences Remaining
            </Label>
            <p className="text-sm text-surface-900 dark:text-surface-100">
              {schedule.recurrence_count ?? 'Unlimited'}
            </p>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              State
            </Label>
            <Badge variant={STATE_VARIANTS[schedule.state] ?? 'secondary'}>
              {STATE_LABELS[schedule.state] ?? schedule.state}
            </Badge>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Created At
            </Label>
            <p className="text-sm text-surface-900 dark:text-surface-100">
              {new Date(schedule.created_at).toLocaleString()}
            </p>
          </div>
          <div className="col-span-full md:col-span-1">
            <Label className="mb-1 block text-xs font-medium text-surface-500 dark:text-surface-400">
              Updated At
            </Label>
            <p className="text-sm text-surface-900 dark:text-surface-100">
              {new Date(schedule.updated_at).toLocaleString()}
            </p>
          </div>
        </div>

        {/* Inline edit form */}
        {editing && (
          <div className="space-y-4 rounded-xl border border-surface-200 p-4 dark:border-surface-700">
            <Label className="mb-2 block text-sm font-medium">Edit Schedule</Label>
            {editError && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                {editError}
              </div>
            )}
            <div className="grid gap-4 md:grid-cols-2">
              <div className="col-span-full">
                <Label htmlFor="detail-cron">Cron Expression</Label>
                <Input
                  id="detail-cron"
                  value={formData.cron_expression ?? ''}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, cron_expression: e.target.value }))
                  }
                  placeholder="0 9 * * *"
                  leftIcon={<Clock className="h-4 w-4" />}
                />
              </div>
              <div className="col-span-full">
                <Label htmlFor="detail-next-run">Next Run At (UTC)</Label>
                <Input
                  id="detail-next-run"
                  type="datetime-local"
                  value={formData.next_run_at ?? ''}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, next_run_at: e.target.value || null }))
                  }
                  placeholder="YYYY-MM-DDTHH:MM"
                />
              </div>
              <div className="col-span-full">
                <Label htmlFor="detail-category">Category</Label>
                <Input
                  id="detail-category"
                  value={formData.category ?? ''}
                  onChange={(e) => setFormData((prev) => ({ ...prev, category: e.target.value }))}
                  placeholder="reels"
                />
              </div>
              <div className="col-span-full">
                <Label htmlFor="detail-recurrence">Recurrence Count</Label>
                <Input
                  id="detail-recurrence"
                  type="number"
                  value={String(formData.recurrence_count ?? '')}
                  onChange={(e) =>
                    setFormData((prev) => ({
                      ...prev,
                      recurrence_count: e.target.value ? parseInt(e.target.value, 10) : null,
                    }))
                  }
                  placeholder="null = unlimited"
                />
              </div>
              <div className="col-span-full">
                <Label htmlFor="detail-state">State</Label>
                <Input
                  id="detail-state"
                  value={formData.state ?? ''}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, state: e.target.value as any }))
                  }
                  placeholder="active | paused | completed | expired"
                />
              </div>
            </div>
            <CardFooter className="flex justify-end gap-2 border-t pt-4">
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setEditing(false);
                  setEditError(null);
                }}
                disabled={updateMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                type="button"
                variant="primary"
                onClick={handleSave}
                disabled={updateMutation.isPending}
              >
                {updateMutation.isPending ? (
                  <>
                    <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  'Save Changes'
                )}
              </Button>
            </CardFooter>
          </div>
        )}

        {!editing && (
          <div className="flex justify-end">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setEditing(true)}
              disabled={updateMutation.isPending || deleteMutation.isPending}
            >
              Edit Schedule
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}

export default ScheduleDetail;

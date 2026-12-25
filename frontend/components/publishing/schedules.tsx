'use client';

import { useState } from 'react';
import { Clock, Plus, Trash2, RefreshCw, Pause, Play } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import {
  useSchedules,
  useCreateSchedule,
  useUpdateSchedule,
  useDeleteSchedule,
  PublishingSchedule,
  PublishingScheduleCreate,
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

const CATEGORIES = [
  { value: 'shorts', label: 'Shorts' },
  { value: 'reels', label: 'Reels' },
  { value: 'tiktok', label: 'TikTok' },
  { value: 'feed', label: 'Feed' },
  { value: 'story', label: 'Story' },
];

interface SchedulesProps {
  accounts: Array<{ id: string; username: string; platform: string }>;
  className?: string;
}

export function Schedules({ accounts, className }: SchedulesProps) {
  const { data, isLoading, error, refetch } = useSchedules();
  const createMutation = useCreateSchedule();
  const updateMutation = useUpdateSchedule();
  const deleteMutation = useDeleteSchedule();

  const schedules: PublishingSchedule[] = data?.items ?? [];

  const [openCreate, setOpenCreate] = useState(false);
  const [formData, setFormData] = useState<PublishingScheduleCreate>({
    social_account_id: '',
    category: 'reels',
    metadata: null,
    cron_expression: '0 9 * * *',
    recurrence_count: null,
    next_run_at: null,
    state: 'active',
  });
  const [createError, setCreateError] = useState<string | null>(null);

  const handlePauseResume = async (schedule: PublishingSchedule) => {
    try {
      await updateMutation.mutateAsync({
        id: schedule.id,
        data: { state: schedule.state === 'active' ? 'paused' : 'active' },
      });
      refetch();
    } catch {
      // Error handled by mutation state
    }
  };

  const handleCancel = async (id: string) => {
    if (!window.confirm('Are you sure you want to cancel this schedule?')) return;
    try {
      await deleteMutation.mutateAsync(id);
      refetch();
    } catch {
      // Error handled by mutation state
    }
  };

  const handleCreate = async () => {
    setCreateError(null);
    if (!formData.social_account_id) {
      setCreateError('Please select a social account');
      return;
    }
    try {
      await createMutation.mutateAsync(formData);
      setOpenCreate(false);
      setFormData({
        social_account_id: '',
        category: 'reels',
        metadata: null,
        cron_expression: '0 9 * * *',
        recurrence_count: null,
        next_run_at: null,
        state: 'active',
      });
      refetch();
    } catch {
      setCreateError('Failed to create schedule');
    }
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          Loading schedules...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <Trash2 className="h-5 w-5" />
          <span>Failed to load schedules</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
              Publishing Schedules
            </h2>
            <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
              Manage recurring cron-based publishing schedules.
            </p>
          </div>
          <Button
            onClick={() => setOpenCreate(true)}
            disabled={createMutation.isPending}
            variant="primary"
          >
            <Plus className="mr-2 h-4 w-4" />
            {createMutation.isPending ? 'Creating...' : 'Create Schedule'}
          </Button>
        </div>

        {/* Create Schedule Dialog (inline) */}
        {openCreate && (
          <div className="space-y-4 rounded-xl border border-surface-200 p-4 dark:border-surface-700">
            <Label className="mb-2 block text-sm font-medium">Create Recurring Schedule</Label>
            {createError && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                {createError}
              </div>
            )}
            <div className="grid gap-4 md:grid-cols-2">
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="schedule-account">Social Account</Label>
                <Select
                  id="schedule-account"
                  value={formData.social_account_id}
                  onValueChange={(value) =>
                    setFormData((prev) => ({ ...prev, social_account_id: value }))
                  }
                  placeholder="Select account"
                  options={accounts.map((a) => ({
                    value: a.id,
                    label: `${a.username} (${a.platform})`,
                  }))}
                  required
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="schedule-category">Category</Label>
                <Select
                  id="schedule-category"
                  value={formData.category}
                  onValueChange={(value) => setFormData((prev) => ({ ...prev, category: value }))}
                  options={CATEGORIES}
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="schedule-cron">Cron Expression</Label>
                <Input
                  id="schedule-cron"
                  value={formData.cron_expression}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, cron_expression: e.target.value }))
                  }
                  placeholder="0 9 * * *"
                  leftIcon={<Clock className="h-4 w-4" />}
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="schedule-recurrence">Recurrence Count (null = unlimited)</Label>
                <Input
                  id="schedule-recurrence"
                  type="number"
                  value={String(formData.recurrence_count ?? '')}
                  onChange={(e) =>
                    setFormData((prev) => ({
                      ...prev,
                      recurrence_count: e.target.value ? parseInt(e.target.value, 10) : null,
                    }))
                  }
                  placeholder="5"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="schedule-next-run">Next Run At (UTC)</Label>
                <Input
                  id="schedule-next-run"
                  type="datetime-local"
                  value={formData.next_run_at ?? ''}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, next_run_at: e.target.value || null }))
                  }
                  placeholder="YYYY-MM-DDTHH:MM"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="schedule-state">Initial State</Label>
                <Select
                  id="schedule-state"
                  value={formData.state ?? 'active'}
                  onValueChange={(value) =>
                    setFormData((prev) => ({
                      ...prev,
                      state: value as 'active' | 'paused' | 'completed' | 'expired',
                    }))
                  }
                  options={[
                    { value: 'active', label: 'Active' },
                    { value: 'paused', label: 'Paused' },
                  ]}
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
                disabled={createMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                type="button"
                variant="primary"
                onClick={handleCreate}
                disabled={createMutation.isPending || !formData.social_account_id}
              >
                {createMutation.isPending ? (
                  <>
                    <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                    Creating...
                  </>
                ) : (
                  'Create Schedule'
                )}
              </Button>
            </CardFooter>
          </div>
        )}

        {/* Schedule List */}
        {schedules.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
            <p>No publishing schedules configured.</p>
            <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
              Create a schedule to auto-publish clips on a cron cadence.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {schedules.map((schedule) => {
              const account = accounts.find((a) => a.id === schedule.social_account_id);
              return (
                <Card
                  key={schedule.id}
                  variant="outlined"
                  padding="sm"
                  className="flex items-center justify-between gap-4"
                >
                  <div className="min-w-0 flex-1">
                    <div className="mb-1 flex items-center justify-between">
                      <p className="truncate text-sm font-medium text-surface-900 dark:text-surface-100">
                        {account
                          ? `${account.username} (${account.platform})`
                          : schedule.social_account_id}
                      </p>
                      <Badge variant={STATE_VARIANTS[schedule.state] ?? 'secondary'} size="sm">
                        {STATE_LABELS[schedule.state] ?? schedule.state}
                      </Badge>
                    </div>
                    <p className="text-xs text-surface-500 dark:text-surface-400">
                      Category: {schedule.category} &bull; Cron: {schedule.cron_expression}
                    </p>
                    {schedule.next_run_at && (
                      <p className="text-xs text-surface-500 dark:text-surface-400">
                        Next run: {new Date(schedule.next_run_at).toLocaleString()}
                      </p>
                    )}
                    {schedule.recurrence_count !== null && (
                      <p className="text-xs text-surface-500 dark:text-surface-400">
                        Recurrences remaining: {schedule.recurrence_count}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handlePauseResume(schedule)}
                      disabled={updateMutation.isPending}
                      aria-label={
                        schedule.state === 'active' ? 'Pause schedule' : 'Resume schedule'
                      }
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
                      onClick={() => handleCancel(schedule.id)}
                      disabled={deleteMutation.isPending}
                      aria-label="Cancel schedule"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </Card>
  );
}

export default Schedules;

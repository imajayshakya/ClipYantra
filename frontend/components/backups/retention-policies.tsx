'use client';

import { useState } from 'react';
import { Clock, AlertCircle, Trash2, Plus, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { Table, TableHeader, TableBody, TableFooter, TableRow, TableHead, TableCell, TableCaption } from '@/components/ui/table';
import {
  useRetentionPolicies,
  useCreateRetentionPolicy,
  useUpdateRetentionPolicy,
  useDeleteRetentionPolicy,
  RetentionPolicy,
  RetentionPolicyCreate,
  RetentionPolicyUpdate,
} from '@/hooks/useBackups';

interface RetentionPoliciesProps {
  className?: string;
}

export function BackupRetentionPolicies({ className }: RetentionPoliciesProps) {
  const { data, isLoading, error, refetch } = useRetentionPolicies();
  const createMutation = useCreateRetentionPolicy();
  const updateMutation = useUpdateRetentionPolicy();
  const deleteMutation = useDeleteRetentionPolicy();

  const policies: RetentionPolicy[] = data ?? [];

  const [openCreate, setOpenCreate] = useState(false);
  const [formData, setFormData] = useState<RetentionPolicyCreate>({
    name: '',
    schedule_cron: '0 2 * * *',
    retention_daily_count: 7,
    retention_weekly_count: 4,
    retention_monthly_count: 6,
    retention_max_age_days: 90,
    is_active: true,
  });
  const [createError, setCreateError] = useState<string | null>(null);

  const handleCreate = async () => {
    setCreateError(null);
    if (!formData.name) {
      setCreateError('Please enter a policy name');
      return;
    }
    try {
      await createMutation.mutateAsync(formData);
      setOpenCreate(false);
      setFormData({
        name: '',
        schedule_cron: '0 2 * * *',
        retention_daily_count: 7,
        retention_weekly_count: 4,
        retention_monthly_count: 6,
        retention_max_age_days: 90,
        is_active: true,
      });
      refetch();
    } catch {
      setCreateError('Failed to create retention policy');
    }
  };

  const handleToggle = async (policy: RetentionPolicy) => {
    try {
      await updateMutation.mutateAsync({
        id: policy.id,
        data: { is_active: !policy.is_active },
      });
      refetch();
    } catch {
      // Error handled by mutation state
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Are you sure you want to delete this retention policy?')) return;
    try {
      await deleteMutation.mutateAsync(id);
      refetch();
    } catch {
      // Error handled by mutation state
    }
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          Loading retention policies...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertCircle className="h-5 w-5" />
          <span>Failed to load retention policies</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Retention Policies</CardTitle>
            <CardDescription>
              Configure how long backups are retained before automatic pruning.
            </CardDescription>
          </div>
          <Button
            onClick={() => setOpenCreate(true)}
            disabled={createMutation.isPending}
            variant="primary"
          >
            <Plus className="mr-2 h-4 w-4" />
            {createMutation.isPending ? 'Creating...' : 'Add Policy'}
          </Button>
        </div>

        {/* Create Policy Form */}
        {openCreate && (
          <div className="space-y-4 rounded-xl border border-surface-200 p-4 dark:border-surface-700">
            <Label className="mb-2 block text-sm font-medium">Create Retention Policy</Label>
            {createError && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                {createError}
              </div>
            )}
            <div className="grid gap-4 md:grid-cols-2">
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-name">Policy Name</Label>
                <Input
                  id="policy-name"
                  value={formData.name}
                  onChange={(e) => setFormData((prev) => ({ ...prev, name: e.target.value }))}
                  placeholder="e.g., Daily Retention"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-cron">Schedule (Cron)</Label>
                <Input
                  id="policy-cron"
                  value={formData.schedule_cron}
                  onChange={(e) => setFormData((prev) => ({ ...prev, schedule_cron: e.target.value }))}
                  placeholder="0 2 * * *"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-daily">Daily Keep Count</Label>
                <Input
                  id="policy-daily"
                  type="number"
                  value={String(formData.retention_daily_count)}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, retention_daily_count: parseInt(e.target.value, 10) || 0 }))
                  }
                  placeholder="7"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-weekly">Weekly Keep Count</Label>
                <Input
                  id="policy-weekly"
                  type="number"
                  value={String(formData.retention_weekly_count)}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, retention_weekly_count: parseInt(e.target.value, 10) || 0 }))
                  }
                  placeholder="4"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-monthly">Monthly Keep Count</Label>
                <Input
                  id="policy-monthly"
                  type="number"
                  value={String(formData.retention_monthly_count)}
                  onChange={(e) =>
                    setFormData((prev) => ({ ...prev, retention_monthly_count: parseInt(e.target.value, 10) || 0 }))
                  }
                  placeholder="6"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-max-age">Max Age (days)</Label>
                <Input
                  id="policy-max-age"
                  type="number"
                  value={String(formData.retention_max_age_days ?? '')}
                  onChange={(e) =>
                    setFormData((prev) => ({
                      ...prev,
                      retention_max_age_days: e.target.value ? parseInt(e.target.value, 10) : null,
                    }))
                  }
                  placeholder="90"
                />
              </div>
              <div className="col-span-full md:col-span-1">
                <Label htmlFor="policy-active">Active</Label>
                <Select
                  id="policy-active"
                  value={String(formData.is_active ?? true)}
                  onValueChange={(value) => setFormData((prev) => ({ ...prev, is_active: value === 'true' }))}
                >
                  <option value="true">Yes</option>
                  <option value="false">No</option>
                </Select>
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
                disabled={createMutation.isPending || !formData.name}
              >
                {createMutation.isPending ? (
                  <>
                    <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                    Creating...
                  </>
                ) : (
                  'Create Policy'
                )}
              </Button>
            </CardFooter>
          </div>
        )}

        {/* Policy List */}
        {policies.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
            <p>No retention policies configured.</p>
            <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
              Create a policy to automatically prune expired backups.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Schedule</TableHead>
                  <TableHead>Daily Keep</TableHead>
                  <TableHead>Weekly Keep</TableHead>
                  <TableHead>Monthly Keep</TableHead>
                  <TableHead>Max Age (days)</TableHead>
                  <TableHead>Active</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {policies.map((policy) => (
                  <TableRow key={policy.id}>
                    <TableCell className="font-medium text-surface-900 dark:text-surface-100">
                      {policy.name}
                    </TableCell>
                    <TableCell className="font-mono text-xs">{policy.schedule_cron}</TableCell>
                    <TableCell className="font-mono text-xs">{policy.retention_daily_count}</TableCell>
                    <TableCell className="font-mono text-xs">{policy.retention_weekly_count}</TableCell>
                    <TableCell className="font-mono text-xs">{policy.retention_monthly_count}</TableCell>
                    <TableCell className="font-mono text-xs">{policy.retention_max_age_days}</TableCell>
                    <TableCell>
                      <Badge
                        variant={policy.is_active ? 'success' : 'secondary'}
                        size="sm"
                      >
                        {policy.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex items-center gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleToggle(policy)}
                          disabled={updateMutation.isPending}
                          aria-label={policy.is_active ? 'Deactivate policy' : 'Activate policy'}
                        >
                          {policy.is_active ? (
                            <span className="text-red-600 dark:text-red-400">Deactivate</span>
                          ) : (
                            <span className="text-green-600 dark:text-green-400">Activate</span>
                          )}
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleDelete(policy.id)}
                          disabled={deleteMutation.isPending}
                          aria-label="Delete policy"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
              <TableFooter>
                <TableRow>
                  <TableCaption>
                    {policies.length} retention policy(ies)
                  </TableCaption>
                </TableRow>
              </TableFooter>
            </Table>
          </div>
        )}
      </div>
    </Card>
  );
}

export default BackupRetentionPolicies;

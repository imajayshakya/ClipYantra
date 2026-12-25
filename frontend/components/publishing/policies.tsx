'use client';

import { useState } from 'react';
import { AlertCircle, Loader2, Settings } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import {
  usePublishingPolicies,
  useCreatePublishingPolicy,
  useUpdatePublishingPolicy,
  PublishingPolicy,
} from '@/hooks/usePublishing';

interface PublishingPoliciesProps {
  className?: string;
  socialAccounts?: Array<{ id: string; username: string; platform: string }>;
}

const MODE_LABELS: Record<string, string> = {
  manual: 'Manual',
  automatic: 'Automatic',
  hybrid: 'Hybrid',
};

const MODE_DESCRIPTIONS: Record<string, string> = {
  manual: 'Publish only when you manually approve each post.',
  automatic: 'Publish automatically without approval.',
  hybrid: 'Suggest posts for approval before publishing.',
};

export function PublishingPolicies({ className, socialAccounts }: PublishingPoliciesProps) {
  const { data: policies, isLoading, error, refetch } = usePublishingPolicies();
  const createMutation = useCreatePublishingPolicy();
  const updateMutation = useUpdatePublishingPolicy();

  const [editingId, setEditingId] = useState<string | null>(null);
  const [newMode, setNewMode] = useState<'manual' | 'automatic' | 'hybrid'>('manual');

  const policyList: PublishingPolicy[] = policies ?? [];

  const handleUpdatePolicy = async (policy: PublishingPolicy) => {
    setEditingId(policy.id);
    try {
      await updateMutation.mutateAsync({
        id: policy.id,
        data: { mode: newMode },
      });
      setEditingId(null);
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const handleCreatePolicy = async () => {
    try {
      await createMutation.mutateAsync({
        category: 'default',
        mode: newMode,
      });
      setNewMode('manual');
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          Loading publishing policies...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertCircle className="h-5 w-5" />
          <span>Failed to load publishing policies</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Publishing Policies
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Configure how content is published to your connected social accounts.
          </p>
        </div>

        {/* Create Policy */}
        <div className="rounded-xl border border-surface-200 p-4 dark:border-surface-700">
          <Label className="mb-2 block text-sm font-medium">Create Default Policy</Label>
          <div className="flex items-center gap-3">
            <Label
              htmlFor="new-policy-mode"
              className="text-sm text-surface-600 dark:text-surface-400"
            >
              Mode:
            </Label>
            <select
              id="new-policy-mode"
              value={newMode}
              onChange={(e) => setNewMode(e.target.value as any)}
              className="border-input bg-background rounded-lg border px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-1 focus:ring-brand-600"
            >
              <option value="manual">Manual</option>
              <option value="automatic">Automatic</option>
              <option value="hybrid">Hybrid</option>
            </select>
            <Button onClick={handleCreatePolicy} disabled={createMutation.isPending} size="sm">
              {createMutation.isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Creating...
                </>
              ) : (
                'Create Policy'
              )}
            </Button>
          </div>
          <p className="mt-2 text-xs text-surface-500 dark:text-surface-400">
            {MODE_DESCRIPTIONS[newMode]}
          </p>
        </div>

        {/* Policy List */}
        <div>
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-surface-400" />
              <span className="text-sm font-medium text-surface-600 dark:text-surface-400">
                Account Policies
              </span>
            </div>
          </div>

          {policyList.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
              <p>No publishing policies configured.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {policyList.map((policy) => {
                const isEditing = editingId === policy.id;
                const account = socialAccounts?.find((a) => a.id === policy.social_account_id);
                return (
                  <Card
                    key={policy.id}
                    variant="outlined"
                    padding="sm"
                    className={isEditing ? 'ring-1 ring-brand-600' : ''}
                  >
                    {isEditing ? (
                      <div className="space-y-3">
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium text-surface-700 dark:text-surface-300">
                            {account?.username || 'Default Policy'}
                          </span>
                          <Badge variant="default" size="sm">
                            Editing
                          </Badge>
                        </div>
                        <div className="flex items-center gap-3">
                          <Label className="text-xs font-medium text-surface-500 dark:text-surface-400">
                            Mode:
                          </Label>
                          <select
                            value={newMode}
                            onChange={(e) => setNewMode(e.target.value as any)}
                            className="border-input bg-background rounded-lg border px-2 py-1 text-xs outline-none focus:border-brand-600 focus:ring-1 focus:ring-brand-600"
                          >
                            <option value="manual">Manual</option>
                            <option value="automatic">Automatic</option>
                            <option value="hybrid">Hybrid</option>
                          </select>
                          <Button
                            onClick={() => handleUpdatePolicy(policy)}
                            disabled={updateMutation.isPending}
                            size="sm"
                          >
                            {updateMutation.isPending ? (
                              <Loader2 className="mr-1 h-3 w-3 animate-spin" />
                            ) : (
                              'Save'
                            )}
                          </Button>
                          <Button variant="outline" onClick={() => setEditingId(null)} size="sm">
                            Cancel
                          </Button>
                        </div>
                        <p className="mt-1 text-xs text-surface-400 dark:text-surface-500">
                          {MODE_DESCRIPTIONS[newMode]}
                        </p>
                      </div>
                    ) : (
                      <div className="flex items-center justify-between gap-4">
                        <div className="flex min-w-0 flex-1 items-center gap-3">
                          <div className="flex items-center gap-2">
                            <div
                              className={`flex h-8 w-8 items-center justify-center rounded-full ${
                                account?.platform === 'instagram'
                                  ? 'bg-gradient-to-br from-purple-400 via-pink-500 to-red-500'
                                  : account?.platform === 'facebook'
                                    ? 'bg-blue-600'
                                    : 'bg-red-600'
                              } shrink-0 text-white`}
                            >
                              {account?.platform.charAt(0).toUpperCase() || 'P'}
                            </div>
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium text-surface-900 dark:text-surface-100">
                                {account?.username || 'Default Policy'}
                              </p>
                              <p className="truncate text-xs text-surface-500 dark:text-surface-400">
                                Category: {policy.category}
                              </p>
                            </div>
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center gap-2">
                          <Badge variant="outline" size="sm">
                            {MODE_LABELS[policy.mode] ?? policy.mode}
                          </Badge>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setEditingId(policy.id);
                              setNewMode(policy.mode as any);
                            }}
                            disabled={updateMutation.isPending}
                            aria-label={`Edit policy for ${account?.username || 'default'}`}
                          >
                            <Settings className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    )}
                  </Card>
                );
              })}
            </div>
          )}
        </div>

        {updateMutation.isError && (
          <div className="flex items-center gap-2 rounded-lg border border-red-100 bg-red-50 p-3 dark:border-red-800/30 dark:bg-red-900/10">
            <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
            <span className="text-sm text-red-700 dark:text-red-400">
              Failed to update policy. Please try again.
            </span>
          </div>
        )}
      </div>
    </Card>
  );
}

export default PublishingPolicies;

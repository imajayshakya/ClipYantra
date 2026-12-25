'use client';

import { useState } from 'react';
import { AlertTriangle, Plus, Trash2, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import {
  usePolicyRules,
  useCreatePolicyRule,
  PublishingPolicyRule,
  PublishingPolicyRuleCreate,
  PublishingPolicyRuleAction,
} from '@/hooks/usePublishing';

const CONDITION_TYPES = [
  { value: 'clip_count', label: 'Clip Count' },
  { value: 'engagement_threshold', label: 'Engagement Threshold' },
  { value: 'approval_status', label: 'Approval Status' },
  { value: 'category', label: 'Category' },
  { value: 'platform', label: 'Platform' },
];

const ACTION_TYPES = [
  { value: 'auto_publish', label: 'Auto-Publish' },
  { value: 'require_approval', label: 'Require Approval' },
  { value: 'skip', label: 'Skip' },
];

const CONDITION_VARIANTS: Record<string, 'default' | 'secondary' | 'outline'> = {
  auto_publish: 'default',
  require_approval: 'secondary',
  skip: 'outline',
};

interface PolicyRulesProps {
  policyId: string;
  className?: string;
}

export function PolicyRules({ policyId, className }: PolicyRulesProps) {
  const { data, isLoading, error, refetch } = usePolicyRules(policyId);
  const createMutation = useCreatePolicyRule();

  const rules: PublishingPolicyRule[] = data?.items ?? [];

  const [formData, setFormData] = useState<PublishingPolicyRuleCreate>({
    condition_type: 'clip_count',
    condition_value: '',
    action: 'auto_publish',
    priority: 1,
  });
  const [createError, setCreateError] = useState<string | null>(null);

  const handleCreate = async () => {
    setCreateError(null);
    try {
      await createMutation.mutateAsync({ policyId, data: formData });
      setFormData({
        condition_type: 'clip_count',
        condition_value: '',
        action: 'auto_publish',
        priority: 1,
      });
      refetch();
    } catch {
      setCreateError('Failed to create policy rule');
    }
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          Loading policy rules...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <Trash2 className="h-5 w-5" />
          <span>Failed to load policy rules</span>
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
              Auto-Publish Policy Rules
            </h2>
            <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
              Rules evaluate conditions and trigger automatic/hybrid publishing.
            </p>
          </div>
          <Button onClick={() => {}} variant="secondary" size="sm" disabled>
            <AlertTriangle className="mr-2 h-4 w-4" />
            Policy: {policyId}
          </Button>
        </div>

        {/* Create Rule Form */}
        <div className="space-y-4 rounded-xl border border-surface-200 p-4 dark:border-surface-700">
          <Label className="mb-2 block text-sm font-medium">Add Auto-Publish Rule</Label>
          {createError && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
              {createError}
            </div>
          )}
          <div className="grid gap-4 md:grid-cols-4">
            <div className="col-span-full md:col-span-1">
              <Label htmlFor="rule-condition">Condition Type</Label>
              <Select
                id="rule-condition"
                value={formData.condition_type}
                onValueChange={(value) =>
                  setFormData((prev) => ({ ...prev, condition_type: value }))
                }
                options={CONDITION_TYPES as { value: string; label: string }[]}
              />
            </div>
            <div className="col-span-full md:col-span-1">
              <Label htmlFor="rule-value">Condition Value</Label>
              <Input
                id="rule-value"
                value={String(formData.condition_value ?? '')}
                onChange={(e) =>
                  setFormData((prev) => ({
                    ...prev,
                    condition_value: e.target.value || '',
                  }))
                }
                placeholder="e.g. 5"
              />
            </div>
            <div className="col-span-full md:col-span-1">
              <Label htmlFor="rule-action">Action</Label>
              <Select
                id="rule-action"
                value={formData.action}
                onValueChange={(value) =>
                  setFormData((prev) => ({
                    ...prev,
                    action: value as PublishingPolicyRuleAction,
                  }))
                }
                options={ACTION_TYPES as { value: string; label: string }[]}
              />
            </div>
            <div className="col-span-full md:col-span-1">
              <Label htmlFor="rule-priority">Priority</Label>
              <Input
                id="rule-priority"
                type="number"
                value={String(formData.priority ?? '')}
                onChange={(e) =>
                  setFormData((prev) => ({
                    ...prev,
                    priority: e.target.value ? parseInt(e.target.value, 10) : 1,
                  }))
                }
                placeholder="1"
              />
            </div>
          </div>
          <CardFooter className="flex justify-end gap-2 border-t pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setFormData({
                  condition_type: 'clip_count',
                  condition_value: '',
                  action: 'auto_publish',
                  priority: 1,
                });
                setCreateError(null);
              }}
            >
              Clear
            </Button>
            <Button
              type="button"
              variant="primary"
              onClick={handleCreate}
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? (
                <>
                  <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                  Creating...
                </>
              ) : (
                'Add Rule'
              )}
            </Button>
          </CardFooter>
        </div>

        {/* Rules List */}
        <div className="space-y-3">
          {rules.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
              <p>No auto-publish rules configured for this policy.</p>
              <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
                Add a rule to enable automatic publishing conditions.
              </p>
            </div>
          ) : (
            <>
              <div className="grid gap-2 text-xs font-medium uppercase tracking-wider text-surface-500 md:grid-cols-4 dark:text-surface-400">
                <div>Condition Type</div>
                <div>Condition Value</div>
                <div>Action</div>
                <div>Priority</div>
              </div>
              {rules.map((rule) => (
                <Card
                  key={rule.id}
                  variant="outlined"
                  padding="sm"
                  className="flex items-center justify-between gap-4"
                >
                  <div className="min-w-0 flex-1">
                    <div className="mb-1 flex items-center justify-between">
                      <p className="text-sm font-medium text-surface-900 dark:text-surface-100">
                        {rule.condition_type}
                      </p>
                      <Badge variant={CONDITION_VARIANTS[rule.action] ?? 'secondary'} size="sm">
                        {rule.action}
                      </Badge>
                    </div>
                    <p className="text-xs text-surface-500 dark:text-surface-400">
                      Value: {rule.condition_value ?? 'any'} &bull; Priority: {rule.priority}
                    </p>
                  </div>
                </Card>
              ))}
            </>
          )}
        </div>
      </div>
    </Card>
  );
}

export default PolicyRules;

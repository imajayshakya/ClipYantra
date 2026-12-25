'use client';

import { useState } from 'react';
import { Calendar, Clock, Send } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardFooter } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  useScheduledPosts,
  useSchedulePost,
  ScheduledPostCreate,
  SocialAccount,
} from '@/hooks/usePublishing';

interface ScheduleProps {
  accounts: SocialAccount[];
  onSuccess?: () => void;
}

const CATEGORIES = [
  { value: 'shorts', label: 'Shorts' },
  { value: 'reels', label: 'Reels' },
  { value: 'tiktok', label: 'TikTok' },
  { value: 'feed', label: 'Feed' },
  { value: 'story', label: 'Story' },
];

export function Schedule({ accounts, onSuccess }: ScheduleProps) {
  const [formData, setFormData] = useState<ScheduledPostCreate>({
    social_account_id: '',
    category: 'shorts',
    metadata: null,
    due_at: null,
    clip_version_id: null,
  });
  const [error, setError] = useState<string | null>(null);

  const scheduleMutation = useSchedulePost();
  const { refetch } = useScheduledPosts();

  const handleChange = (
    key: keyof ScheduledPostCreate,
    value: string | Record<string, unknown> | null
  ) => {
    setFormData((prev) => ({ ...prev, [key]: value }));
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!formData.social_account_id) {
      setError('Please select a social account');
      return;
    }

    try {
      await scheduleMutation.mutateAsync(formData);
      refetch();
      onSuccess?.();
    } catch (err) {
      setError('Failed to schedule post');
    }
  };

  const isPending = scheduleMutation.isPending;

  return (
    <Card variant="outlined" padding="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
              Schedule Post
            </h2>
            <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
              Choose an account, category, and due time to schedule publishing.
            </p>
          </div>
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
            {error}
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-2">
          <div className="col-span-full md:col-span-1">
            <Label htmlFor="social-account">Social Account</Label>
            <Select
              id="social-account"
              value={formData.social_account_id}
              onValueChange={(value) => handleChange('social_account_id', value)}
              placeholder="Select account"
              options={accounts.map((a) => ({
                value: a.id,
                label: `${a.username} (${a.platform})`,
              }))}
              required
            />
          </div>
          <div className="col-span-full md:col-span-1">
            <Label htmlFor="category">Category</Label>
            <Select
              id="category"
              value={formData.category}
              onValueChange={(value) => handleChange('category', value)}
              options={CATEGORIES}
            />
          </div>
          <div className="col-span-full">
            <Label htmlFor="due-at">Due At (UTC)</Label>
            <Input
              id="due-at"
              type="datetime-local"
              value={formData.due_at ?? ''}
              onChange={(e) => handleChange('due_at', e.target.value || null)}
              leftIcon={<Clock className="h-4 w-4" />}
              placeholder="YYYY-MM-DDTHH:MM"
            />
          </div>
        </div>

        <div className="col-span-full">
          <Label htmlFor="metadata">Metadata (optional JSON)</Label>
          <Textarea
            value={String(formData.metadata ?? '')}
            onChange={(e) => {
              try {
                handleChange('metadata', e.target.value ? JSON.parse(e.target.value) : null);
              } catch {
                handleChange('metadata', null);
              }
            }}
            placeholder='{"key": "value"}'
            hint="Optional JSON metadata for the scheduled post."
          />
        </div>

        <CardFooter className="flex justify-end gap-2 border-t pt-4">
          <Button
            type="button"
            variant="outline"
            onClick={() => {
              setFormData({
                social_account_id: '',
                category: 'shorts',
                metadata: null,
                due_at: null,
                clip_version_id: null,
              });
              setError(null);
            }}
            disabled={isPending}
          >
            Reset
          </Button>
          <Button
            type="submit"
            variant="primary"
            disabled={isPending || !formData.social_account_id}
          >
            <Send className="mr-2 h-4 w-4" />
            Schedule Post
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}

export default Schedule;

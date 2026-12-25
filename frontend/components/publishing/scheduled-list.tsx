'use client';

import { useState } from 'react';
import { Trash2, RefreshCw, AlertTriangle, Calendar } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import {
  useScheduledPosts,
  useCancelPost,
  useRetryPost,
  ScheduledPost,
  ScheduledPostListResponse,
} from '@/hooks/usePublishing';

const STATE_VARIANTS: Record<
  string,
  'default' | 'secondary' | 'destructive' | 'warning' | 'success' | 'outline'
> = {
  draft: 'secondary',
  awaiting_approval: 'warning',
  scheduled: 'default',
  claimed: 'default',
  uploading: 'default',
  processing_on_platform: 'default',
  published: 'success',
  retry_wait: 'warning',
  unknown_outcome: 'warning',
  failed: 'destructive',
  cancelled: 'destructive',
  needs_reconnect: 'destructive',
  rejected: 'destructive',
};

interface ScheduledListProps {
  className?: string;
}

export function ScheduledList({ className }: ScheduledListProps) {
  const { data, isLoading, error, refetch } = useScheduledPosts();
  const cancelMutation = useCancelPost();
  const retryMutation = useRetryPost();

  const [filterState, setFilterState] = useState<string>('');
  const posts: ScheduledPost[] = data?.items ?? [];

  const handleCancel = async (post: ScheduledPost) => {
    if (!window.confirm('Are you sure you want to cancel this scheduled post?')) {
      return;
    }
    try {
      await cancelMutation.mutateAsync({ id: post.id, data: undefined });
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const handleRetry = async (post: ScheduledPost) => {
    try {
      await retryMutation.mutateAsync({ id: post.id, data: undefined });
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const filteredPosts = filterState ? posts.filter((p) => p.state === filterState) : posts;

  const stateOptions = [
    { value: '', label: 'All statuses' },
    { value: 'draft', label: 'Draft' },
    { value: 'awaiting_approval', label: 'Awaiting Approval' },
    { value: 'scheduled', label: 'Scheduled' },
    { value: 'published', label: 'Published' },
    { value: 'failed', label: 'Failed' },
    { value: 'unknown_outcome', label: 'Unknown Outcome' },
    { value: 'cancelled', label: 'Cancelled' },
    { value: 'needs_reconnect', label: 'Needs Reconnect' },
  ];

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          Loading scheduled posts...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertTriangle className="h-5 w-5" />
          <span>Failed to load scheduled posts</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Scheduled Posts
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Manage your scheduled and published posts across platforms.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Label htmlFor="state-filter">Status</Label>
          <Select
            id="state-filter"
            value={filterState}
            onValueChange={setFilterState}
            options={stateOptions}
            size="sm"
          />
        </div>
      </div>

      {filteredPosts.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-surface-100 dark:bg-surface-700">
            <Calendar className="h-6 w-6 text-surface-400 dark:text-surface-500" />
          </div>
          <h3 className="text-sm font-medium text-surface-900 dark:text-surface-100">
            No scheduled posts
          </h3>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Schedule your first post to start publishing content.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredPosts.map((post) => {
            const variant = STATE_VARIANTS[post.state] ?? 'outline';
            const canCancel =
              post.state === 'draft' ||
              post.state === 'awaiting_approval' ||
              post.state === 'scheduled';
            const canRetry = post.state === 'failed' || post.state === 'unknown_outcome';

            return (
              <Card
                key={post.id}
                variant="outlined"
                padding="sm"
                className="group flex items-center justify-between gap-4"
              >
                <div className="flex min-w-0 flex-1 items-center gap-4">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-surface-900 dark:text-surface-100">
                      {post.category}
                    </p>
                    <p className="truncate text-xs text-surface-500 dark:text-surface-400">
                      Post {post.id.slice(0, 8)}... • {post.social_account_id.slice(0, 8)}...
                    </p>
                    {post.due_at && (
                      <p className="mt-1 text-xs text-surface-500 dark:text-surface-400">
                        Due: {new Date(post.due_at).toLocaleString()}
                      </p>
                    )}
                  </div>
                  <Badge variant={variant} size="sm">
                    {post.state.replace(/_/g, ' ')}
                  </Badge>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  {canRetry && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleRetry(post)}
                      disabled={retryMutation.isPending}
                      aria-label={`Retry post ${post.id}`}
                    >
                      <RefreshCw className="h-4 w-4" />
                    </Button>
                  )}
                  {canCancel && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleCancel(post)}
                      disabled={cancelMutation.isPending}
                      aria-label={`Cancel post ${post.id}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </Card>
  );
}

export default ScheduledList;

'use client';

import { useState, useEffect } from 'react';
import { AlertTriangle, RefreshCw, ExternalLink, Clock } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  useScheduledPost,
  useApprovePost,
  useCancelPost,
  useRetryPost,
  useReconcile,
  ScheduledPost,
  PublishingAttemptResponse,
  PlatformPostResponse,
  ReconcileResponse,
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

interface ScheduledDetailProps {
  postId: string | null;
}

export function ScheduledDetail({ postId }: ScheduledDetailProps) {
  const { data: post, isLoading, error, refetch } = useScheduledPost(postId);
  const approveMutation = useApprovePost();
  const cancelMutation = useCancelPost();
  const retryMutation = useRetryPost();
  const reconcileMutation = useReconcile();

  const [reconcileResult, setReconcileResult] = useState<ReconcileResponse | null>(null);

  useEffect(() => {
    if (!reconcileResult) {
      return undefined;
    }
    const timer = setTimeout(() => setReconcileResult(null), 5000);
    return () => clearTimeout(timer);
  }, [reconcileResult]);

  const handleApprove = async () => {
    if (!post) return;
    try {
      await approveMutation.mutateAsync({ id: post.id, data: {} });
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const handleCancel = async () => {
    if (!post) return;
    if (!window.confirm('Are you sure you want to cancel this scheduled post?')) {
      return;
    }
    try {
      await cancelMutation.mutateAsync({ id: post.id, data: {} });
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const handleRetry = async () => {
    if (!post) return;
    try {
      await retryMutation.mutateAsync({ id: post.id, data: {} });
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  const handleReconcile = async () => {
    if (!post) return;
    try {
      const result = await reconcileMutation.mutateAsync({ post_id: post.id });
      setReconcileResult(result);
      refetch();
    } catch (err) {
      // Error handled by mutation state
    }
  };

  if (isLoading) {
    return (
      <Card padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          Loading post details...
        </div>
      </Card>
    );
  }

  if (error || !post) {
    return (
      <Card padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertTriangle className="h-5 w-5" />
          <span>Failed to load post details</span>
        </div>
      </Card>
    );
  }

  const variant = STATE_VARIANTS[post.state] ?? 'outline';
  const canApprove = post.state === 'awaiting_approval';
  const canCancel =
    post.state === 'draft' || post.state === 'awaiting_approval' || post.state === 'scheduled';
  const canRetry = post.state === 'failed' || post.state === 'unknown_outcome';
  const needsReconcile = post.state === 'unknown_outcome';

  return (
    <Card variant="outlined" padding="md">
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Post Details
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">Post ID: {post.id}</p>
        </div>
        <Badge variant={variant} size="md">
          {post.state.replace(/_/g, ' ')}
        </Badge>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="col-span-full md:col-span-1">
          <p className="text-xs font-medium uppercase tracking-wider text-surface-500 dark:text-surface-400">
            Category
          </p>
          <p className="text-sm text-surface-900 dark:text-surface-100">{post.category}</p>
        </div>
        <div className="col-span-full md:col-span-1">
          <p className="text-xs font-medium uppercase tracking-wider text-surface-500 dark:text-surface-400">
            Social Account
          </p>
          <p className="truncate text-sm text-surface-900 dark:text-surface-100">
            {post.social_account_id}
          </p>
        </div>
        <div className="col-span-full md:col-span-1">
          <p className="text-xs font-medium uppercase tracking-wider text-surface-500 dark:text-surface-400">
            Due At
          </p>
          <p className="text-sm text-surface-900 dark:text-surface-100">
            {post.due_at ? new Date(post.due_at).toLocaleString() : 'Not set'}
          </p>
        </div>
        <div className="col-span-full md:col-span-1">
          <p className="text-xs font-medium uppercase tracking-wider text-surface-500 dark:text-surface-400">
            Created At
          </p>
          <p className="text-sm text-surface-900 dark:text-surface-100">
            {new Date(post.created_at).toLocaleString()}
          </p>
        </div>
      </div>

      {post.metadata && (
        <div className="mb-6">
          <p className="mb-2 text-xs font-medium uppercase tracking-wider text-surface-500 dark:text-surface-400">
            Metadata
          </p>
          <pre className="overflow-x-auto rounded-lg bg-surface-100 p-3 text-xs dark:bg-surface-800">
            {JSON.stringify(post.metadata, null, 2)}
          </pre>
        </div>
      )}

      <div className="mb-6">
        <h3 className="mb-3 text-sm font-semibold text-surface-900 dark:text-surface-100">
          Actions
        </h3>
        <div className="flex flex-wrap gap-2">
          {canApprove && (
            <Button onClick={handleApprove} disabled={approveMutation.isPending}>
              Approve
            </Button>
          )}
          {canCancel && (
            <Button variant="outline" onClick={handleCancel} disabled={cancelMutation.isPending}>
              Cancel
            </Button>
          )}
          {canRetry && (
            <Button variant="outline" onClick={handleRetry} disabled={retryMutation.isPending}>
              {needsReconcile ? 'Retry (requires reconciliation)' : 'Retry'}
            </Button>
          )}
          {needsReconcile && (
            <Button
              variant="outline"
              onClick={handleReconcile}
              disabled={reconcileMutation.isPending}
            >
              Reconcile
            </Button>
          )}
        </div>
      </div>

      {reconcileResult && (
        <div className="mb-6 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
          <p className="font-medium">Reconciliation complete</p>
          <p className="mt-1">{reconcileResult.reconciled} post(s) reconciled.</p>
        </div>
      )}

      {/* Publishing Attempts */}
      <div className="mb-6">
        <h3 className="mb-3 text-sm font-semibold text-surface-900 dark:text-surface-100">
          Publishing Attempts
        </h3>
        <div className="space-y-2">
          {(post as unknown as { attempts?: PublishingAttemptResponse[] }).attempts?.length ? (
            (post as unknown as { attempts: PublishingAttemptResponse[] }).attempts.map(
              (attempt) => (
                <Card
                  key={attempt.id}
                  variant="outlined"
                  padding="sm"
                  className="border-surface-200 dark:border-surface-700"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs font-medium text-surface-500 dark:text-surface-400">
                      Attempt {attempt.id.slice(0, 8)}...
                    </span>
                    <Badge variant="outline" size="sm">
                      {attempt.state}
                    </Badge>
                  </div>
                  <div className="space-y-1 text-xs text-surface-500 dark:text-surface-400">
                    <p>Retries: {attempt.retries}</p>
                    <p>Created: {new Date(attempt.created_at).toLocaleString()}</p>
                    {attempt.error && (
                      <p className="text-red-600 dark:text-red-400">
                        Error: {JSON.stringify(attempt.error)}
                      </p>
                    )}
                  </div>
                </Card>
              )
            )
          ) : (
            <p className="text-sm text-surface-500 dark:text-surface-400">
              No publishing attempts recorded.
            </p>
          )}
        </div>
      </div>

      {/* Platform Posts */}
      <div>
        <h3 className="mb-3 text-sm font-semibold text-surface-900 dark:text-surface-100">
          Platform Posts
        </h3>
        <div className="space-y-2">
          {(post as unknown as { platform_posts?: PlatformPostResponse[] }).platform_posts
            ?.length ? (
            (post as unknown as { platform_posts: PlatformPostResponse[] }).platform_posts.map(
              (platformPost) => (
                <Card
                  key={platformPost.id}
                  variant="outlined"
                  padding="sm"
                  className="border-surface-200 dark:border-surface-700"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0 flex-1">
                      <p className="mb-1 text-xs font-medium uppercase tracking-wider text-surface-500 dark:text-surface-400">
                        External Post ID
                      </p>
                      <p className="truncate text-sm text-surface-900 dark:text-surface-100">
                        {platformPost.external_post_id}
                      </p>
                      {platformPost.permalink && (
                        <div className="mt-2 flex items-center gap-2">
                          <a
                            href={platformPost.permalink}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-sm text-brand-600 hover:underline dark:text-brand-400"
                          >
                            View on Platform <ExternalLink className="ml-1 h-3 w-3" />
                          </a>
                        </div>
                      )}
                      {platformPost.published_at && (
                        <p className="mt-2 text-xs text-surface-500 dark:text-surface-400">
                          Published: {new Date(platformPost.published_at).toLocaleString()}
                        </p>
                      )}
                    </div>
                  </div>
                </Card>
              )
            )
          ) : (
            <p className="text-sm text-surface-500 dark:text-surface-400">
              No platform posts recorded yet.
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}

export default ScheduledDetail;

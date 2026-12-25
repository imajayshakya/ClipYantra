'use client';

import { Plus, Trash2, AlertCircle } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  useSocialAccounts,
  useDisconnectSocialAccount,
  SocialAccount,
} from '@/hooks/usePublishing';

interface SocialAccountsProps {
  className?: string;
  onConnect?: () => void;
}

export function SocialAccounts({ className, onConnect }: SocialAccountsProps) {
  const { data, isLoading, error, refetch } = useSocialAccounts();
  const disconnectMutation = useDisconnectSocialAccount();

  const accounts: SocialAccount[] = data?.items ?? [];

  const handleDisconnect = async (accountId: string) => {
    if (!window.confirm('Are you sure you want to disconnect this social account?')) {
      return;
    }
    try {
      await disconnectMutation.mutateAsync(accountId);
      refetch();
    } catch (err) {
      // Error handled by mutation state; surfaced via isError
    }
  };

  const platformLabels: Record<string, string> = {
    instagram: 'Instagram',
    facebook: 'Facebook',
    youtube: 'YouTube',
  };

  const statusLabels: Record<
    string,
    {
      label: string;
      variant: 'default' | 'success' | 'destructive' | 'warning' | 'secondary' | 'outline';
    }
  > = {
    connected: { label: 'Connected', variant: 'success' },
    disconnected: { label: 'Disconnected', variant: 'destructive' },
    error: { label: 'Error', variant: 'warning' },
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          Loading connected accounts...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertCircle className="h-5 w-5" />
          <span>Failed to load connected accounts</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Connected Social Accounts
          </h2>
          <p className="text-sm text-surface-500 dark:text-surface-400">
            Manage your Instagram, Facebook, and YouTube connections.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onConnect}
          disabled={disconnectMutation.isPending}
        >
          <Plus className="mr-2 h-4 w-4" />
          Connect Account
        </Button>
      </div>

      {accounts.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-surface-100 dark:bg-surface-700">
            <Plus className="h-6 w-6 text-surface-400 dark:text-surface-500" />
          </div>
          <h3 className="text-sm font-medium text-surface-900 dark:text-surface-100">
            No connected accounts
          </h3>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Connect your Instagram, Facebook, or YouTube account to start publishing.
          </p>
          <Button variant="outline" onClick={onConnect} disabled={disconnectMutation.isPending}>
            <Plus className="mr-2 h-4 w-4" />
            Connect Your First Account
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {accounts.map((account) => {
            const status = statusLabels[account.status] ?? {
              label: account.status,
              variant: 'outline',
            };
            return (
              <Card
                key={account.id}
                variant="outlined"
                padding="sm"
                className="group flex items-center justify-between gap-4"
              >
                <div className="flex min-w-0 flex-1 items-center gap-4">
                  <div
                    className={`flex h-10 w-10 items-center justify-center rounded-full ${
                      account.platform === 'instagram'
                        ? 'bg-gradient-to-br from-purple-400 via-pink-500 to-red-500'
                        : account.platform === 'facebook'
                          ? 'bg-blue-600'
                          : 'bg-red-600'
                    } text-white`}
                  >
                    {account.platform.charAt(0).toUpperCase()}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-surface-900 dark:text-surface-100">
                      {account.username}
                    </p>
                    <p className="truncate text-xs text-surface-500 dark:text-surface-400">
                      {platformLabels[account.platform] ?? account.platform} •{' '}
                      {account.platform_user_id}
                    </p>
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  <Badge variant={status.variant} size="sm">
                    {status.label}
                  </Badge>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDisconnect(account.id)}
                    disabled={disconnectMutation.isPending}
                    aria-label={`Disconnect ${account.username}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </Card>
  );
}

export default SocialAccounts;

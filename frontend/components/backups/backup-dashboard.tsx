'use client';

import { useState } from 'react';
import { Database, Clock, AlertCircle, CheckCircle, ShieldAlert, FileText } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useBackupStatus, BackupStatusSummary } from '@/hooks/useBackups';

interface BackupDashboardProps {
  className?: string;
}

export function BackupDashboard({ className }: BackupDashboardProps) {
  const { data, isLoading, error, refetch } = useBackupStatus();
  const status: BackupStatusSummary = data ?? {
      total: 0,
      success: 0,
      failed: 0,
      pending: 0,
      running: 0,
      latest_success_at: null,
  };

  const [isRefreshing, setIsRefreshing] = useState(false);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    await refetch();
    setIsRefreshing(false);
  };

  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleString();
  };

  const successRate = status.total > 0
    ? Math.round((status.success / status.total) * 100)
    : 0;

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <Clock className="mr-2 h-4 w-4 animate-spin" />
          Loading backup status...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertCircle className="h-5 w-5" />
          <span>Failed to load backup status</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Backup Overview</CardTitle>
            <CardDescription>
              Monitor backup health, retention, and restore status for your workspace.
            </CardDescription>
          </div>
          <Button
            onClick={handleRefresh}
            disabled={isRefreshing}
            variant="outline"
            size="sm"
          >
            {isRefreshing ? (
              <>
                <Clock className="mr-2 h-4 w-4 animate-spin" />
                Refreshing...
              </>
            ) : (
              <>
                <Clock className="mr-2 h-4 w-4" />
                Refresh
              </>
            )}
          </Button>
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <Card variant="outlined" padding="sm">
            <CardContent className="pt-0">
              <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
                Total Backups
              </p>
              <p className="mt-1 text-2xl font-bold text-surface-900 dark:text-surface-100">
                {status.total}
              </p>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardContent className="pt-0">
              <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
                Completed
              </p>
              <p className="mt-1 text-2xl font-bold text-green-600 dark:text-green-400">
                {status.success}
              </p>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardContent className="pt-0">
              <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
                Failed
              </p>
              <p className="mt-1 text-2xl font-bold text-red-600 dark:text-red-400">
                {status.failed}
              </p>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardContent className="pt-0">
              <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
                Success Rate
              </p>
              <p className="mt-1 text-2xl font-bold text-surface-900 dark:text-surface-100">
                {successRate}%
              </p>
            </CardContent>
          </Card>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <Card variant="outlined" padding="sm">
            <CardContent className="pt-0">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
                    Pending
                  </p>
                  <p className="mt-1 text-lg font-bold text-surface-900 dark:text-surface-100">
                    {status.pending}
                  </p>
                </div>
                <div className="text-surface-400 dark:text-surface-500">
                  <Clock className="h-6 w-6" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardContent className="pt-0">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
                    Running
                  </p>
                  <p className="mt-1 text-lg font-bold text-surface-900 dark:text-surface-100">
                    {status.running}
                  </p>
                </div>
                <div className="text-surface-400 dark:text-surface-500">
                  <Clock className="h-6 w-6 animate-spin" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <Card variant="outlined" padding="sm">
            <CardHeader
              title="Last Backup"
              description={formatDate(status.latest_success_at)}
              className="mb-0"
            />
            <CardContent className="pt-0">
              <p className="text-sm text-surface-500 dark:text-surface-400">
                Most recent backup timestamp.
              </p>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader
              title="Last Successful Backup"
              description={formatDate(status.latest_success_at)}
              className="mb-0"
            />
            <CardContent className="pt-0">
              <p className="text-sm text-surface-500 dark:text-surface-400">
                Most recent completed backup.
              </p>
            </CardContent>
          </Card>
        </div>

        {status.failed > 0 && (
          <Card variant="destructive" padding="sm">
            <CardHeader
              title="Backup Failures Detected"
              description={`You have ${status.failed} failed backup(s). Check the backup status page for details.`}
              className="mb-0"
            />
            <CardContent className="pt-0">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4" />
                <span className="text-sm text-red-600 dark:text-red-400">
                  Failed backups require attention. Review logs and retry as needed.
                </span>
              </div>
            </CardContent>
          </Card>
        )}

        <CardFooter>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Badge variant={status.failed > 0 ? 'destructive' : 'success'}>
                {status.failed > 0 ? 'Action Required' : 'All Healthy'}
              </Badge>
            </div>
            <Button variant="outline" size="sm" onClick={handleRefresh} disabled={isRefreshing}>
              Refresh Status
            </Button>
          </div>
        </CardFooter>
      </div>
    </Card>
  );
}

export default BackupDashboard;

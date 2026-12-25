'use client';

import { useEffect, useState } from 'react';
import { Database, Download, AlertCircle, CheckCircle, Clock, Copy, FileText } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useBackup, Backup, BackupStatus } from '@/hooks/useBackups';

const STATUS_LABELS: Record<BackupStatus, string> = {
  pending: 'Pending',
  running: 'Running',
  success: 'Success',
  failed: 'Failed',
  cancelled: 'Cancelled',
  verified: 'Verified',
};

const STATUS_VARIANTS: Record<BackupStatus, 'default' | 'secondary' | 'success' | 'warning' | 'destructive'> = {
  pending: 'secondary',
  running: 'default',
  success: 'success',
  failed: 'destructive',
  cancelled: 'secondary',
  verified: 'warning',
};

interface BackupDetailProps {
  backupId: string;
  className?: string;
}

export function BackupDetail({ backupId, className }: BackupDetailProps) {
  const { data, isLoading, error, refetch } = useBackup(backupId);
  const backup: Backup | undefined = data;

  const [isRefreshing, setIsRefreshing] = useState(false);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    await refetch();
    setIsRefreshing(false);
  };

  const formatDate = (dateString: string | null) => {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleString();
  };

  const formatSize = (bytes: number | null) => {
    if (!bytes) return '-';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  };

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <Clock className="mr-2 h-4 w-4 animate-spin" />
          Loading backup details...
        </div>
      </Card>
    );
  }

  if (error || !backup) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertCircle className="h-5 w-5" />
          <span>Backup not found</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Backup Details</CardTitle>
            <CardDescription>
              View and manage this backup.
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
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
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <Card variant="outlined" padding="sm">
            <CardHeader title="Backup ID" className="mb-0" />
            <CardContent className="pt-0">
              <p className="font-mono text-xs text-surface-500 dark:text-surface-400 break-all">
                {backup.id}
              </p>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader title="Type" className="mb-0" />
            <CardContent className="pt-0">
              <span className="text-sm capitalize">{backup.backup_type}</span>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader title="Status" className="mb-0" />
            <CardContent className="pt-0">
              <Badge variant={STATUS_VARIANTS[backup.status]}>
                {STATUS_LABELS[backup.status]}
              </Badge>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader title="Size" className="mb-0" />
            <CardContent className="pt-0">
              <span className="font-mono text-xs">{formatSize(backup.file_size_bytes)}</span>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader title="Checksum" className="mb-0" />
            <CardContent className="pt-0">
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs text-surface-500 dark:text-surface-400 truncate">
                  {backup.checksum || '-'}
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    if (backup.checksum) {
                      navigator.clipboard.writeText(backup.checksum);
                    }
                  }}
                  disabled={!backup.checksum}
                  aria-label="Copy checksum"
                >
                  <Copy className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader title="Started At" className="mb-0" />
            <CardContent className="pt-0">
              <span className="font-mono text-xs">{formatDate(backup.started_at)}</span>
            </CardContent>
          </Card>
          <Card variant="outlined" padding="sm">
            <CardHeader title="Completed At" className="mb-0" />
            <CardContent className="pt-0">
              <span className="font-mono text-xs">{formatDate(backup.completed_at)}</span>
            </CardContent>
          </Card>
        </div>

        {backup.error_message && (
          <Card variant="destructive" padding="sm">
            <CardHeader title="Error" className="mb-0" />
            <CardContent className="pt-0">
              <p className="text-sm text-red-600 dark:text-red-400 break-words">
                {backup.error_message}
              </p>
            </CardContent>
          </Card>
        )}

        <CardFooter>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Badge variant={STATUS_VARIANTS[backup.status]}>
                {STATUS_LABELS[backup.status]}
              </Badge>
            </div>
            <Button
              onClick={() => window.open(backup.file_path ?? '#', '_blank')}
              disabled={!backup.file_path || backup.status !== 'completed'}
              variant="primary"
            >
              <Download className="mr-2 h-4 w-4" />
              Download Backup
            </Button>
          </div>
        </CardFooter>
      </div>
    </Card>
  );
}

export default BackupDetail;

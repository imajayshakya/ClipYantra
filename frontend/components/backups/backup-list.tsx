'use client';

import { useEffect, useState } from 'react';
import { Clock, Download, Database, AlertCircle, CheckCircle, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Table, TableHeader, TableBody, TableFooter, TableRow, TableHead, TableCell } from '@/components/ui/table';
import { useBackups, Backup, BackupStatus } from '@/hooks/useBackups';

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

interface BackupListProps {
  className?: string;
}

export function BackupList({ className }: BackupListProps) {
  const { data, isLoading, error, refetch } = useBackups();
  const backups: Backup[] = data?.items ?? [];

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
          <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
          Loading backups...
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <AlertCircle className="h-5 w-5" />
          <span>Failed to load backups</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Backups</CardTitle>
            <CardDescription>
              Manage database, media, and configuration backups for your workspace.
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
                <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                Refreshing...
              </>
            ) : (
              <>
                <RefreshCw className="mr-2 h-4 w-4" />
                Refresh
              </>
            )}
          </Button>
        </div>

        {backups.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-center text-surface-500 dark:text-surface-400">
            <Database className="mb-4 h-12 w-12 opacity-50" />
            <p>No backups found.</p>
            <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
              Trigger a full backup to get started.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Size</TableHead>
                  <TableHead>Checksum</TableHead>
                  <TableHead>Started At</TableHead>
                  <TableHead>Completed At</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {backups.map((backup) => (
                  <TableRow key={backup.id}>
                    <TableCell className="font-mono text-xs text-surface-500 dark:text-surface-400">
                      {backup.id.slice(0, 8)}...
                    </TableCell>
                    <TableCell>
                      <span className="text-sm capitalize text-surface-600 dark:text-surface-300">
                        {backup.backup_type}
                      </span>
                    </TableCell>
                    <TableCell>
                      <Badge variant={STATUS_VARIANTS[backup.status]}>
                        {STATUS_LABELS[backup.status]}
                      </Badge>
                    </TableCell>
                    <TableCell className="font-mono text-xs">
                      {formatSize(backup.file_size_bytes)}
                    </TableCell>
                    <TableCell className="font-mono text-xs text-surface-500 dark:text-surface-400 truncate max-w-[120px]">
                      {backup.checksum ? backup.checksum.slice(0, 16) + '...' : '-'}
                    </TableCell>
                    <TableCell className="font-mono text-xs">
                      {formatDate(backup.started_at)}
                    </TableCell>
                    <TableCell className="font-mono text-xs">
                      {formatDate(backup.completed_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => window.open(backup.file_path ?? '#', '_blank')}
                        disabled={!backup.file_path || backup.status !== 'completed'}
                        aria-label="Download backup"
                      >
                        <Download className="h-4 w-4" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
              <TableFooter>
                <TableRow>
                  <TableCaption>
                    {backups.length} backup(s)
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

export default BackupList;

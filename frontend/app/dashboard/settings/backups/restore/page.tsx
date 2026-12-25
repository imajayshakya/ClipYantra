'use client';

import { useSearchParams } from 'next/navigation';
import { useBackup } from '@/hooks/useBackups';
import { BackupDetail } from '@/components/backups/backup-detail';
import { BackupRestore } from '@/components/backups/backup-restore';
import { AlertCircle, Clock } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';

export default function RestorePage() {
  const searchParams = useSearchParams();
  const backupId = searchParams.get('backupId') || '';

  const { data, isLoading, error } = useBackup(backupId || undefined);

  if (isLoading) {
    return (
      <Card className="p-8">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <Clock className="mr-2 h-4 w-4 animate-spin" />
          Loading backup...
        </div>
      </Card>
    );
  }

  if (error || !backupId) {
    return (
      <Card className="p-8">
        <div className="flex flex-col items-center justify-center py-12 text-center text-red-600 dark:text-red-400">
          <AlertCircle className="mb-4 h-8 w-8" />
          <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Backup not found
          </h2>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            The requested backup could not be found.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-surface-100">Restore Backup</h1>
        <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
          Restore database, media, or configuration from backup {backupId.slice(0, 8)}...
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-12 lg:grid-cols-12">
        <BackupDetail
          backupId={backupId}
          className="md:col-span-8 lg:col-span-8"
        />
        <BackupRestore
          backupId={backupId}
          className="md:col-span-4 lg:col-span-4"
        />
      </div>
    </div>
  );
}

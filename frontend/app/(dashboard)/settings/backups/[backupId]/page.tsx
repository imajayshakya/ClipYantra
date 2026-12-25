'use client';

import { useParams } from 'next/navigation';
import { BackupDetail } from '@/components/backups/backup-detail';
import { BackupRestore } from '@/components/backups/backup-restore';

export default function BackupDetailPage() {
  const params = useParams();
  const backupId = params.backupId as string;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-surface-100">Backup Details</h1>
        <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
          View and manage backup {backupId.slice(0, 8)}...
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

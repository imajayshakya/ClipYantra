'use client';

import { BackupDashboard } from '@/components/backups/backup-dashboard';
import { BackupList } from '@/components/backups/backup-list';

export default function BackupsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-surface-100">Backups</h1>
        <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
          Manage database, media, and configuration backups for your workspace.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-12 lg:grid-cols-12">
        <BackupDashboard
          className="md:col-span-4 lg:col-span-4"
        />
        <BackupList
          className="md:col-span-8 lg:col-span-8"
        />
      </div>
    </div>
  );
}

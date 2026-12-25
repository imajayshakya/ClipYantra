'use client';

import { BackupRetentionPolicies } from '@/components/backups/retention-policies';

export default function RetentionPoliciesPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-surface-100">Retention Policies</h1>
        <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
          Configure automatic pruning of expired backups by retention type.
        </p>
      </div>

      <BackupRetentionPolicies />
    </div>
  );
}

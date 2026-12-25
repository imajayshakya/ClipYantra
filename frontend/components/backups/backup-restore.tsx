'use client';

import { useState } from 'react';
import { Database, AlertCircle, CheckCircle, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { useRestoreBackup, RestoreRequest } from '@/hooks/useBackups';

interface BackupRestoreProps {
  backupId: string;
  className?: string;
}

export function BackupRestore({ backupId, className }: BackupRestoreProps) {
  const restoreMutation = useRestoreBackup();
  const [restoreMedia, setRestoreMedia] = useState(true);
  const [restoreConfig, setRestoreConfig] = useState(true);
  const [confirmRestore, setConfirmRestore] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);

  const handleRestore = async () => {
    if (!window.confirm('Are you sure you want to restore this backup? This will overwrite existing data.')) {
      return;
    }
    setIsConfirming(true);
    try {
      await restoreMutation.mutateAsync({
        backup_id: backupId,
        restore_media: restoreMedia,
        restore_config: restoreConfig,
      });
      setConfirmRestore(false);
    } catch {
      // Error handled by mutation state
    } finally {
      setIsConfirming(false);
    }
  };

  if (restoreMutation.isSuccess) {
    return (
      <Card className={className} padding="md">
        <div className="flex flex-col items-center justify-center py-8 text-center">
          <CheckCircle className="mb-4 h-12 w-12 text-green-600 dark:text-green-400" />
          <h3 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
            Restore Initiated
          </h3>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            The restore operation has been started and is being processed server-side.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-6">
        <div>
          <CardTitle>Restore Backup</CardTitle>
          <CardDescription>
            Restore database, media, or configuration from this backup. Restore operations are
            performed server-side.
          </CardDescription>
        </div>

        {!confirmRestore && (
          <>
            <div className="space-y-4">
              <Label>Restore Options</Label>
              <div className="grid gap-2 md:grid-cols-2">
                <div className="flex items-center gap-2 p-3 border rounded-lg">
                  <Checkbox
                    checked={restoreMedia}
                    onCheckedChange={setRestoreMedia}
                    id="restore-media"
                  />
                  <Label htmlFor="restore-media" className="text-sm">
                    Database
                  </Label>
                </div>
                <div className="flex items-center gap-2 p-3 border rounded-lg">
                  <Checkbox
                    checked={restoreConfig}
                    onCheckedChange={setRestoreConfig}
                    id="restore-config"
                  />
                  <Label htmlFor="restore-config" className="text-sm">
                    Configuration
                  </Label>
                </div>
              </div>

              <div className="rounded-lg border border-yellow-200 bg-yellow-50 p-4 text-sm text-yellow-800">
                <AlertCircle className="mr-2 h-4 w-4" />
                Warning: Restoring will overwrite current data in the selected area. Ensure you
                have a recent backup before proceeding.
              </div>
            </div>

            <CardFooter className="flex justify-end gap-2 border-t pt-4">
              <Button
                variant="outline"
                onClick={() => setConfirmRestore(true)}
                disabled={restoreMutation.isPending}
              >
                Confirm Restore
              </Button>
              <Button
                variant="primary"
                onClick={handleRestore}
                disabled={restoreMutation.isPending || (!restoreMedia && !restoreConfig)}
              >
                {restoreMutation.isPending ? (
                  <>
                    <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                    Restoring...
                  </>
                ) : (
                  'Restore Now'
                )}
              </Button>
            </CardFooter>
          </>
        )}
      </div>
    </Card>
  );
}

export default BackupRestore;

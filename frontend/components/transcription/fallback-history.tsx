'use client';

import { Loader2, CheckCircle2, XCircle, Clock, Play } from '@/components/ui/icons';
import { Badge } from '@/components/ui/badge';
import { Card } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useFallbackHistory } from '@/hooks/useTranscriptionFallback';

interface TranscriptFallbackHistoryProps {
  className?: string;
  transcriptId?: string | null;
}

const OUTCOME_BADGES: Record<string, string> = {
  succeeded: 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-300',
  failed: 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-300',
  retried: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-300',
};

const OUTCOME_ICONS: Record<string, React.ElementType> = {
  succeeded: CheckCircle2,
  failed: XCircle,
  retried: Clock,
};

export function TranscriptFallbackHistory({
  className,
  transcriptId,
}: TranscriptFallbackHistoryProps) {
  const { data, isLoading, error } = useFallbackHistory(transcriptId ?? '');
  const items: Array<{
    id: string;
    attempt_index: number;
    provider: string;
    error_code: string | null;
    timestamp: string;
    outcome: string;
    error_message: string | null;
  }> = data?.items ?? [];

  if (isLoading) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center justify-center py-8 text-surface-500 dark:text-surface-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" />
          <span>Loading fallback history...</span>
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className} padding="md">
        <div className="flex items-center gap-2 p-4 text-red-600 dark:text-red-400">
          <XCircle className="h-5 w-5 text-red-600" />
          <span>Failed to load fallback history</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className} padding="md">
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-surface-900 dark:text-surface-100">
              Fallback History
            </h2>
            <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
              Per-attempt transcription provider attempts with outcomes.
            </p>
          </div>
          <Badge variant="secondary" size="sm">
            {items.length} attempt{items.length !== 1 ? 's' : ''}
          </Badge>
        </div>

        {items.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-10 text-center text-surface-500 dark:text-surface-400">
            <Play className="mb-2 h-8 w-8 opacity-50" />
            <p>No fallback attempts recorded for this transcript.</p>
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-20">Attempt</TableHead>
                <TableHead className="w-32">Provider</TableHead>
                <TableHead className="w-32">Outcome</TableHead>
                <TableHead className="w-48">Error Code</TableHead>
                <TableHead>Timestamp</TableHead>
                <TableHead className="w-32">Message</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((item) => {
                const OutcomeIcon = OUTCOME_ICONS[item.outcome] ?? Play;
                return (
                  <TableRow key={item.id}>
                    <TableCell className="font-mono text-sm">{item.attempt_index + 1}</TableCell>
                    <TableCell className="text-sm">
                      <div className="flex items-center gap-2">
                        <Play className="h-3 w-3 shrink-0 text-surface-400" />
                        <span className="text-sm font-medium text-surface-700 dark:text-surface-300">
                          {item.provider}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell className="text-sm">
                      <Badge
                        variant="outline"
                        className={
                          OUTCOME_BADGES[item.outcome] ?? 'bg-surface-100 text-surface-600'
                        }
                      >
                        <OutcomeIcon className="mr-1 h-3 w-3" />
                        {item.outcome.charAt(0).toUpperCase() + item.outcome.slice(1)}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-sm text-surface-500 dark:text-surface-400">
                      {item.error_code ?? '—'}
                    </TableCell>
                    <TableCell className="font-mono text-sm text-surface-500 dark:text-surface-400">
                      {new Date(item.timestamp).toLocaleString()}
                    </TableCell>
                    <TableCell className="max-w-xs truncate text-sm text-surface-400 dark:text-surface-500">
                      {item.error_message ?? '—'}
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        )}
      </div>
    </Card>
  );
}

export default TranscriptFallbackHistory;

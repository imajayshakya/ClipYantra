'use client';

import React from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  useSecurityAudit,
  SecurityAuditLogEntry,
  SecurityAuditEventType,
  SecurityAuditSeverity,
} from '@/hooks/useSecurityAudit';

const EVENT_LABELS: Record<SecurityAuditEventType, string> = {
  auth_failure: 'Authentication Failure',
  rate_limit_hit: 'Rate Limit Hit',
  suspicious_activity: 'Suspicious Activity',
  login_success: 'Login Success',
  login_attempt: 'Login Attempt',
  permission_denied: 'Permission Denied',
  data_export: 'Data Export',
  data_deletion: 'Data Deletion',
  api_key_used: 'API Key Used',
  token_refresh: 'Token Refresh',
  csrf_validation_failed: 'CSRF Validation Failed',
};

const SEVERITY_VARIANT: Record<SecurityAuditSeverity, 'default' | 'secondary' | 'destructive' | 'warning'> = {
  info: 'secondary',
  warning: 'warning',
  error: 'destructive',
  critical: 'destructive',
};

export interface SecurityAuditLogProps {
  className?: string;
}

export function SecurityAuditLog({ className }: SecurityAuditLogProps = {}) {
  const { data, isLoading, error, isFetching } = useSecurityAudit();

  const items: SecurityAuditLogEntry[] = data?.items ?? [];
  const totalPages = data?.total_pages ?? 1;
  const currentPage = data?.page ?? 1;
  const totalItems = data?.total ?? 0;

  if (isLoading) {
    return (
      <Card className={className}>
        <CardHeader>
          <CardTitle>Security Audit Log</CardTitle>
        </CardHeader>
        <CardContent className="h-48 flex items-center justify-center">
          <p className="text-surface-500 dark:text-surface-400">Loading audit entries...</p>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className}>
        <CardHeader>
          <CardTitle>Security Audit Log</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-destructive">Failed to load audit entries.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle>Security Audit Log</CardTitle>
        <CardDescription>
          {totalItems} audit event{totalItems !== 1 ? 's' : ''} across page {currentPage} of {totalPages}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-surface-600 dark:text-surface-300">
                <th className="text-left p-2 font-medium">Created At</th>
                <th className="text-left p-2 font-medium">Workspace ID</th>
                <th className="text-left p-2 font-medium">Event Type</th>
                <th className="text-left p-2 font-medium">Severity</th>
                <th className="text-left p-2 font-medium">Endpoint</th>
                <th className="text-left p-2 font-medium">IP Address</th>
              </tr>
            </thead>
            <tbody>
              {items.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell>{entry.created_at}</TableCell>
                  <TableCell>{entry.workspace_id}</TableCell>
                  <TableCell>{EVENT_LABELS[entry.event_type] ?? entry.event_type}</TableCell>
                  <TableCell>
                    <Badge variant={SEVERITY_VARIANT[entry.severity] ?? 'secondary'}>
                      {entry.severity}
                    </Badge>
                  </TableCell>
                  <TableCell>{entry.endpoint ?? '-'}</TableCell>
                  <TableCell>{entry.ip_address ?? '-'}</TableCell>
                </TableRow>
              ))}
              {items.length === 0 && (
                <tr>
                  <td colSpan={6} className="p-4 text-center text-surface-500 dark:text-surface-400">
                    No audit entries found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </CardContent>
      <CardFooter>
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs text-surface-500 dark:text-surface-400">
            Showing {items.length} of {totalItems} entries
          </span>
          <div className="flex items-center gap-1">
            <button
              disabled={currentPage <= 1 || isFetching}
              className="disabled:opacity-50 disabled:pointer-events-none px-2 py-1 text-xs border rounded"
            >
              Prev
            </button>
            <button
              disabled={currentPage >= totalPages || isFetching}
              className="disabled:opacity-50 disabled:pointer-events-none px-2 py-1 text-xs border rounded"
            >
              Next
            </button>
          </div>
        </div>
      </CardFooter>
    </Card>
  );
}

'use client';

import { cn } from '@/lib/utils';
import { CheckCircle2, AlertTriangle, XCircle, HelpCircle, type LucideIcon } from 'lucide-react';
import type { HealthStatus } from '@/types/providers';

interface HealthIndicatorProps {
  status: HealthStatus;
  showLabel?: boolean;
  className?: string;
}

const ICONS: Record<HealthStatus, LucideIcon> = {
  healthy: CheckCircle2,
  degraded: AlertTriangle,
  unavailable: XCircle,
  unknown: HelpCircle,
};

const LABELS: Record<HealthStatus, string> = {
  healthy: 'Healthy',
  degraded: 'Degraded',
  unavailable: 'Unavailable',
  unknown: 'Unknown',
};

const STATUS_CLASSES: Record<HealthStatus, string> = {
  healthy: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300',
  degraded: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
  unavailable: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300',
  unknown: 'bg-surface-200 text-surface-700 dark:bg-surface-700 dark:text-surface-300',
};

export function HealthIndicator({ status, showLabel = true, className }: HealthIndicatorProps) {
  const Icon = ICONS[status] ?? HelpCircle;
  const label = LABELS[status];

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium',
        STATUS_CLASSES[status],
        className
      )}
      role="status"
      aria-label={`Provider health: ${label}`}
    >
      <Icon className="h-3 w-3 flex-shrink-0" aria-hidden="true" />
      {showLabel && <span>{label}</span>}
    </span>
  );
}

'use client';

import { cn } from '@/lib/utils';
import type { SourceGroup } from '@/types/providers';
import { SOURCE_BADGE_STYLES, SOURCE_LABELS } from '@/types/providers';

interface SourceBadgeProps {
  source: SourceGroup;
  className?: string;
}

export function SourceBadge({ source, className }: SourceBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium',
        SOURCE_BADGE_STYLES[source],
        className
      )}
    >
      {SOURCE_LABELS[source]}
    </span>
  );
}

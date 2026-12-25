'use client';

import React from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Download, Play, X } from '@/components/ui/icons';
import { cn } from '@/lib/utils';
import { formatDuration } from '@/lib/utils';
import type { RenderVariantDetail } from '@/types/render';

interface RenderVariantCardProps {
  variant: RenderVariantDetail;
  onOpenDiagnostics?: (variant: RenderVariantDetail) => void;
  onDownload?: (variant: RenderVariantDetail) => void;
  onOpenInEditor?: (variant: RenderVariantDetail) => void;
  disabled?: boolean;
}

export function RenderVariantCard({
  variant,
  onOpenDiagnostics,
  onDownload,
  onOpenInEditor,
  disabled = false,
}: RenderVariantCardProps) {
  const passed = variant.validation_passed;
  const sizeBytes = variant.file_size_bytes ?? 0;
  const durationSec = (variant.duration_ms ?? 0) / 1000;
  const aspect = variant.aspect_ratio;
  const isReady = passed && variant.file_path;

  return (
    <Card className={cn('border', disabled && 'pointer-events-none opacity-50')}>
      <CardHeader className="flex flex-row items-center justify-between gap-2 p-3">
        <CardTitle className="text-sm font-medium capitalize">{variant.variant}</CardTitle>
        <Badge variant={passed ? 'success' : 'destructive'} size="sm" className="whitespace-nowrap">
          {passed ? 'Valid' : 'QA failed'}
        </Badge>
      </CardHeader>
      <CardContent className="p-3">
        {/* Preview placeholder */}
        <div className="bg-muted mb-3 flex aspect-video w-full items-center justify-center rounded-lg border border-border">
          {isReady ? (
            <img
              src={variant.file_path ?? ''}
              alt={`${variant.variant} preview`}
              className="max-h-full max-w-full object-contain"
              loading="lazy"
            />
          ) : (
            <>
              <Play className="h-8 w-8 opacity-40" aria-hidden="true" />
              <span className="text-muted-foreground text-sm">Preview unavailable</span>
            </>
          )}
        </div>

        <dl className="mb-3 grid grid-cols-2 gap-1 text-sm">
          <dt className="text-muted-foreground">Resolution</dt>
          <dd className="font-medium">
            {variant.width}×{variant.height}
          </dd>
          <dt className="text-muted-foreground">Aspect ratio</dt>
          <dd className="font-medium capitalize">{aspect}</dd>
          <dt className="text-muted-foreground">Duration</dt>
          <dd className="font-medium">{formatDuration(durationSec)}</dd>
          <dt className="text-muted-foreground">File size</dt>
          <dd className="font-medium">
            {sizeBytes > 0 ? (sizeBytes / 1024 / 1024).toFixed(2) + ' MB' : '—'}
          </dd>
        </dl>

        {/* Validation checks summary */}
        {variant.validation_checks.length > 0 && (
          <div className="mb-3 space-y-1">
            <div className="mb-1 flex items-center gap-1">
              <span className="text-muted-foreground text-xs font-medium">QA checks</span>
              {passed ? (
                <span className="rounded bg-green-100 px-1.5 py-0.5 text-xs text-green-800">
                  All passed
                </span>
              ) : (
                <span className="rounded bg-red-100 px-1.5 py-0.5 text-xs text-red-800">
                  Failed
                </span>
              )}
            </div>
            <div className="space-y-0.5 text-xs">
              {variant.validation_checks.map((check, i) => (
                <div
                  key={i}
                  className={cn(
                    'flex items-center justify-between rounded border px-2 py-1',
                    check.passed ? 'border-green-100 bg-green-50' : 'border-red-100 bg-red-50'
                  )}
                >
                  <span
                    className={cn('font-medium', check.passed ? 'text-green-800' : 'text-red-800')}
                  >
                    {check.name}
                  </span>
                  <Badge
                    variant={check.passed ? 'success' : 'destructive'}
                    size="sm"
                    className="ml-1"
                  >
                    {check.passed ? 'Pass' : 'Fail'}
                  </Badge>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardContent>
      <CardFooter className="flex flex-wrap items-center justify-between gap-2 p-3">
        <Button
          variant="outline"
          size="sm"
          onClick={() => onOpenDiagnostics?.(variant)}
          disabled={disabled}
          className="min-w-[120px] flex-1"
        >
          <X className="mr-2 h-3 w-3" aria-hidden="true" />
          Diagnostics
        </Button>
        <Button
          variant={isReady ? 'primary' : 'outline'}
          size="sm"
          onClick={() => onDownload?.(variant)}
          disabled={disabled || !isReady}
          className="min-w-[120px] flex-1"
        >
          <Download className="mr-2 h-3 w-3" aria-hidden="true" />
          {isReady ? 'Download' : 'Pending'}
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onOpenInEditor?.(variant)}
          disabled={disabled}
          className="min-w-[120px] flex-1"
        >
          Open in editor
        </Button>
      </CardFooter>
    </Card>
  );
}

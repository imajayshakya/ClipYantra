'use client';

import React from 'react';
import { AlertTriangle, CheckCircle, XCircle } from '@/components/ui/icons';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogFooter, DialogHeader } from '@/components/ui/dialog';
import { cn } from '@/lib/utils';
import type { RenderVariantDetail } from '@/types/render';

interface ValidationDiagnosticsProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  variant: RenderVariantDetail;
}

function checkSeverityColor(passed: boolean) {
  return passed ? 'border-green-500/50 bg-green-50' : 'border-red-500/50 bg-red-50';
}

function checkTextColor(passed: boolean) {
  return passed ? 'text-green-800' : 'text-red-800';
}

export function ValidationDiagnostics({ open, onOpenChange, variant }: ValidationDiagnosticsProps) {
  const checks = variant.validation_checks;
  const allPassed = checks.length > 0 && checks.every((c) => c.passed);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl p-0">
        <DialogHeader className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            {allPassed ? (
              <CheckCircle className="h-5 w-5 text-green-600" />
            ) : (
              <AlertTriangle className="h-5 w-5 text-red-600" />
            )}
            <CardTitle className="text-lg">Validation Diagnostics</CardTitle>
          </div>
          <Badge variant={allPassed ? 'success' : 'destructive'} className="whitespace-nowrap">
            {allPassed ? 'All checks passed' : 'Checks failed'}
          </Badge>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onOpenChange(false)}
            aria-label="Close validation diagnostics"
          >
            <XCircle className="h-4 w-4" aria-hidden="true" />
          </Button>
        </DialogHeader>

        <CardContent className="space-y-4 p-4">
          <div className="space-y-2">
            <p className="mb-1 text-sm font-medium">
              Variant: <span className="text-muted-foreground font-mono">{variant.variant}</span>
            </p>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div className="flex items-center justify-between rounded border border-border px-3 py-2">
                <span className="text-muted-foreground">Resolution</span>
                <span className="font-medium">
                  {variant.width}×{variant.height}
                </span>
              </div>
              <div className="flex items-center justify-between rounded border border-border px-3 py-2">
                <span className="text-muted-foreground">Aspect ratio</span>
                <span className="font-medium capitalize">{variant.aspect_ratio}</span>
              </div>
              <div className="flex items-center justify-between rounded border border-border px-3 py-2">
                <span className="text-muted-foreground">Duration</span>
                <span className="font-medium">{(variant.duration_ms ?? 0) / 1000}s</span>
              </div>
              <div className="flex items-center justify-between rounded border border-border px-3 py-2">
                <span className="text-muted-foreground">File size</span>
                <span className="font-medium">
                  {(variant.file_size_bytes ?? 0) / 1024 / 1024 > 0
                    ? ((variant.file_size_bytes ?? 0) / 1024 / 1024).toFixed(2) + ' MB'
                    : '—'}
                </span>
              </div>
            </div>
          </div>

          <div className="border-t border-border pt-4">
            <h3 className="mb-3 text-sm font-medium">QA Checks</h3>
            <div className="space-y-1">
              {checks.length === 0 ? (
                <p className="text-muted-foreground px-2 py-2 text-sm italic">
                  No validation checks available
                </p>
              ) : (
                checks.map((check) => (
                  <div
                    key={check.name}
                    className={cn(
                      'flex items-center justify-between rounded border px-3 py-2',
                      checkSeverityColor(check.passed)
                    )}
                  >
                    <span className={cn('text-sm font-medium', checkTextColor(check.passed))}>
                      {check.name}
                    </span>
                    <Badge variant={check.passed ? 'success' : 'destructive'} size="sm">
                      {check.passed ? 'Pass' : 'Fail'}
                    </Badge>
                  </div>
                ))
              )}
            </div>
          </div>

          {!allPassed && (
            <div className="rounded border border-red-500/50 bg-red-50 p-3">
              <h4 className="mb-1 text-sm font-medium text-red-900">
                Some validation checks failed
              </h4>
              <p className="text-xs text-red-700">
                Review the failed checks above before publishing. Addressing them will improve
                compatibility with the target platform.
              </p>
            </div>
          )}
        </CardContent>

        <DialogFooter className="gap-2">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

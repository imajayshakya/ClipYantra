'use client';

import React, { useState, useCallback } from 'react';
import { DraftProvider, useDraftContext } from '@/components/editor/DraftProvider';
import { ExportDialog } from '@/components/studio/ExportDialog';
import { RenderVariantCard } from '@/components/studio/RenderVariantCard';
import { ValidationDiagnostics } from '@/components/studio/ValidationDiagnostics';
import { useRender } from '@/hooks/useRender';
import { Download, Plus } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';

interface EditorShellProps {
  draftId: string;
}

function EditorShellInner({ draftId }: EditorShellProps) {
  const { draft, isLoading, error, fetchDraft } = useDraftContext();
  const {
    render,
    variants,
    status,
    isLoading: isRenderLoading,
    createRender,
    fetchRenders,
    error: renderError,
  } = useRender(draftId);
  const [exportOpen, setExportOpen] = useState(false);
  const [diagnosticsOpen, setDiagnosticsOpen] = useState(false);
  const [diagnosticVariant, setDiagnosticVariant] = useState<any>(null);
  const [selectedVariant, setSelectedVariant] = useState<string | null>(null);

  React.useEffect(() => {
    if (draftId) {
      fetchDraft(draftId);
    }
  }, [draftId, fetchDraft]);

  React.useEffect(() => {
    if (draftId) {
      fetchRenders().catch(() => {
        // Renders may not exist yet for a new draft
      });
    }
  }, [draftId, fetchRenders]);

  const handleExport = useCallback(async () => {
    setExportOpen(true);
  }, []);

  const handleCreateRender = useCallback(
    async (variant: string) => {
      if (!draftId) return;
      try {
        await createRender(variant);
      } catch (err) {
        console.error('Failed to create render:', err);
      }
    },
    [draftId, createRender]
  );

  const handleOpenDiagnostics = useCallback((variant: any) => {
    setDiagnosticVariant(variant);
    setDiagnosticsOpen(true);
  }, []);

  const handleDownload = useCallback((variant: any) => {
    if (variant.file_path) {
      window.open(variant.file_path, '_blank');
    }
  }, []);

  const handleOpenInEditor = useCallback((variant: any) => {
    setSelectedVariant(variant.id);
  }, []);

  if (isLoading) {
    return (
      <div className="flex h-full flex-col items-center justify-center">
        <div className="border-primary h-8 w-8 animate-spin rounded-full border-b-2" />
        <p className="text-muted-foreground mt-2">Loading editor...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex h-full flex-col items-center justify-center p-4 text-center">
        <h2 className="text-destructive mb-2 text-lg font-medium">Failed to load editor</h2>
        <p className="text-muted-foreground mb-4">{error.message}</p>
        <Button variant="outline" onClick={() => fetchDraft(draftId)}>
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="studio-editor-shell bg-background flex h-full flex-col">
      <header className="bg-background/50 flex items-center justify-between gap-4 border-b border-border px-4 py-3">
        <div className="flex items-center gap-2">
          <h1 className="text-lg font-semibold">Clip Studio</h1>
          {draft && <span className="text-muted-foreground ml-2 text-xs">{draft.name}</span>}
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleCreateRender('9:16')}
            disabled={status === 'rendering' || status === 'validating'}
          >
            <Plus className="mr-2 h-3 w-3" aria-hidden="true" />
            Create Render
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={handleExport}
            disabled={!draft || status === 'rendering' || status === 'validating'}
          >
            <Download className="mr-2 h-4 w-4" aria-hidden="true" />
            Export
          </Button>
        </div>
      </header>

      <div className="flex-1 overflow-auto p-4">
        {draft ? (
          <div className="space-y-4">
            <section className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Render Variants</h2>
              {status === 'ready' && variants.length > 0 && (
                <Button variant="outline" size="sm" onClick={() => fetchRenders()}>
                  Refresh
                </Button>
              )}
            </section>

            {isRenderLoading && (
              <div className="text-muted-foreground flex items-center justify-center py-4">
                Rendering...
              </div>
            )}

            {renderError && (
              <div className="border-destructive/50 bg-destructive/5 text-destructive rounded border p-3 text-sm">
                {renderError}
              </div>
            )}

            {variants.length === 0 && !isRenderLoading && !renderError && (
              <div className="rounded border border-dashed border-border p-8 text-center">
                <Card className="border-none bg-transparent p-0">
                  <CardContent className="py-4 text-center">
                    <CardTitle className="text-sm font-medium">No renders yet</CardTitle>
                    <p className="text-muted-foreground mt-1 text-sm">
                      Create a render to generate short-form variants (9:16, 1:1, 16:9).
                    </p>
                  </CardContent>
                </Card>
              </div>
            )}

            {variants.length > 0 && (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {variants.map((variant) => (
                  <RenderVariantCard
                    key={variant.variant}
                    variant={variant}
                    onOpenDiagnostics={handleOpenDiagnostics}
                    onDownload={handleDownload}
                    onOpenInEditor={handleOpenInEditor}
                    disabled={status === 'rendering' || status === 'validating'}
                  />
                ))}
              </div>
            )}
          </div>
        ) : (
          <div className="flex h-full flex-col items-center justify-center p-4 text-center">
            <h2 className="text-lg font-medium">No draft selected</h2>
            <p className="text-muted-foreground mt-2">Select a draft to begin editing.</p>
          </div>
        )}
      </div>

      <Dialog open={exportOpen} onOpenChange={setExportOpen}>
        <ExportDialog
          open={exportOpen}
          onOpenChange={setExportOpen}
          storyId={draft?.id ?? draftId}
          storyTitle={draft?.name ?? 'Untitled'}
          beatsCount={draft?.metadata?.total_clips ?? 0}
          charactersCount={0}
          candidatesCount={0}
          totalDurationMinutes={draft?.duration ?? 0}
          onExport={async () => {
            setExportOpen(false);
            return null;
          }}
        />
      </Dialog>

      {diagnosticVariant && (
        <Dialog open={diagnosticsOpen} onOpenChange={() => setDiagnosticsOpen(false)}>
          <ValidationDiagnostics
            open={diagnosticsOpen}
            onOpenChange={() => setDiagnosticsOpen(false)}
            variant={diagnosticVariant}
          />
        </Dialog>
      )}
    </div>
  );
}

export function EditorShell({ draftId }: EditorShellProps) {
  return (
    <DraftProvider>
      <EditorShellInner draftId={draftId} />
    </DraftProvider>
  );
}

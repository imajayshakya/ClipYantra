'use client';

import { useState, useCallback, useMemo } from 'react';
import { Download, Copy, Check, AlertTriangle, FileJson, Loader2, X } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { cn } from '@/lib/utils';

export interface ExportSpec {
  timeline: {
    fps: number;
    duration_seconds: number;
    duration_frames: number;
  };
  tracks: Array<{
    id: string;
    name: string;
    type: string;
    clips: Array<{
      id: string;
      name: string;
      start_frame: number;
      end_frame: number;
      duration_frames: number;
      source?: {
        media_asset_id: string;
        filename: string;
        mime_type: string;
        duration_frames: number;
        duration_seconds: number;
        width?: number;
        height?: number;
        fps?: number;
      };
      caption?: {
        text: string;
        start_offset_frames: number;
        end_offset_frames: number;
      };
      metadata: Record<string, unknown>;
    }>;
  }>;
  assets: Array<{
    id: string;
    type: string;
    data: Record<string, unknown>;
  }>;
  settings: {
    format: string;
    version: string;
    profile: string;
  };
}

export interface ExportMetadata {
  generated_at: string;
  version: string;
  source_references: {
    story_id: string;
    template_id?: string;
    beat_count: number;
    character_count: number;
    candidate_count: number;
    media_asset_ids: string[];
  };
  validation_warnings: Array<{
    code: string;
    message: string;
    severity: 'info' | 'warning' | 'error';
  }>;
  total_duration_seconds: number;
  beat_count: number;
  character_count: number;
  candidate_count: number;
}

export interface ExportResponse {
  spec: ExportSpec;
  metadata: ExportMetadata;
  download_url?: string;
}

interface ExportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  storyId: string;
  storyTitle: string;
  beatsCount: number;
  charactersCount: number;
  candidatesCount: number;
  totalDurationMinutes: number;
  onExport: (
    format: string,
    includeCaptions: boolean,
    includeBroll: boolean,
    includeEffects: boolean
  ) => Promise<ExportResponse | null>;
}

export function ExportDialog({
  open,
  onOpenChange,
  storyId: _storyId,
  storyTitle,
  beatsCount,
  charactersCount,
  candidatesCount,
  totalDurationMinutes,
  onExport,
}: ExportDialogProps) {
  const [activeFormat, setActiveFormat] = useState('clip_studio_json');
  const [includeCaptions, setIncludeCaptions] = useState(true);
  const [includeBroll, setIncludeBroll] = useState(true);
  const [includeEffects, setIncludeEffects] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [exportResult, setExportResult] = useState<ExportResponse | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const formats = useMemo(
    () => [
      {
        id: 'clip_studio_json',
        label: 'Clip Studio JSON',
        description: 'Native Clip Studio format with timeline, tracks, clips, and assets',
        icon: FileJson,
        available: true,
      },
      {
        id: 'fcp_xml',
        label: 'Final Cut Pro XML (FCPXML)',
        description: 'Apple Final Cut Pro interchange format',
        icon: FileJson,
        available: false,
      },
      {
        id: 'edl',
        label: 'EDL (CMX 3600)',
        description: 'Edit Decision List for linear editing systems',
        icon: FileJson,
        available: false,
      },
      {
        id: 'aaf',
        label: 'AAF',
        description: 'Advanced Authoring Format for professional workflows',
        icon: FileJson,
        available: false,
      },
    ],
    []
  );

  const handleExport = useCallback(async () => {
    const format = formats.find((f) => f.id === activeFormat);
    if (!format?.available) {
      setExportError('This format is not yet available');
      return;
    }

    setIsExporting(true);
    setExportError(null);
    setExportResult(null);

    try {
      const result = await onExport(activeFormat, includeCaptions, includeBroll, includeEffects);
      if (result) {
        setExportResult(result);
      }
    } catch (error) {
      setExportError(error instanceof Error ? error.message : 'Export failed');
    } finally {
      setIsExporting(false);
    }
  }, [activeFormat, includeCaptions, includeBroll, includeEffects, onExport, formats]);

  const handleDownload = useCallback(async () => {
    if (!exportResult?.download_url) {
      // Create download from spec JSON
      const blob = new Blob([JSON.stringify(exportResult?.spec, null, 2)], {
        type: 'application/json',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${storyTitle.replace(/\s+/g, '_')}_export_${Date.now()}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } else {
      // Use provided download URL
      window.open(exportResult.download_url, '_blank');
    }
  }, [exportResult, storyTitle]);

  const handleCopy = useCallback(async () => {
    if (!exportResult) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(exportResult.spec, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error('Failed to copy:', error);
    }
  }, [exportResult]);

  const handleClose = useCallback(() => {
    if (!isExporting) {
      setExportResult(null);
      setExportError(null);
      onOpenChange(false);
    }
  }, [isExporting, onOpenChange]);

  const selectedFormat = formats.find((f) => f.id === activeFormat);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] max-w-4xl overflow-hidden">
        <DialogHeader>
          <DialogTitle className="flex items-center justify-between">
            <span>Export Story</span>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleClose}
              disabled={isExporting}
              aria-label="Close export dialog"
            >
              <X className="h-4 w-4" />
            </Button>
          </DialogTitle>
          <DialogDescription>
            Export &quot;{storyTitle}&quot; as a Clip Studio specification
          </DialogDescription>
        </DialogHeader>

        <div className="grid max-h-[calc(90vh-200px)] grid-cols-1 gap-6 overflow-auto p-6 lg:grid-cols-2">
          {/* Left Panel - Format Selection & Options */}
          <div className="space-y-6">
            {/* Format Selection */}
            <div className="space-y-3">
              <Label className="text-sm font-medium">Export Format</Label>
              <Select value={activeFormat} onValueChange={setActiveFormat} disabled={isExporting}>
                <SelectTrigger className="w-full">
                  <SelectValue placeholder="Select format" />
                </SelectTrigger>
                <SelectContent>
                  {formats.map((format) => (
                    <SelectItem
                      key={format.id}
                      value={format.id}
                      disabled={!format.available}
                      className={cn(
                        'flex items-center gap-2',
                        !format.available && 'text-muted-foreground/50'
                      )}
                    >
                      <format.icon className="h-4 w-4" aria-hidden="true" />
                      <span>{format.label}</span>
                      {!format.available && (
                        <span className="text-muted-foreground ml-auto text-xs">(Coming soon)</span>
                      )}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-muted-foreground text-sm">{selectedFormat?.description}</p>
            </div>

            {/* Export Options */}
            <div className="space-y-3 border-t border-border pt-4">
              <Label className="text-sm font-medium">Include in Export</Label>
              <div className="space-y-2">
                <label className="flex cursor-pointer items-center gap-2">
                  <input
                    type="checkbox"
                    checked={includeCaptions}
                    onChange={(e) => setIncludeCaptions(e.target.checked)}
                    disabled={isExporting}
                    className="border-input h-4 w-4 rounded"
                  />
                  <span className="text-sm">Captions</span>
                </label>
                <label className="flex cursor-pointer items-center gap-2">
                  <input
                    type="checkbox"
                    checked={includeBroll}
                    onChange={(e) => setIncludeBroll(e.target.checked)}
                    disabled={isExporting}
                    className="border-input h-4 w-4 rounded"
                  />
                  <span className="text-sm">B-Roll Track</span>
                </label>
                <label className="flex cursor-pointer items-center gap-2">
                  <input
                    type="checkbox"
                    checked={includeEffects}
                    onChange={(e) => setIncludeEffects(e.target.checked)}
                    disabled={isExporting}
                    className="border-input h-4 w-4 rounded"
                  />
                  <span className="text-sm">Effects Track</span>
                </label>
              </div>
            </div>

            {/* Story Summary */}
            <div className="space-y-3 border-t border-border pt-4">
              <Label className="text-sm font-medium">Story Summary</Label>
              <dl className="grid grid-cols-2 gap-2 text-sm">
                <dt className="text-muted-foreground">Beats</dt>
                <dd className="font-medium">{beatsCount}</dd>
                <dt className="text-muted-foreground">Characters</dt>
                <dd className="font-medium">{charactersCount}</dd>
                <dt className="text-muted-foreground">Candidates</dt>
                <dd className="font-medium">{candidatesCount}</dd>
                <dt className="text-muted-foreground">Est. Duration</dt>
                <dd className="font-medium">
                  {Math.floor(totalDurationMinutes / 60)}h {totalDurationMinutes % 60}m
                </dd>
              </dl>
            </div>

            {/* Validation Warnings */}
            {exportResult?.metadata.validation_warnings &&
              exportResult.metadata.validation_warnings.length > 0 && (
                <div className="space-y-2 border-t border-border pt-4">
                  <Label className="flex items-center gap-1 text-sm font-medium text-warning">
                    <AlertTriangle className="h-4 w-4" />
                    Validation Warnings
                  </Label>
                  <div className="space-y-1">
                    {exportResult.metadata.validation_warnings.map((warning, index) => (
                      <div
                        key={index}
                        className={cn(
                          'rounded border p-2 text-sm',
                          warning.severity === 'error' && 'border-destructive/50 bg-destructive/5',
                          warning.severity === 'warning' && 'border-warning/50 bg-warning/5',
                          warning.severity === 'info' && 'border-info/50 bg-info/5'
                        )}
                      >
                        <div className="font-medium">{warning.code}</div>
                        <div className="text-muted-foreground">{warning.message}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
          </div>

          {/* Right Panel - Preview */}
          <div className="space-y-4 border-l border-border pl-6">
            <Tabs defaultValue="preview" className="flex h-full flex-col">
              <TabsList className="mb-4">
                <TabsTrigger value="preview">Preview</TabsTrigger>
                <TabsTrigger value="structure">Structure</TabsTrigger>
                <TabsTrigger value="raw">Raw JSON</TabsTrigger>
              </TabsList>

              <TabsContent value="preview" className="flex-1 space-y-4 overflow-auto">
                {exportResult ? (
                  <>
                    <div className="space-y-3 text-sm">
                      <div className="flex items-center gap-2 text-green-600">
                        <Check className="h-4 w-4" />
                        <span className="font-medium">Export completed successfully</span>
                      </div>
                      <dl className="grid grid-cols-2 gap-2">
                        <dt className="text-muted-foreground">Total Duration</dt>
                        <dd className="font-medium">
                          {exportResult.metadata.total_duration_seconds.toFixed(1)}s
                        </dd>
                        <dt className="text-muted-foreground">Video Tracks</dt>
                        <dd className="font-medium">
                          {exportResult.spec.tracks.filter((t) => t.type === 'video').length}
                        </dd>
                        <dt className="text-muted-foreground">Caption Tracks</dt>
                        <dd className="font-medium">
                          {exportResult.spec.tracks.filter((t) => t.type === 'caption').length}
                        </dd>
                        <dt className="text-muted-foreground">B-Roll Tracks</dt>
                        <dd className="font-medium">
                          {exportResult.spec.tracks.filter((t) => t.type === 'broll').length}
                        </dd>
                        <dt className="text-muted-foreground">Total Clips</dt>
                        <dd className="font-medium">
                          {exportResult.spec.tracks.reduce((sum, t) => sum + t.clips.length, 0)}
                        </dd>
                        <dt className="text-muted-foreground">Assets</dt>
                        <dd className="font-medium">{exportResult.spec.assets.length}</dd>
                      </dl>
                    </div>

                    {/* Timeline preview */}
                    <div className="max-h-64 overflow-auto rounded-lg border border-border p-4">
                      <h4 className="mb-2 font-medium">Timeline (Video Track)</h4>
                      <div className="space-y-1 text-xs">
                        {exportResult.spec.tracks
                          .filter((t) => t.type === 'video')
                          .flatMap((t) => t.clips)
                          .map((clip, index) => (
                            <div
                              key={clip.id}
                              className="bg-muted/50 flex items-center gap-2 rounded p-1"
                            >
                              <span className="text-muted-foreground w-8 text-right">
                                {index + 1}.
                              </span>
                              <div className="min-w-0 flex-1">
                                <div className="truncate font-medium">{clip.name}</div>
                                <div className="text-muted-foreground">
                                  {clip.start_frame}–{clip.end_frame} ({clip.duration_frames}{' '}
                                  frames)
                                  {clip.source && ` • ${clip.source.filename}`}
                                </div>
                              </div>
                              {clip.caption && (
                                <span className="bg-primary/10 text-primary rounded px-1.5 py-0.5 text-xs">
                                  Caption
                                </span>
                              )}
                            </div>
                          ))}
                      </div>
                    </div>
                  </>
                ) : (
                  <div className="text-muted-foreground flex h-full flex-col items-center justify-center">
                    <FileJson className="mb-4 h-16 w-16 opacity-50" />
                    <p className="text-center">
                      Configure export options and click &quot;Export&quot; to preview the spec
                    </p>
                  </div>
                )}
              </TabsContent>

              <TabsContent value="structure" className="flex-1 overflow-auto">
                {exportResult ? (
                  <pre className="bg-muted/50 max-h-full overflow-auto rounded p-4 font-mono text-xs">
                    {JSON.stringify(
                      {
                        timeline: exportResult.spec.timeline,
                        tracks: exportResult.spec.tracks.map((t) => ({
                          id: t.id,
                          name: t.name,
                          type: t.type,
                          clip_count: t.clips.length,
                        })),
                        assets_count: exportResult.spec.assets.length,
                        settings: exportResult.spec.settings,
                      },
                      null,
                      2
                    )}
                  </pre>
                ) : (
                  <div className="text-muted-foreground flex h-full items-center justify-center">
                    <p>Export to see structure</p>
                  </div>
                )}
              </TabsContent>

              <TabsContent value="raw" className="flex-1 overflow-auto">
                {exportResult ? (
                  <pre className="bg-muted/50 max-h-full overflow-auto rounded p-4 font-mono text-xs">
                    {JSON.stringify(exportResult.spec, null, 2)}
                  </pre>
                ) : (
                  <div className="text-muted-foreground flex h-full items-center justify-center">
                    <p>Export to see raw JSON</p>
                  </div>
                )}
              </TabsContent>
            </Tabs>
          </div>
        </div>

        <DialogFooter className="gap-4">
          {exportError && (
            <div className="text-destructive bg-destructive/10 flex flex-1 items-center gap-2 rounded px-3 py-2 text-sm">
              <AlertTriangle className="h-4 w-4" />
              <span>{exportError}</span>
            </div>
          )}

          <Button
            variant="outline"
            onClick={handleClose}
            disabled={isExporting}
            className="ml-auto"
          >
            Cancel
          </Button>

          {!exportResult ? (
            <Button onClick={handleExport} disabled={isExporting} className="ml-2">
              {isExporting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Exporting...
                </>
              ) : (
                'Export'
              )}
            </Button>
          ) : (
            <>
              <Button variant="outline" onClick={handleCopy} disabled={isExporting}>
                {copied ? (
                  <>
                    <Check className="mr-2 h-4 w-4" />
                    Copied!
                  </>
                ) : (
                  <>
                    <Copy className="mr-2 h-4 w-4" />
                    Copy JSON
                  </>
                )}
              </Button>
              <Button onClick={handleDownload} disabled={isExporting}>
                <Download className="mr-2 h-4 w-4" />
                Download
              </Button>
            </>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

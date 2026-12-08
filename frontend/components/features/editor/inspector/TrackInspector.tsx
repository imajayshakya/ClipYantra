'use client';

import React from 'react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Input, Label, Select, Switch } from '@/components/ui/input';

export interface TrackInspectorProps {
  trackId: string | null;
  onUpdate: (trackId: string, updates: Record<string, unknown>) => void;
}

export function TrackInspector({ trackId, onUpdate }: TrackInspectorProps) {
  if (!trackId) {
    return (
      <Card>
        <CardHeader title="Track Inspector" />
        <CardContent className="text-muted-foreground py-8 text-center">
          Select a track to inspect
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader title={`Track Inspector: ${trackId}`} />
      <CardContent className="space-y-4">
        <div>
          <Label htmlFor="track-name">Name</Label>
          <Input id="track-name" placeholder="Track name" />
        </div>
        <div>
          <Label htmlFor="track-type">Type</Label>
          <Select
            id="track-type"
            options={[
              { value: 'video', label: 'Video' },
              { value: 'audio', label: 'Audio' },
              { value: 'text', label: 'Text' },
              { value: 'effect', label: 'Effect' },
            ]}
            placeholder="Video"
          />
        </div>
        <div className="flex items-center justify-between">
          <Label htmlFor="track-locked">Locked</Label>
          <Switch id="track-locked" label="" />
        </div>
        <div className="flex items-center justify-between">
          <Label htmlFor="track-visible">Visible</Label>
          <Switch id="track-visible" label="" defaultChecked />
        </div>
        <div className="flex items-center justify-between">
          <Label htmlFor="track-muted">Muted</Label>
          <Switch id="track-muted" label="" />
        </div>
      </CardContent>
    </Card>
  );
}

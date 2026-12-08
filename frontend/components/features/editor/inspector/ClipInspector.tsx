'use client';

import React from 'react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Input, Label, Select } from '@/components/ui/input';

export interface ClipInspectorProps {
  clipId: string | null;
  onUpdate: (clipId: string, updates: Record<string, unknown>) => void;
}

export function ClipInspector({ clipId, onUpdate }: ClipInspectorProps) {
  if (!clipId) {
    return (
      <Card>
        <CardHeader title="Clip Inspector" />
        <CardContent className="text-muted-foreground py-8 text-center">
          Select a clip to inspect
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader title={`Clip Inspector: ${clipId}`} />
      <CardContent className="space-y-4">
        <div>
          <Label htmlFor="clip-name">Name</Label>
          <Input id="clip-name" placeholder="Clip name" />
        </div>
        <div>
          <Label htmlFor="clip-start">Start Time</Label>
          <Input id="clip-start" type="number" step="0.1" placeholder="0" />
        </div>
        <div>
          <Label htmlFor="clip-end">End Time</Label>
          <Input id="clip-end" type="number" step="0.1" placeholder="10" />
        </div>
        <div>
          <Label>Opacity</Label>
          <Input id="opacity" type="range" min="0" max="1" step="0.01" defaultValue={1} />
        </div>
        <div>
          <Label htmlFor="blend-mode">Blend Mode</Label>
          <Select
            id="blend-mode"
            options={[
              { value: 'normal', label: 'Normal' },
              { value: 'multiply', label: 'Multiply' },
              { value: 'screen', label: 'Screen' },
              { value: 'overlay', label: 'Overlay' },
            ]}
            placeholder="Normal"
          />
        </div>
      </CardContent>
    </Card>
  );
}

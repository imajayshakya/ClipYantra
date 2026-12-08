'use client';

import React from 'react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';

export interface ColorControlsProps {
  clipId: string | null;
  onUpdate: (clipId: string, updates: Record<string, unknown>) => void;
}

export function ColorControls({ clipId, onUpdate }: ColorControlsProps) {
  if (!clipId) {
    return (
      <Card>
        <CardHeader title="Color Controls" />
        <CardContent className="text-muted-foreground py-8 text-center">
          Select a clip to adjust colors
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader title={`Color: ${clipId}`} />
      <CardContent className="space-y-4">
        <div>
          <Label htmlFor="brightness">Brightness</Label>
          <Input id="brightness" type="range" min="-100" max="100" defaultValue={0} />
        </div>
        <div>
          <Label htmlFor="contrast">Contrast</Label>
          <Input id="contrast" type="range" min="-100" max="100" defaultValue={0} />
        </div>
        <div>
          <Label htmlFor="saturation">Saturation</Label>
          <Input id="saturation" type="range" min="-100" max="100" defaultValue={0} />
        </div>
        <div>
          <Label htmlFor="hue">Hue</Label>
          <Input id="hue" type="range" min="-180" max="180" defaultValue={0} />
        </div>
        <div>
          <Label htmlFor="temperature">Temperature</Label>
          <Input id="temperature" type="range" min="-100" max="100" defaultValue={0} />
        </div>
        <div>
          <Label htmlFor="tint">Tint</Label>
          <Input id="tint" type="range" min="-100" max="100" defaultValue={0} />
        </div>
      </CardContent>
    </Card>
  );
}

'use client';

import React from 'react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';

export interface TransformControlsProps {
  clipId: string | null;
  onUpdate: (clipId: string, updates: Record<string, unknown>) => void;
}

export function TransformControls({ clipId, onUpdate }: TransformControlsProps) {
  if (!clipId) {
    return (
      <Card>
        <CardHeader title="Transform Controls" />
        <CardContent className="text-muted-foreground py-8 text-center">
          Select a clip to transform
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader title={`Transform: ${clipId}`} />
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <Label htmlFor="pos-x">Position X</Label>
            <Input id="pos-x" type="number" step="1" placeholder="0" />
          </div>
          <div>
            <Label htmlFor="pos-y">Position Y</Label>
            <Input id="pos-y" type="number" step="1" placeholder="0" />
          </div>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <Label htmlFor="scale-x">Scale X</Label>
            <Input id="scale-x" type="number" step="0.01" placeholder="1" />
          </div>
          <div>
            <Label htmlFor="scale-y">Scale Y</Label>
            <Input id="scale-y" type="number" step="0.01" placeholder="1" />
          </div>
        </div>
        <div>
          <Label htmlFor="rotation">Rotation</Label>
          <Input id="rotation" type="number" step="1" placeholder="0" />
        </div>
        <div>
          <Label htmlFor="anchor-x">Anchor X</Label>
          <Input id="anchor-x" type="number" step="0.01" placeholder="0.5" />
        </div>
        <div>
          <Label htmlFor="anchor-y">Anchor Y</Label>
          <Input id="anchor-y" type="number" step="0.01" placeholder="0.5" />
        </div>
      </CardContent>
    </Card>
  );
}

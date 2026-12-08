'use client';

import React from 'react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Input, Label, Select } from '@/components/ui/input';

export interface EffectInspectorProps {
  effectId: string | null;
  onUpdate: (effectId: string, updates: Record<string, unknown>) => void;
}

export function EffectInspector({ effectId, onUpdate }: EffectInspectorProps) {
  if (!effectId) {
    return (
      <Card>
        <CardHeader title="Effect Inspector" />
        <CardContent className="text-muted-foreground py-8 text-center">
          Select an effect to inspect
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader title={`Effect Inspector: ${effectId}`} />
      <CardContent className="space-y-4">
        <div>
          <Label htmlFor="effect-type">Effect Type</Label>
          <Select
            id="effect-type"
            options={[
              { value: 'color-correction', label: 'Color Correction' },
              { value: 'blur', label: 'Blur' },
              { value: 'sharpen', label: 'Sharpen' },
              { value: 'transform', label: 'Transform' },
            ]}
            placeholder="Select effect"
          />
        </div>
        <div>
          <Label htmlFor="effect-intensity">Intensity</Label>
          <Input id="effect-intensity" type="range" min="0" max="100" defaultValue={50} />
        </div>
        <div>
          <Label htmlFor="effect-enabled">Enabled</Label>
          <Input id="effect-enabled" type="checkbox" defaultChecked />
        </div>
      </CardContent>
    </Card>
  );
}

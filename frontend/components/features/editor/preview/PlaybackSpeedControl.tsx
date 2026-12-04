'use client';

import React from 'react';
import { Select } from '@/components/ui/input';

const speedOptions = [
  { value: '0.25', label: '0.25x' },
  { value: '0.5', label: '0.5x' },
  { value: '0.75', label: '0.75x' },
  { value: '1', label: '1x' },
  { value: '1.25', label: '1.25x' },
  { value: '1.5', label: '1.5x' },
  { value: '2', label: '2x' },
];

export interface PlaybackSpeedControlProps {
  speed: number;
  onSpeedChange: (speed: number) => void;
  className?: string;
}

export function PlaybackSpeedControl({ 
  speed, 
  onSpeedChange,
  className 
}: PlaybackSpeedControlProps) {
  return (
    <Select 
      value={speed.toString()} 
      onChange={(e) => onSpeedChange(parseFloat(e.target.value))}
      options={speedOptions}
      placeholder="1x"
      className={className}
    />
  );
}
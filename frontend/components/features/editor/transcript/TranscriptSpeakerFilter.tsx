'use client';

import React from 'react';
import { Select } from '@/components/ui/input';
import { Label } from '@/components/ui/input';
import { Users, Filter, FilterX } from '@/components/ui/icons';

export interface Speaker {
  id: string;
  name: string;
  color?: string;
  segmentCount: number;
}

export interface TranscriptSpeakerFilterProps {
  speakers: Speaker[];
  selectedSpeakers: string[];
  onChange: (speakerIds: string[]) => void;
  className?: string;
}

export function TranscriptSpeakerFilter({ 
  speakers, 
  selectedSpeakers, 
  onChange,
  className 
}: TranscriptSpeakerFilterProps) {
  const isAllSelected = selectedSpeakers.length === speakers.length && speakers.length > 0;
  const isNoneSelected = selectedSpeakers.length === 0;

  const handleSelectAll = () => {
    if (isAllSelected) {
      onChange([]);
    } else {
      onChange(speakers.map(s => s.id));
    }
  };

  const speakerOptions = speakers.map(speaker => ({
    value: speaker.id,
    label: `${speaker.name} (${speaker.segmentCount})`,
  }));

  return (
    <div className={`flex items-center gap-3 ${className || ''}`}>
      <Label className="text-sm font-medium flex items-center gap-1">
        <Filter className="h-4 w-4" />
        Speakers
      </Label>
      <Select 
        value={selectedSpeakers.join(',')} 
        onChange={(e) => onChange(e.target.value ? e.target.value.split(',') : [])}
        options={speakerOptions}
        placeholder="All speakers"
        className="w-48"
      />
      {(isAllSelected || isNoneSelected) ? null : (
        <button
          onClick={handleSelectAll}
          className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1"
          aria-label={isAllSelected ? 'Deselect all' : 'Select all'}
        >
          <FilterX className="h-3 w-3" />
          {isAllSelected ? 'Clear' : 'All'}
        </button>
      )}
    </div>
  );
}
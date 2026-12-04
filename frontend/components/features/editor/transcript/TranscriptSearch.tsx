'use client';

import React from 'react';
import { Input } from '@/components/ui/input';
import { Search, X } from '@/components/ui/icons';

export interface TranscriptSearchProps {
  value: string;
  onChange: (value: string) => void;
  onClear: () => void;
  placeholder?: string;
  className?: string;
}

export function TranscriptSearch({ 
  value, 
  onChange, 
  onClear, 
  placeholder = 'Search transcript...',
  className 
}: TranscriptSearchProps) {
  return (
    <div className={`relative ${className || ''}`}>
      <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
      <Input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="pl-10 pr-10"
        aria-label="Search transcript"
      />
      {value && (
        <button
          onClick={(e) => { e.preventDefault(); onClear(); }}
          className="absolute right-3 top-1/2 -translate-y-1/2 p-1 hover:bg-accent rounded"
          aria-label="Clear search"
        >
          <X className="h-4 w-4 text-muted-foreground" />
        </button>
      )}
    </div>
  );
}
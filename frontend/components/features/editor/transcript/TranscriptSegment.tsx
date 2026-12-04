'use client';

import React from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Button } from '@/components/ui/button';

export interface TranscriptSegmentProps {
  segment: {
    id: string;
    startTime: number;
    endTime: number;
    text: string;
    speaker?: string;
    confidence?: number;
  };
  isActive?: boolean;
  isSelected?: boolean;
  onSelect?: (segmentId: string) => void;
  onEdit?: (segmentId: string, newText: string) => void;
  onDelete?: (segmentId: string) => void;
  onPlay?: (startTime: number) => void;
  className?: string;
}

export function TranscriptSegment({ 
  segment, 
  isActive = false, 
  isSelected = false,
  onSelect, 
  onEdit, 
  onDelete, 
  onPlay,
  className 
}: TranscriptSegmentProps) {
  const [isEditing, setIsEditing] = React.useState(false);
  const [editText, setEditText] = React.useState(segment.text);
  const inputRef = React.useRef<HTMLInputElement>(null);

  React.useEffect(() => {
    if (isEditing && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [isEditing]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      onEdit?.(segment.id, editText);
      setIsEditing(false);
    } else if (e.key === 'Escape') {
      setEditText(segment.text);
      setIsEditing(false);
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    const ms = Math.floor((seconds % 1) * 1000);
    return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
  };

  return (
    <div 
      className={`flex items-start gap-3 p-3 rounded-lg transition-colors ${
        isActive ? 'bg-primary/10 border-l-2 border-primary' : ''
      } ${isSelected ? 'bg-accent' : 'hover:bg-accent/50'} ${className || ''}`}
      onClick={() => onSelect?.(segment.id)}
    >
      <div className="flex flex-col items-center gap-1 min-w-[80px]">
        <Button 
          variant="ghost" 
          size="icon" 
          className="h-6 w-6 p-0"
          onClick={(e) => { e.stopPropagation(); onPlay?.(segment.startTime); }}
          aria-label={`Play from ${formatTime(segment.startTime)}`}
        >
          ▶
        </Button>
        <span className="text-xs text-muted-foreground font-mono">
          {formatTime(segment.startTime)}
        </span>
        <span className="text-xs text-muted-foreground font-mono">
          {formatTime(segment.endTime)}
        </span>
      </div>
      <div className="flex-1 min-w-0">
        {segment.speaker && (
          <div className="text-xs font-medium text-primary mb-1">
            {segment.speaker}
          </div>
        )}
        {isEditing ? (
          <Input
            ref={inputRef}
            value={editText}
            onChange={(e) => setEditText(e.target.value)}
            onKeyDown={handleKeyDown}
            onBlur={() => { onEdit?.(segment.id, editText); setIsEditing(false); }}
            className="w-full"
          />
        ) : (
          <p 
            className="text-sm leading-relaxed cursor-text"
            onDoubleClick={() => setIsEditing(true)}
          >
            {segment.text}
          </p>
        )}
        {segment.confidence !== undefined && (
          <div className="flex items-center gap-2 mt-1 text-xs text-muted-foreground">
            <span>Confidence: {Math.round(segment.confidence * 100)}%</span>
            <div className="h-1 flex-1 bg-muted rounded-full overflow-hidden">
              <div 
                className="h-full bg-primary transition-all" 
                style={{ width: `${segment.confidence * 100}%` }}
              />
            </div>
          </div>
        )}
      </div>
      <div className="flex flex-col gap-1 opacity-0 hover:opacity-100 transition-opacity">
        <Button 
          variant="ghost" 
          size="icon" 
          className="h-6 w-6 p-0"
          onClick={(e) => { e.stopPropagation(); setIsEditing(true); }}
          aria-label="Edit segment"
        >
          ✏️
        </Button>
        <Button 
          variant="ghost" 
          size="icon" 
          className="h-6 w-6 p-0 text-destructive"
          onClick={(e) => { e.stopPropagation(); onDelete?.(segment.id); }}
          aria-label="Delete segment"
        >
          🗑️
        </Button>
      </div>
    </div>
  );
}
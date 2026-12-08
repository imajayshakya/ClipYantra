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
  className,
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
      className={`flex items-start gap-3 rounded-lg p-3 transition-colors ${
        isActive ? 'bg-primary/10 border-primary border-l-2' : ''
      } ${isSelected ? 'bg-accent' : 'hover:bg-accent/50'} ${className || ''}`}
      onClick={() => onSelect?.(segment.id)}
    >
      <div className="flex min-w-[80px] flex-col items-center gap-1">
        <Button
          variant="ghost"
          size="icon"
          className="h-6 w-6 p-0"
          onClick={(e) => {
            e.stopPropagation();
            onPlay?.(segment.startTime);
          }}
          aria-label={`Play from ${formatTime(segment.startTime)}`}
        >
          ▶
        </Button>
        <span className="text-muted-foreground font-mono text-xs">
          {formatTime(segment.startTime)}
        </span>
        <span className="text-muted-foreground font-mono text-xs">
          {formatTime(segment.endTime)}
        </span>
      </div>
      <div className="min-w-0 flex-1">
        {segment.speaker && (
          <div className="text-primary mb-1 text-xs font-medium">{segment.speaker}</div>
        )}
        {isEditing ? (
          <Input
            ref={inputRef}
            value={editText}
            onChange={(e) => setEditText(e.target.value)}
            onKeyDown={handleKeyDown}
            onBlur={() => {
              onEdit?.(segment.id, editText);
              setIsEditing(false);
            }}
            className="w-full"
          />
        ) : (
          <p
            className="cursor-text text-sm leading-relaxed"
            onDoubleClick={() => setIsEditing(true)}
          >
            {segment.text}
          </p>
        )}
        {segment.confidence !== undefined && (
          <div className="text-muted-foreground mt-1 flex items-center gap-2 text-xs">
            <span>Confidence: {Math.round(segment.confidence * 100)}%</span>
            <div className="bg-muted h-1 flex-1 overflow-hidden rounded-full">
              <div
                className="bg-primary h-full transition-all"
                style={{ width: `${segment.confidence * 100}%` }}
              />
            </div>
          </div>
        )}
      </div>
      <div className="flex flex-col gap-1 opacity-0 transition-opacity hover:opacity-100">
        <Button
          variant="ghost"
          size="icon"
          className="h-6 w-6 p-0"
          onClick={(e) => {
            e.stopPropagation();
            setIsEditing(true);
          }}
          aria-label="Edit segment"
        >
          ✏️
        </Button>
        <Button
          variant="ghost"
          size="icon"
          className="text-destructive h-6 w-6 p-0"
          onClick={(e) => {
            e.stopPropagation();
            onDelete?.(segment.id);
          }}
          aria-label="Delete segment"
        >
          🗑️
        </Button>
      </div>
    </div>
  );
}

'use client';

import * as React from 'react';
import { cn } from '@/lib/utils';

export interface TextareaProps extends Omit<
  React.TextareaHTMLAttributes<HTMLTextAreaElement>,
  'size'
> {
  label?: string;
  error?: string;
  hint?: string;
  fullWidth?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

const textareaStyles = {
  base: 'flex w-full rounded-lg border bg-surface-50 px-3 py-2.5 text-surface-900 placeholder:text-surface-400 transition-all duration-200 dark:bg-surface-800 dark:text-surface-100 dark:placeholder:text-surface-500 resize-none',
  focus: 'focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 focus:outline-none',
  disabled:
    'disabled:cursor-not-allowed disabled:opacity-50 disabled:bg-surface-100 dark:disabled:bg-surface-700',
  error: 'border-red-500 focus:border-red-500 focus:ring-red-500/20',
  sizes: {
    sm: 'h-20 text-sm px-2.5',
    md: 'h-28 text-sm',
    lg: 'h-36 text-base px-4',
  },
};

const labelStyles = 'mb-1.5 block text-sm font-medium text-surface-700 dark:text-surface-300';
const errorStyles = 'mt-1.5 text-sm text-red-600 dark:text-red-400';
const hintStyles = 'mt-1.5 text-sm text-surface-500 dark:text-surface-400';

export const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, label, error, hint, fullWidth = true, size = 'md', id, ...props }, ref) => {
    const generatedId = React.useId();
    const textareaId = id || generatedId;

    return (
      <div className={cn(fullWidth && 'w-full')}>
        {label && (
          <label htmlFor={textareaId} className={labelStyles}>
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={textareaId}
          className={cn(
            textareaStyles.base,
            textareaStyles.sizes[size],
            textareaStyles.focus,
            textareaStyles.disabled,
            error && textareaStyles.error,
            className
          )}
          {...props}
        />
        {error && <p className={errorStyles}>{error}</p>}
        {hint && !error && <p className={hintStyles}>{hint}</p>}
      </div>
    );
  }
);

Textarea.displayName = 'Textarea';

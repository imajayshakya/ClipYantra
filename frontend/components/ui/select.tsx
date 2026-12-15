'use client';

import * as React from 'react';
import { cn } from '@/lib/utils';
import { ChevronDown } from 'lucide-react';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

// Simple native select wrapper (original implementation)
export interface SelectProps extends Omit<React.SelectHTMLAttributes<HTMLSelectElement>, 'size'> {
  label?: string;
  error?: string;
  hint?: string;
  options?: SelectOption[];
  placeholder?: string;
  fullWidth?: boolean;
  size?: 'sm' | 'md' | 'lg';
  // Support for controlled component pattern
  value?: string;
  onValueChange?: (value: string) => void;
}

// For compound components pattern - these props are for the root
export interface SelectRootProps {
  value: string;
  onValueChange: (value: string) => void;
  disabled?: boolean;
  children: React.ReactNode;
}

const selectStyles = {
  base: 'flex w-full rounded-lg border bg-surface-50 px-3 py-2.5 text-surface-900 placeholder:text-surface-400 transition-all duration-200 dark:bg-surface-800 dark:text-surface-100 dark:placeholder:text-surface-500 appearance-none',
  focus: 'focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 focus:outline-none',
  disabled:
    'disabled:cursor-not-allowed disabled:opacity-50 disabled:bg-surface-100 dark:disabled:bg-surface-700',
  error: 'border-red-500 focus:border-red-500 focus:ring-red-500/20',
  sizes: {
    sm: 'h-8 text-sm px-2.5 pr-8',
    md: 'h-10 text-sm pr-8',
    lg: 'h-12 text-base px-4 pr-8',
  },
};

const labelStyles = 'mb-1.5 block text-sm font-medium text-surface-700 dark:text-surface-300';
const errorStyles = 'mt-1.5 text-sm text-red-600 dark:text-red-400';
const hintStyles = 'mt-1.5 text-sm text-surface-500 dark:text-surface-400';

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(
  (
    {
      className,
      label,
      error,
      hint,
      options,
      placeholder,
      fullWidth = true,
      size = 'md',
      id,
      ...props
    },
    ref
  ) => {
    const generatedId = React.useId();
    const selectId = id || generatedId;

    return (
      <div className={cn(fullWidth && 'w-full', 'relative')}>
        {label && (
          <label htmlFor={selectId} className={labelStyles}>
            {label}
          </label>
        )}
        <div className="relative">
          <select
            ref={ref}
            id={selectId}
            className={cn(
              selectStyles.base,
              selectStyles.sizes[size],
              selectStyles.focus,
              selectStyles.disabled,
              error && selectStyles.error,
              className
            )}
            {...props}
          >
            {placeholder && (
              <option value="" disabled>
                {placeholder}
              </option>
            )}
            {(options || []).map((option) => (
              <option key={option.value} value={option.value} disabled={option.disabled}>
                {option.label}
              </option>
            ))}
          </select>
          <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3">
            <ChevronDown className="h-4 w-4 text-surface-400" />
          </div>
        </div>
        {error && <p className={errorStyles}>{error}</p>}
        {hint && !error && <p className={hintStyles}>{hint}</p>}
      </div>
    );
  }
);

Select.displayName = 'Select';

// Radix-style compound components for compatibility with existing pages
interface SelectContextValue {
  value: string;
  onValueChange: (value: string) => void;
  disabled?: boolean;
}

const SelectContext = React.createContext<SelectContextValue | null>(null);

function useSelectContext() {
  const context = React.useContext(SelectContext);
  if (!context) {
    // Provide default context to work without SelectRoot wrapper
    return {
      value: '',
      onValueChange: () => {},
      disabled: false,
    };
  }
  return context;
}

export const SelectRoot = ({ value, onValueChange, disabled, children }: SelectRootProps) => {
  return (
    <SelectContext.Provider value={{ value, onValueChange, disabled }}>
      {children}
    </SelectContext.Provider>
  );
};

interface SelectTriggerProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  placeholder?: string;
}

export const SelectTrigger = React.forwardRef<HTMLButtonElement, SelectTriggerProps>(
  ({ className, placeholder, children, ...props }, ref) => {
    const { value, onValueChange, disabled } = useSelectContext();
    const selectedOption =
      children && typeof children === 'object' && 'props' in children
        ? React.Children.toArray(children).find(
            (child): child is React.ReactElement =>
              React.isValidElement(child) && child.props?.value === value
          )
        : null;

    return (
      <button
        ref={ref}
        type="button"
        role="combobox"
        aria-expanded="false"
        aria-haspopup="listbox"
        disabled={disabled}
        className={cn(
          'flex h-10 w-full items-center justify-between rounded-lg border border-surface-300 bg-white px-3 py-2 text-sm text-surface-900 placeholder:text-surface-400 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:cursor-not-allowed disabled:opacity-50 dark:border-surface-600 dark:bg-surface-800 dark:text-surface-100',
          className
        )}
        {...props}
      >
        {selectedOption ? selectedOption.props.children : placeholder}
        <ChevronDown className="ml-2 h-4 w-4 shrink-0 text-surface-400" />
      </button>
    );
  }
);

SelectTrigger.displayName = 'SelectTrigger';

interface SelectContentProps extends Omit<React.HTMLAttributes<HTMLDivElement>, 'value'> {
  position?: 'popper' | 'inline';
}

export const SelectContent = React.forwardRef<HTMLDivElement, SelectContentProps>(
  ({ className, children, position = 'popper', ...props }, ref) => {
    const { value, onValueChange, disabled } = useSelectContext();

    return (
      <div
        ref={ref}
        role="listbox"
        className={cn(
          'relative z-50 max-h-96 min-w-[8rem] overflow-hidden rounded-lg border border-surface-200 bg-white p-1 text-surface-900 shadow-lg dark:border-surface-700 dark:bg-surface-800 dark:text-surface-100',
          className
        )}
        {...props}
      >
        {children}
      </div>
    );
  }
);

SelectContent.displayName = 'SelectContent';

interface SelectItemProps extends Omit<React.HTMLAttributes<HTMLDivElement>, 'value'> {
  value: string;
  disabled?: boolean;
}

export const SelectItem = React.forwardRef<HTMLDivElement, SelectItemProps>(
  ({ className, value: itemValue, disabled, children, ...props }, ref) => {
    const { value: activeValue, onValueChange, disabled: rootDisabled } = useSelectContext();

    const isSelected = activeValue === itemValue;
    const isDisabled = disabled || rootDisabled;

    const handleClick = () => {
      if (!isDisabled) {
        onValueChange(itemValue);
      }
    };

    return (
      <div
        ref={ref}
        role="option"
        aria-selected={isSelected}
        aria-disabled={isDisabled}
        data-value={itemValue}
        onClick={handleClick}
        className={cn(
          'relative flex w-full cursor-default select-none items-center rounded-sm py-1.5 pl-3 pr-8 text-sm outline-none focus:bg-brand-100 focus:text-brand-900 data-[disabled]:pointer-events-none data-[disabled]:opacity-50 dark:focus:bg-brand-900/30 dark:focus:text-brand-100',
          isSelected && 'bg-brand-100 text-brand-900 dark:bg-brand-900/30 dark:text-brand-100',
          className
        )}
        {...props}
      >
        {children}
        {isSelected && <span className="absolute right-3 h-4 w-4 text-brand-600">✓</span>}
      </div>
    );
  }
);

SelectItem.displayName = 'SelectItem';

export const SelectValue = ({ placeholder }: { placeholder?: string }) => {
  const { value } = useSelectContext();
  // This would need the options to find the label - simplified for placeholder
  return <span>{value || placeholder}</span>;
};

export const SelectSeparator = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, ...props }, ref) => (
  <div
    ref={ref}
    className={cn('-mx-1 my-1 h-px bg-surface-200 dark:bg-surface-700', className)}
    {...props}
  />
));

SelectSeparator.displayName = 'SelectSeparator';

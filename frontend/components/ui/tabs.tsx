'use client';

import * as React from 'react';
import { cn } from '@/lib/utils';

interface TabsContextValue<T extends string = string> {
  value: T;
  onValueChange: (value: T) => void;
  orientation: 'horizontal' | 'vertical';
  activationMode: 'automatic' | 'manual';
}

const TabsContext = React.createContext<TabsContextValue<string> | null>(null);

function useTabsContext<T extends string = string>() {
  const context = React.useContext(TabsContext) as TabsContextValue<T> | null;
  if (!context) {
    throw new Error('Tabs components must be used within Tabs');
  }
  return context;
}

interface TabsProps<T extends string = string> extends React.HTMLAttributes<HTMLDivElement> {
  value?: T;
  onValueChange?: (value: T) => void;
  defaultValue?: T;
  children: React.ReactNode;
  orientation?: 'horizontal' | 'vertical';
  activationMode?: 'automatic' | 'manual';
}

const Tabs = React.forwardRef<HTMLDivElement, TabsProps<string>>(
  (
    {
      className,
      value,
      onValueChange,
      defaultValue,
      children,
      orientation = 'horizontal',
      activationMode = 'automatic',
      ...props
    },
    ref
  ) => {
    // Support both controlled and uncontrolled modes
    const [uncontrolledValue, setUncontrolledValue] = React.useState<string>(defaultValue || '');
    const isControlled = value !== undefined;
    const currentValue = isControlled ? value : uncontrolledValue;
    const handleValueChange = React.useCallback(
      (newValue: string) => {
        if (!isControlled) {
          setUncontrolledValue(newValue);
        }
        onValueChange?.(newValue as any);
      },
      [isControlled, onValueChange]
    );

    const contextValue = React.useMemo(
      () => ({
        value: currentValue,
        onValueChange: handleValueChange,
        orientation,
        activationMode,
      }),
      [currentValue, handleValueChange, orientation, activationMode]
    );

    return (
      <TabsContext.Provider value={contextValue}>
        <div
          ref={ref}
          className={cn('flex flex-col gap-4', className)}
          data-orientation={orientation}
          data-activation-mode={activationMode}
          {...props}
        >
          {children}
        </div>
      </TabsContext.Provider>
    );
  }
);

Tabs.displayName = 'Tabs';

Tabs.displayName = 'Tabs';

interface TabsListProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  'aria-label'?: string;
}

const TabsList = React.forwardRef<HTMLDivElement, TabsListProps>(
  ({ className, children, 'aria-label': ariaLabel, ...props }, ref) => {
    return (
      <div
        ref={ref}
        role="tablist"
        aria-label={ariaLabel}
        className={cn(
          'inline-flex items-center justify-center gap-1 rounded-lg bg-surface-100 p-1 text-surface-500 dark:bg-surface-800 dark:text-surface-400',
          className
        )}
        {...props}
      >
        {children}
      </div>
    );
  }
);

TabsList.displayName = 'TabsList';

interface TabsTriggerProps<T extends string = string> extends Omit<
  React.ButtonHTMLAttributes<HTMLButtonElement>,
  'value'
> {
  value: T;
  disabled?: boolean;
  asChild?: boolean;
}

const TabsTrigger = React.forwardRef<HTMLButtonElement, TabsTriggerProps>(
  (
    { className, value: triggerValue, disabled = false, children, asChild = false, ...props },
    ref
  ) => {
    const { value: activeValue, onValueChange, orientation } = useTabsContext<string>();
    const isActive = activeValue === triggerValue;

    const handleClick = () => {
      if (!disabled) {
        onValueChange(triggerValue);
      }
    };

    if (asChild && typeof children === 'object' && React.isValidElement(children)) {
      // Remove value from props since it's not valid for Link
      return React.cloneElement(children as React.ReactElement, {
        className: cn(
          'relative inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1.5 text-sm font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500/20 disabled:pointer-events-none disabled:opacity-50',
          'data-[state=active]:bg-white data-[state=active]:text-surface-900 data-[state=active]:shadow-sm dark:data-[state=active]:bg-surface-900 dark:data-[state=active]:text-surface-100',
          'hover:bg-white/50 dark:hover:bg-surface-700/50',
          children.props.className,
          className
        ),
        disabled: disabled,
        ariaDisabled: disabled,
        onClick: handleClick,
        ...props,
      });
    }

    return (
      <button
        ref={ref}
        role="tab"
        aria-selected={isActive}
        aria-disabled={disabled}
        disabled={disabled}
        onClick={handleClick}
        className={cn(
          'relative inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1.5 text-sm font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500/20 disabled:pointer-events-none disabled:opacity-50',
          'data-[state=active]:bg-white data-[state=active]:text-surface-900 data-[state=active]:shadow-sm dark:data-[state=active]:bg-surface-900 dark:data-[state=active]:text-surface-100',
          'hover:bg-white/50 dark:hover:bg-surface-700/50',
          className
        )}
        {...props}
      >
        {children}
      </button>
    );
  }
);

TabsTrigger.displayName = 'TabsTrigger';

interface TabsContentProps<T extends string = string> extends Omit<
  React.HTMLAttributes<HTMLDivElement>,
  'value'
> {
  value: T;
  forceMount?: boolean;
}

const TabsContent = React.forwardRef<HTMLDivElement, TabsContentProps>(
  ({ className, value: contentValue, forceMount = false, children, ...props }, ref) => {
    const { value: activeValue, orientation } = useTabsContext<string>();
    const isActive = activeValue === contentValue;

    if (!forceMount && !isActive) {
      return null;
    }

    return (
      <div
        ref={ref}
        role="tabpanel"
        aria-labelledby={`tab-${contentValue}`}
        hidden={!isActive}
        className={cn(
          'mt-2 ring-offset-surface-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500/20',
          className
        )}
        {...props}
      >
        {children}
      </div>
    );
  }
);

TabsContent.displayName = 'TabsContent';

export { Tabs, TabsList, TabsTrigger, TabsContent };

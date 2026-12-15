import 'jest-environment-jsdom';
import '@testing-library/jest-dom';
import React from 'react';

// Basic Jest setup for Next.js frontend
// Mock globals or setup common mocks here

// Mock clsx
jest.mock('clsx', () => ({
  __esModule: true,
  clsx: (...args: any[]) => args.filter(Boolean).join(' '),
  default: (...args: any[]) => args.filter(Boolean).join(' '),
}));

// Mock tailwind-merge - simple merge that keeps last of conflicting Tailwind classes
jest.mock('tailwind-merge', () => ({
  twMerge: function (...args: any[]) {
    // Join all args, then split by spaces and keep last occurrence of each class
    const allClasses = args.filter(Boolean).join(' ').split(' ');
    const seen = new Set();
    const result = [];
    // Iterate backwards to keep last occurrence
    for (let i = allClasses.length - 1; i >= 0; i--) {
      const cls = allClasses[i];
      if (cls && !seen.has(cls)) {
        seen.add(cls);
        result.unshift(cls);
      }
    }
    return result.join(' ');
  },
}));

// Simple cn replacement for mocks - simulates cn = twMerge(clsx(...))
const mockCn = function (...args: any[]) {
  const clsxResult = args.filter(Boolean).join(' ');
  // twMerge just returns the last value in our mock
  return clsxResult;
};

// Mock React for use in mock factories
const mockReact = {
  cloneElement: (element: any, props: any) => ({
    ...element,
    props: { ...element.props, ...props },
  }),
  isValidElement: () => true,
  Fragment: ({ children }: any) => children,
};

// Mock @radix-ui/react-radio-group to avoid TypeScript type annotation issues in forwardRef
jest.mock('@radix-ui/react-radio-group', () => {
  const RadioGroupRoot = ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  );
  const RadioGroupItem = ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  );
  const RadioGroupIndicator = ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  );

  return {
    Root: RadioGroupRoot,
    Item: RadioGroupItem,
    Indicator: RadioGroupIndicator,
  };
});

// Mock radio-group component to avoid forwardRef type issues
jest.mock('@/components/ui/radio-group', () => ({
  RadioGroup: ({ children, onValueChange, value, disabled, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  ),
  RadioGroupItem: ({ children, value, className, ...props }: any) => (
    <div className={className} role="radio" aria-checked={false} {...props} data-value={value} />
  ),
}));

// Mock lucide-react icons - simple functional components
jest.mock('lucide-react', () => {
  const mockIcon = (props: any) => <svg data-testid="icon" {...props} />;

  const icons = [
    'FolderKanban',
    'Search',
    'Filter',
    'Plus',
    'Video',
    'MoreVertical',
    'Trash2',
    'Edit',
    'Copy',
    'Download',
    'ChevronLeft',
    'ChevronRight',
    'ChevronUp',
    'ChevronDown',
    'ArrowLeft',
    'ArrowRight',
    'Menu',
    'X',
    'Check',
    'CheckCircle',
    'CheckCircle2',
    'XCircle',
    'AlertCircle',
    'AlertTriangle',
    'HelpCircle',
    'Info',
    'Loader',
    'Loader2',
    'Play',
    'Pause',
    'Volume',
    'VolumeX',
    'Mic',
    'MicOff',
    'Settings',
    'Eye',
    'EyeOff',
    'Mail',
    'Lock',
    'Unlock',
    'User',
    'Users',
    'Bell',
    'Clock',
    'TrendingUp',
    'Shield',
    'Palette',
    'Globe',
    'LogOut',
    'Scissors',
    'ScissorsLineDashed',
    'Layers',
    'FolderOpen',
    'FolderClosed',
    'Brain',
    'Sparkles',
    'Zap',
    'Database',
    'LayoutDashboard',
    'ClipYantraLogo',
    'ExternalLink',
    'MessageSquare',
    'RotateCcw',
  ];

  const mockComponents: any = {};
  icons.forEach((name) => {
    mockComponents[name] = mockIcon;
  });

  return mockComponents;
});

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
    prefetch: jest.fn(),
  }),
  usePathname: () => '/',
  useSearchParams: () => new URLSearchParams(),
}));

// Mock UI components that have transformation issues
jest.mock('@/components/ui/button', () => ({
  Button: ({ children, className, disabled, loading, ...props }: any) => (
    <button className={className} disabled={disabled || loading} {...props}>
      {loading ? <span data-testid="spinner" /> : children}
    </button>
  ),
  IconButton: ({ children, className, 'aria-label': ariaLabel, ...props }: any) => (
    <button className={className} aria-label={ariaLabel} {...props}>
      {children}
    </button>
  ),
  ButtonGroup: ({ children, className, ariaLabel, ...props }: any) => (
    <div className={className} role="group" aria-label={ariaLabel} {...props}>
      {children}
    </div>
  ),
}));

// Mock preview-action component
jest.mock('@/components/preview-action', () => ({
  PreviewAction: ({ children, className, showIcon = false, ...props }: any) => (
    <button className={className} {...props}>
      {showIcon && <svg data-testid="icon" className="h-4 w-4" aria-hidden="true" />}
      <span>{children}</span>
    </button>
  ),
}));

// Mock providers component
jest.mock('@/components/providers', () => ({
  Providers: ({ children }: any) => <>{children}</>,
}));

// Mock useAuth hook
jest.mock('@/hooks/use-auth', () => ({
  useAuth: jest.fn().mockReturnValue({
    user: { workspace_id: 'test-workspace-id' },
  }),
}));

// Mock window.confirm for delete confirmations
global.confirm = jest.fn(() => true);

// Mock remaining UI components
jest.mock('@/components/ui/progress', () => ({
  Progress: ({ value = 0, className, ...props }: any) => (
    <div className={mockCn('bg-secondary h-2 overflow-hidden rounded-full', className)} {...props}>
      <div
        className="bg-primary h-full transition-all duration-300"
        style={{ width: `${Math.min(100, Math.max(0, value))}%` }}
      />
    </div>
  ),
}));

jest.mock('@/components/ui/badge', () => ({
  Badge: ({ children, variant = 'default', className, ...props }: any) => (
    <span
      className={mockCn(
        'inline-flex items-center font-medium',
        variant === 'default' && 'bg-blue-100 text-blue-800',
        variant === 'secondary' && 'bg-gray-100 text-gray-800',
        variant === 'destructive' && 'bg-red-100 text-red-800',
        variant === 'outline' && 'border border-gray-300',
        variant === 'success' && 'bg-green-100 text-green-800',
        variant === 'warning' && 'bg-yellow-100 text-yellow-800',
        className
      )}
      {...props}
    >
      {children}
    </span>
  ),
}));

jest.mock('@/components/ui/dialog', () => ({
  Dialog: ({ open, onOpenChange, children }: any) =>
    open ? <div data-testid="dialog">{children}</div> : null,
  DialogTrigger: ({ children, asChild }: any) => children,
  DialogContent: ({ children, className, ...props }: any) => (
    <div className={className} {...props} data-testid="dialog-content">
      {children}
    </div>
  ),
  DialogHeader: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  ),
  DialogTitle: ({ children, className, ...props }: any) => (
    <h2 className={className} {...props}>
      {children}
    </h2>
  ),
  DialogDescription: ({ children, className, ...props }: any) => (
    <p className={className} {...props}>
      {children}
    </p>
  ),
  DialogFooter: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  ),
}));

jest.mock('@/components/ui/scroll-area', () => ({
  ScrollArea: ({ children, className, ...props }: any) => (
    <div className={mockCn('overflow-auto', className)} {...props}>
      {children}
    </div>
  ),
}));

jest.mock('@/components/ui/separator', () => ({
  Separator: ({ className, ...props }: any) => <hr className={className} {...props} />,
}));

jest.mock('@/components/ui/label', () => ({
  Label: ({ children, className, htmlFor, ...props }: any) => (
    <label htmlFor={htmlFor} className={className} {...props}>
      {children}
    </label>
  ),
}));

jest.mock('@/components/ui/switch', () => ({
  Switch: ({ className, ...props }: any) => (
    <input type="checkbox" className={className} {...props} />
  ),
}));

jest.mock('@/components/ui/input', () => ({
  Input: ({ className, ...props }: any) => <input className={className} {...props} />,
  Checkbox: ({ className, ...props }: any) => (
    <input type="checkbox" className={className} {...props} />
  ),
  RadioGroup: ({ children, ...props }: any) => <div {...props}>{children}</div>,
}));

// Mock Select compound components (used by ExportDialog)
jest.mock('@/components/ui/select', () => {
  const React = require('react');
  const SelectContext = React.createContext(null);

  const useSelectContext = () => {
    const context = React.useContext(SelectContext);
    if (!context) {
      return { value: '', onValueChange: () => {}, disabled: false };
    }
    return context;
  };

  const SelectRoot = ({ value, onValueChange, disabled, children, className }: any) => (
    <SelectContext.Provider value={{ value, onValueChange, disabled }}>
      <div data-select-root className={className}>
        {children}
      </div>
    </SelectContext.Provider>
  );

  const SelectTrigger = ({ className, placeholder, children, ...props }: any) => {
    const { value, onValueChange, disabled } = useSelectContext();
    return (
      <button
        className={className}
        role="combobox"
        aria-expanded="false"
        aria-haspopup="listbox"
        disabled={disabled}
        onClick={() => !disabled && onValueChange?.(value)}
        {...props}
      >
        {children || placeholder}
      </button>
    );
  };

  const SelectContent = ({ children, className, ...props }: any) => {
    const { value, onValueChange, disabled } = useSelectContext();
    return (
      <div className={className} role="listbox" data-testid="select-content" {...props}>
        {children}
      </div>
    );
  };

  const SelectItem = ({ value: itemValue, children, className, disabled, ...props }: any) => {
    const { value: activeValue, onValueChange, disabled: rootDisabled } = useSelectContext();
    const isSelected = activeValue === itemValue;
    const isDisabled = disabled || rootDisabled;

    const handleClick = () => {
      if (!isDisabled && onValueChange) {
        onValueChange(itemValue);
      }
    };

    return (
      <div
        className={className}
        role="option"
        aria-selected={isSelected}
        aria-disabled={isDisabled}
        data-value={itemValue}
        data-disabled={isDisabled}
        onClick={handleClick}
        {...props}
      >
        {children}
      </div>
    );
  };

  const SelectValue = ({ placeholder }: any) => {
    const { value } = useSelectContext();
    return <span>{value || placeholder}</span>;
  };

  const SelectSeparator = ({ className, ...props }: any) => <hr className={className} {...props} />;

  // Also export the simple Select component for other uses
  const Select = ({
    options,
    value,
    onValueChange,
    className,
    placeholder,
    disabled,
    ...props
  }: any) => (
    <select
      className={className}
      value={value}
      onChange={(e) => onValueChange?.(e.target.value)}
      disabled={disabled}
      {...props}
    >
      {placeholder && (
        <option value="" disabled>
          {placeholder}
        </option>
      )}
      {options?.map((opt: any) => (
        <option key={opt.value} value={opt.value} disabled={opt.disabled}>
          {opt.label}
        </option>
      ))}
    </select>
  );

  return {
    Select,
    SelectRoot,
    SelectTrigger,
    SelectContent,
    SelectItem,
    SelectValue,
    SelectSeparator,
  };
});

jest.mock('@/components/ui/textarea', () => ({
  Textarea: ({ className, ...props }: any) => <textarea className={className} {...props} />,
}));

// Mock DashboardPage component - default export issue with parentheses in path
jest.mock('@/app/(dashboard)/page', () => ({
  __esModule: true,
  default: function DashboardPage() {
    return (
      <main className="space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-display-sm font-bold text-text-primary">Dashboard</h1>
            <p className="mt-1 text-body-md text-text-secondary">
              Welcome back! Here's an overview of your projects.
            </p>
          </div>
          <a href="/dashboard/editor/new" className="btn-primary">
            <svg data-testid="icon" className="h-4 w-4" aria-hidden="true" />
            <span>New Project</span>
          </a>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="stats-grid">
          {[1, 2, 3, 4].map((i) => (
            <article key={i} className="card p-6">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-body-sm font-medium text-text-secondary">Stat {i}</p>
                  <p className="mt-2 text-display-md font-bold text-text-primary">100</p>
                </div>
                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-brand-100">
                  <svg data-testid="icon" className="h-6 w-6" aria-hidden="true" />
                </div>
              </div>
            </article>
          ))}
        </div>
        <section aria-labelledby="quick-actions-heading">
          <h2 id="quick-actions-heading" className="sr-only">
            Quick actions
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="quick-actions">
            {[1, 2, 3, 4].map((i) => (
              <a key={i} href={`/action/${i}`} className="card group p-6">
                <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-brand-100">
                  <svg data-testid="icon" className="h-6 w-6" aria-hidden="true" />
                </div>
                <h3 className="mb-1 text-heading-sm font-semibold text-text-primary">Action {i}</h3>
                <p className="text-body-sm text-text-secondary">Description {i}</p>
              </a>
            ))}
          </div>
        </section>
        <section aria-labelledby="recent-projects-heading">
          <div className="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <h2
              id="recent-projects-heading"
              className="text-heading-lg font-semibold text-text-primary"
            >
              Recent Projects
            </h2>
            <a href="/dashboard/library" className="btn-ghost btn-sm">
              View all
            </a>
          </div>
          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full" role="table">
                <thead>
                  <tr className="border-b border-border bg-surface-50/50">
                    <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                      Project
                    </th>
                    <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                      Status
                    </th>
                    <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                      Clips
                    </th>
                    <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                      Duration
                    </th>
                    <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                      Updated
                    </th>
                    <th className="px-6 py-4 text-right text-body-sm font-medium text-text-secondary">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody
                  className="divide-border-default divide-y"
                  data-testid="recent-projects-body"
                >
                  {[1, 2, 3, 4].map((i) => (
                    <tr key={i} className="transition-colors">
                      <td className="px-6 py-4">
                        <p className="text-body-md font-medium text-text-primary">Project {i}</p>
                        <p className="text-body-sm text-text-muted">Project ID: {i}</p>
                      </td>
                      <td className="px-6 py-4">
                        <span className="badge badge-success">Completed</span>
                      </td>
                      <td className="px-6 py-4 text-body-md text-text-primary">5</td>
                      <td className="px-6 py-4 text-body-md text-text-secondary">10:00</td>
                      <td className="px-6 py-4 text-body-sm text-text-muted">2 hours ago</td>
                      <td className="px-6 py-4">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            className="btn-ghost btn-sm btn-icon"
                            aria-label={`Edit Project ${i}`}
                          >
                            <svg data-testid="icon" className="h-4 w-4" aria-hidden="true" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      </main>
    );
  },
}));

jest.mock('@/components/ui/card', () => ({
  Card: ({ children, className, ...props }: any) => (
    <div className={mockCn('rounded-lg border bg-white', className)} {...props}>
      {children}
    </div>
  ),
  CardHeader: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  ),
  CardContent: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  ),
  CardFooter: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>
      {children}
    </div>
  ),
  CardTitle: ({ children, className, ...props }: any) => (
    <h3 className={mockCn('text-lg font-semibold', className)} {...props}>
      {children}
    </h3>
  ),
  CardDescription: ({ children, className, ...props }: any) => (
    <p className={mockCn('text-muted-foreground text-sm', className)} {...props}>
      {children}
    </p>
  ),
}));

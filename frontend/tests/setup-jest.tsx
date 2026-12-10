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
  twMerge: function(...args: any[]) {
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
const mockCn = function(...args: any[]) {
  const clsxResult = args.filter(Boolean).join(' ');
  // twMerge just returns the last value in our mock
  return clsxResult;
};

// Mock @radix-ui/react-radio-group to avoid TypeScript type annotation issues in forwardRef
jest.mock('@radix-ui/react-radio-group', () => {
  const RadioGroupRoot = ({ children, className, ...props }: any) => (
    <div className={className} {...props}>{children}</div>
  );
  const RadioGroupItem = ({ children, className, ...props }: any) => (
    <div className={className} {...props}>{children}</div>
  );
  const RadioGroupIndicator = ({ children, className, ...props }: any) => (
    <div className={className} {...props}>{children}</div>
  );

  return {
    Root: RadioGroupRoot,
    Item: RadioGroupItem,
    Indicator: RadioGroupIndicator,
  };
});

// Mock radio-group component to avoid forwardRef type issues
const mockReact = require('react');
jest.mock('@/components/ui/radio-group', () => ({
  RadioGroup: ({ children, onValueChange, value, disabled, className, ...props }: any) => (
    <div className={className} {...props}>
      {mockReact.Children.map(children, (child: React.ReactElement) => {
        if (mockReact.isValidElement(child)) {
          return mockReact.cloneElement(child, {
            ...child.props,
            onClick: () => onValueChange?.(child.props.value),
            checked: child.props.value === value,
            disabled: disabled || child.props.disabled,
          });
        }
        return child;
      })}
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
    <button className={className} aria-label={ariaLabel} {...props}>{children}</button>
  ),
  ButtonGroup: ({ children, className, ariaLabel, ...props }: any) => (
    <div className={className} role="group" aria-label={ariaLabel} {...props}>{children}</div>
  ),
}));

jest.mock('@/components/ui/card', () => ({
  Card: ({ children, className, ...props }: any) => (
    <div className={mockCn('rounded-lg border bg-white', className)} {...props}>{children}</div>
  ),
  CardHeader: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>{children}</div>
  ),
  CardContent: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>{children}</div>
  ),
  CardFooter: ({ children, className, ...props }: any) => (
    <div className={className} {...props}>{children}</div>
  ),
  CardTitle: ({ children, className, ...props }: any) => (
    <h3 className={mockCn('text-lg font-semibold', className)} {...props}>{children}</h3>
  ),
  CardDescription: ({ children, className, ...props }: any) => (
    <p className={mockCn('text-sm text-muted-foreground', className)} {...props}>{children}</p>
  ),
}));

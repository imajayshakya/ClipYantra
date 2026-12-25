import AuthLayout from '@/app/components/AuthLayout';

export const metadata = {
  title: 'Sign up | ClipYantra',
  description: 'Create a ClipYantra account to start creating clips.',
};

export default function RegisterLayout({ children }: { children: React.ReactNode }) {
  return <AuthLayout>{children}</AuthLayout>;
}

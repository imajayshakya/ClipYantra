import AuthLayout from '@/app/components/AuthLayout';

export const metadata = {
  title: 'Log in | ClipYantra',
  description: 'Sign in to your ClipYantra account to start creating clips.',
};

export default function LoginLayout({ children }: { children: React.ReactNode }) {
  return <AuthLayout>{children}</AuthLayout>;
}

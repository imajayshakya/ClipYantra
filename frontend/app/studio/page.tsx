import Link from 'next/link';

export const metadata = {
  title: 'Clip Studio | ClipYantra',
  description: 'Clip Studio editor entry point.',
};

export default function StudioPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-background-primary p-6">
      <div className="card max-w-md p-8 text-center">
        <h1 className="mb-2 text-heading-xl font-bold text-text-primary">Clip Studio</h1>
        <p className="mb-6 text-body-md text-text-secondary">
          Clip Studio is not implemented yet. Open a project from the dashboard to use the
          current editor.
        </p>
        <div className="flex flex-col justify-center gap-3 sm:flex-row">
          <Link href="/dashboard/editor" className="btn-primary">
            Open Editor
          </Link>
          <Link href="/dashboard" className="btn-outline">
            Back to Dashboard
          </Link>
        </div>
      </div>
    </main>
  );
}

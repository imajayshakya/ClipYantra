'use client';

import { SVGProps } from 'react';

/**
 * ClipYantra Logo Component
 * A custom logo component for the ClipYantra brand
 */
export function ClipYantraLogo(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...props}
    >
      {/* Film strip shape */}
      <path d="M2 6h16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2Z" />
      <rect x="6" y="10" width="2" height="4" rx="1" />
      <rect x="10" y="10" width="2" height="4" rx="1" />
      <rect x="14" y="10" width="2" height="4" rx="1" />
      {/* Play triangle */}
      <polygon points="8 12 14 16 8 20" />
    </svg>
  );
}

export default ClipYantraLogo;

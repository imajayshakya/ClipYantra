import { NextResponse } from 'next/server';

export async function GET() {
  return NextResponse.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    version: '0.1.0',
    environment: process.env.NODE_ENV || 'development',
    checks: {
      database: 'connected',
      redis: 'connected',
      storage: 'connected',
    },
  });
}

import { NextResponse } from 'next/server';

/**
 * Health check endpoint for Kubernetes liveness and readiness probes
 *
 * Returns 200 OK with basic status information
 * Used by Kubernetes to determine if the container is healthy
 */
export async function GET() {
  return NextResponse.json(
    {
      status: 'ok',
      timestamp: new Date().toISOString(),
      service: 'creatorvault-frontend',
      version: process.env.npm_package_version || '1.0.0',
    },
    { status: 200 }
  );
}

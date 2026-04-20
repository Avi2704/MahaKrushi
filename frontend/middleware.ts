import { type NextRequest, NextResponse } from 'next/server';

export function middleware(request: NextRequest) {
  // Auth is handled client-side via AuthContext and localStorage JWT tokens.
  return NextResponse.next();
}


export const config = {
  matcher: [
    '/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
  ],
};

import Link from "next/link";

import { Logo } from "@/components/Logo";

// Public pages Meta and customers need to reach without signing in.
export default function LegalLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <main className="min-h-screen bg-canvas px-4 py-10">
      <div className="mx-auto max-w-3xl">
        <Link href="/" className="inline-block">
          <Logo className="text-xl" tagline />
        </Link>
        <article className="legal mt-8 rounded-card border border-line bg-surface p-8 text-sm leading-relaxed text-ink shadow-card [&_h1]:mb-2 [&_h1]:text-2xl [&_h1]:font-semibold [&_h2]:mt-8 [&_h2]:mb-2 [&_h2]:text-lg [&_h2]:font-semibold [&_li]:mt-1 [&_p]:mt-3 [&_ul]:mt-2 [&_ul]:list-disc [&_ul]:pl-6">
          {children}
        </article>
        <nav className="mt-6 flex gap-4 text-xs text-muted">
          <Link href="/privacy">Privacy policy</Link>
          <Link href="/terms">Terms of service</Link>
          <Link href="/data-deletion">Data deletion</Link>
        </nav>
      </div>
    </main>
  );
}

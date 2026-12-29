import Link from "next/link";

import { Logo } from "@/components/Logo";
import { ThemeToggle } from "@/components/ThemeToggle";

export const SITE_NAV = [
  { href: "#features", label: "Features" },
  { href: "#solutions", label: "Solutions" },
  { href: "#industries", label: "Industries" },
  { href: "#pricing", label: "Pricing" },
  { href: "#healthcare", label: "Healthcare" },
  { href: "#security", label: "Security" },
  { href: "#docs", label: "Docs" },
  { href: "#contact", label: "Contact" },
];

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-canvas/85 backdrop-blur">
      <div className="mx-auto flex h-[72px] max-w-6xl items-center gap-6 px-5">
        <Link href="/" aria-label="XploChat home" className="shrink-0 text-base">
          <Logo />
        </Link>

        <nav aria-label="Main" className="hidden items-center gap-5 text-[15px] text-ink-2 lg:flex">
          {SITE_NAV.map((n) => (
            <a key={n.href} href={n.href} className="hover:text-ink">
              {n.label}
            </a>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-2 sm:gap-4">
          <ThemeToggle label align="right" className="hidden sm:block" />
          <ThemeToggle align="right" className="sm:hidden" />
          <Link href="/login" className="hidden text-[15px] font-medium text-ink-2 hover:text-ink sm:inline">
            Sign in
          </Link>
          <Link
            href="/register"
            className="inline-flex items-center rounded-full bg-ink px-4 py-2 text-[15px] font-semibold text-canvas hover:opacity-90"
          >
            Get started
          </Link>

          {/* Phones and tablets: the section links in a disclosure (no script needed). */}
          <details className="group relative lg:hidden">
            <summary
              aria-label="Menu"
              className="flex h-10 w-10 cursor-pointer list-none items-center justify-center rounded-full text-ink-2 shadow-[inset_0_0_0_1.5px_var(--xp-line)] [&::-webkit-details-marker]:hidden"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
                <path d="M4 7h16M4 12h16M4 17h16" />
              </svg>
            </summary>
            <nav
              aria-label="Main"
              className="absolute top-12 right-0 w-56 rounded-card border border-line bg-surface p-2 text-sm shadow-card"
            >
              {SITE_NAV.map((n) => (
                <a key={n.href} href={n.href} className="block rounded-control px-3 py-2 text-ink-2 hover:bg-surface-muted hover:text-ink">
                  {n.label}
                </a>
              ))}
              <Link href="/login" className="block rounded-control px-3 py-2 text-ink-2 hover:bg-surface-muted hover:text-ink sm:hidden">
                Sign in
              </Link>
            </nav>
          </details>
        </div>
      </div>
    </header>
  );
}

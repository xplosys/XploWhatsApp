"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";

/*
 * Appearance menu: a light / dark / system mode, plus a choice of dark theme.
 * Both are saved in this browser (localStorage) and applied to <html> as
 * data-theme="light|dark" and data-palette="<theme>". The colors for each
 * dark theme live in globals.css under [data-theme="dark"][data-palette=...].
 */

const MODE_KEY = "xp-theme";
const PALETTE_KEY = "xp-dark-theme";

type Mode = "light" | "dark" | "system";

export const DARK_THEMES = [
  { id: "violet", label: "Violet", base: "#3b1d8f", glow: "#7d5fd6" },
  { id: "indigo", label: "Indigo", base: "#26309a", glow: "#5468e0" },
  { id: "orchid", label: "Orchid", base: "#741c84", glow: "#b65cc4" },
  { id: "ocean", label: "Ocean", base: "#0f5468", glow: "#3aa9b9" },
  { id: "ember", label: "Ember", base: "#861c38", glow: "#cf5a72" },
  { id: "emerald", label: "Emerald", base: "#0e5a3f", glow: "#41b27f" },
] as const;

type Palette = (typeof DARK_THEMES)[number]["id"];
const DEFAULT_PALETTE: Palette = "indigo";

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* storage unavailable: the choice still applies for this visit */
  }
}

function savedPalette(): Palette {
  const p = read(PALETTE_KEY);
  return DARK_THEMES.some((t) => t.id === p) ? (p as Palette) : DEFAULT_PALETTE;
}

function systemDark() {
  return typeof window !== "undefined" && !!window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
}

function apply(mode: Mode, palette: Palette) {
  const d = document.documentElement;
  d.setAttribute("data-theme", mode === "system" ? (systemDark() ? "dark" : "light") : mode);
  d.setAttribute("data-palette", palette);
  // The mode and palette are read back from these, so every open menu stays in step.
  d.setAttribute("data-theme-mode", mode);
}

function snapshot(): string {
  const d = document.documentElement;
  return `${d.getAttribute("data-theme-mode") ?? "system"}|${d.getAttribute("data-palette") ?? DEFAULT_PALETTE}|${d.getAttribute("data-theme") ?? "light"}`;
}

function subscribe(cb: () => void) {
  const obs = new MutationObserver(cb);
  obs.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme", "data-palette", "data-theme-mode"],
  });
  return () => obs.disconnect();
}

function useAppearance() {
  const snap = useSyncExternalStore(subscribe, snapshot, () => `system|${DEFAULT_PALETTE}|light`);
  const [mode, palette, resolved] = snap.split("|") as [Mode, Palette, "light" | "dark"];

  // In system mode, follow the operating system when it switches.
  useEffect(() => {
    if (mode !== "system" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => apply("system", savedPalette());
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, [mode]);

  return {
    mode,
    palette,
    resolved,
    setMode(next: Mode) {
      write(MODE_KEY, next);
      apply(next, palette);
    },
    setPalette(next: Palette) {
      // Picking a dark theme turns dark mode on.
      write(PALETTE_KEY, next);
      write(MODE_KEY, "dark");
      apply("dark", next);
    },
  };
}

const MODES: { value: Mode; label: string; icon: React.ReactNode }[] = [
  {
    value: "light",
    label: "Light",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
      </svg>
    ),
  },
  {
    value: "dark",
    label: "Dark",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
        <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
      </svg>
    ),
  },
  {
    value: "system",
    label: "System",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
        <rect x="3" y="4" width="18" height="12" rx="2" />
        <path d="M8 20h8M12 16v4" />
      </svg>
    ),
  },
];

/**
 * The header's Appearance button. `align` says which edge of the button the
 * menu lines up with; "auto" uses the right edge on phones and the left edge
 * from the md breakpoint up (where the button sits in the sidebar).
 */
export function ThemeToggle({ className = "", align = "auto" }: { className?: string; align?: "left" | "right" | "auto" }) {
  const { mode, palette, setMode, setPalette } = useAppearance();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (root.current && !root.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const position = align === "left" ? "left-0" : align === "right" ? "right-0" : "right-0 md:right-auto md:left-0";

  return (
    <div ref={root} className={`relative ${className}`}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-label="Appearance"
        title="Appearance"
        className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-surface text-ink-2 shadow-[inset_0_0_0_1.5px_var(--xp-line)] hover:text-brand"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          <path d="M12 22a10 10 0 1 1 10-10c0 2.8-2.2 4-4 4h-2.2a1.8 1.8 0 0 0-1.3 3.1A1.8 1.8 0 0 1 12 22z" />
          <circle cx="7.5" cy="10.5" r="1" fill="currentColor" />
          <circle cx="10.5" cy="6.5" r="1" fill="currentColor" />
          <circle cx="15.5" cy="6.5" r="1" fill="currentColor" />
          <circle cx="17.5" cy="10.5" r="1" fill="currentColor" />
        </svg>
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Appearance"
          className={`absolute top-12 z-50 w-[min(19rem,calc(100vw-2rem))] rounded-card border border-line bg-surface p-4 text-ink shadow-card ${position}`}
        >
          <p className="mb-2 text-xs font-bold tracking-wider text-muted uppercase">Mode</p>
          <div role="radiogroup" aria-label="Mode" className="grid grid-cols-3 gap-1 rounded-control bg-surface-muted p-1">
            {MODES.map((m) => (
              <button
                key={m.value}
                type="button"
                role="radio"
                aria-checked={mode === m.value}
                onClick={() => setMode(m.value)}
                className={`inline-flex items-center justify-center gap-1.5 rounded-[9px] px-2 py-1.5 text-sm font-semibold ${
                  mode === m.value ? "bg-surface text-ink shadow-card dark:bg-white dark:text-[#0b1220]" : "text-muted hover:text-ink"
                }`}
              >
                {m.icon}
                {m.label}
              </button>
            ))}
          </div>

          <p className="mt-4 mb-2 text-xs font-bold tracking-wider text-muted uppercase">Dark theme</p>
          <div role="radiogroup" aria-label="Dark theme" className="grid grid-cols-2 gap-2">
            {DARK_THEMES.map((t) => {
              const selected = palette === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => setPalette(t.id)}
                  style={{
                    backgroundImage: `linear-gradient(105deg, #1b1a24 0%, #1b1a24 30%, ${t.glow} 52%, ${t.base} 64%, ${t.base} 100%)`,
                  }}
                  className={`relative flex h-12 items-center rounded-control px-3 text-left text-sm font-bold text-white transition-transform hover:-translate-y-0.5 ${
                    selected ? "ring-2 ring-ink/70 ring-offset-2 ring-offset-surface" : ""
                  }`}
                >
                  {t.label}
                  {selected && (
                    <svg className="absolute top-2 right-2" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden>
                      <path d="M5 12.5l4.5 4.5L19 7.5" />
                    </svg>
                  )}
                </button>
              );
            })}
          </div>

          <p className="mt-3 text-xs leading-relaxed text-muted">
            Picking a theme turns dark mode on.
            <br />
            Saved in this browser.
          </p>
        </div>
      )}
    </div>
  );
}

/** Runs before paint so the saved or system theme applies without a flash. */
export const themeInitScript = `(function(){var d=document.documentElement,m,p,t;try{m=localStorage.getItem("${MODE_KEY}");p=localStorage.getItem("${PALETTE_KEY}")}catch(e){}if(m!=="dark"&&m!=="light")m="system";t=m==="system"?(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"):m;if(!/^(${DARK_THEMES.map((t) => t.id).join("|")})$/.test(p||""))p="${DEFAULT_PALETTE}";d.setAttribute("data-theme",t);d.setAttribute("data-palette",p);d.setAttribute("data-theme-mode",m)})()`;

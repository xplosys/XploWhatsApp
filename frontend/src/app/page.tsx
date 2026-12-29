import type { Metadata } from "next";
import Link from "next/link";

import { LEGAL } from "@/app/(legal)/legal";
import { SignedInRedirect } from "@/components/landing/SignedInRedirect";
import { SiteHeader } from "@/components/landing/SiteHeader";
import { Logo } from "@/components/Logo";

export const metadata: Metadata = {
  title: { absolute: "XploChat · AI assistants for WhatsApp, by XploSys" },
  description:
    "XploChat answers your customers on WhatsApp from your own documents, books appointments, captures leads and hands over to your team when a person is needed.",
};

// Public home page. Signed-in users are sent to their dashboard (SignedInRedirect).

const HIGHLIGHTS = [
  {
    title: "Official WhatsApp Cloud API",
    body: "Connect a new number, or keep your WhatsApp Business app number and reply from both.",
  },
  {
    title: "Built for India and the world",
    body: "Replies in English or Hindi, INR billing with GST invoices, or USD, GBP and EUR for everyone else.",
  },
  {
    title: "Your business, connected",
    body: "Knowledge base, shared inbox, leads, contacts and appointments in one place.",
  },
  {
    title: "Secure by design",
    body: "Tenant isolation in the database, two-factor sign-in, audit trails and least-privilege access.",
  },
];

const FEATURES = [
  {
    title: "AI assistant on WhatsApp",
    body: "Replies in seconds, day and night, in the customer's language. Choose Google Gemini, OpenAI or Groq, with fallback models if one is busy. Every reply is checked against your content before it is sent.",
  },
  {
    title: "Answers from your own documents",
    body: "Upload PDFs, Word and Excel files, or add web pages, FAQs and price lists. Files are scanned, indexed and searched for every question, and the assistant shows which sources it used.",
  },
  {
    title: "Shared team inbox",
    body: "Open, Mine, Unassigned, Needs a person and Waiting for reply tabs. Take over from the AI in one click and hand back when you are done, with notes and an AI summary of the chat.",
  },
  {
    title: "Leads and contacts",
    body: "The assistant creates a lead for each new phone number or email it collects. Tag contacts, track lead status and see the questions it could not answer.",
  },
  {
    title: "Appointment booking",
    body: "Customers book, move and cancel appointments in the chat. The assistant only offers free times from your calendar, confirms before booking and sends reminders.",
  },
  {
    title: "Analytics",
    body: "Conversations, AI replies, handovers, first-reply times and when customers write, for the last 7, 30 or 90 days.",
  },
];

const SOLUTIONS = [
  {
    title: "Customer support",
    body: "Answer the same questions about prices, timings, policies and order status instantly, and pass the hard ones to a person with the context already written up.",
  },
  {
    title: "Sales and lead capture",
    body: "Reply to every enquiry while it is warm, collect name, phone and email, and give your team a clean list of leads to follow up.",
  },
  {
    title: "Bookings and reminders",
    body: "Let customers pick a time on WhatsApp, get a confirmation with a reference, and a reminder before they arrive.",
  },
];

const INDUSTRIES = [
  { title: "Clinics and hospitals", body: "Doctor appointments, timings and patient questions." },
  { title: "Education and coaching", body: "Course details, fees, batches and admissions enquiries." },
  { title: "Retail and e-commerce", body: "Product questions, prices, stock and store hours." },
  { title: "Real estate", body: "Property enquiries, site visits and lead qualification." },
  { title: "Salons and wellness", body: "Services, prices and appointment slots." },
  { title: "Professional services", body: "Consultations, documents checklists and follow-ups." },
];

const SECURITY = [
  "Every business's data is isolated by row-level security in PostgreSQL, enforced for every query.",
  "Two-factor sign-in with authenticator apps; owners can make it mandatory for the whole team.",
  "Owner, Admin, Supervisor and Agent roles, with an audit log of who changed what.",
  "AI keys and WhatsApp tokens are encrypted at rest; only the last four characters are ever shown.",
  "DPDP and GDPR tools: export your data, erase a contact, or delete the business.",
  "Messages are kept for 30 days, then removed automatically.",
];

const STEPS = [
  { title: "Create your business", body: "Sign up with your email. Your 14-day free trial starts straight away." },
  { title: "Connect WhatsApp", body: "Sign in with Meta to link your WhatsApp Business number." },
  { title: "Teach the assistant", body: "Upload your documents, set the tone and try it in the preview chat." },
  { title: "Go live", body: "Turn on automatic replies and invite your team to the inbox." },
];

function Section({
  id,
  eyebrow,
  title,
  intro,
  children,
  muted = false,
}: {
  id: string;
  eyebrow: string;
  title: string;
  intro?: string;
  children: React.ReactNode;
  muted?: boolean;
}) {
  return (
    <section id={id} className={`scroll-mt-[72px] border-t border-line ${muted ? "bg-surface-muted" : ""}`}>
      <div className="mx-auto max-w-6xl px-5 py-20">
        <p className="text-sm font-semibold text-brand">{eyebrow}</p>
        <h2 className="mt-2 max-w-3xl text-3xl text-ink sm:text-4xl">{title}</h2>
        {intro && <p className="mt-4 max-w-2xl text-lg leading-relaxed text-ink-2">{intro}</p>}
        <div className="mt-10">{children}</div>
      </div>
    </section>
  );
}

function Card({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-card border border-line bg-surface p-6">
      <h3 className="text-base font-semibold text-ink">{title}</h3>
      <p className="mt-2 text-[15px] leading-relaxed text-muted">{body}</p>
    </div>
  );
}

export default function Home() {
  return (
    <div className="min-h-screen bg-canvas text-ink">
      <SignedInRedirect />
      <SiteHeader />

      <main>
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-5 pt-20 pb-20 sm:pt-24">
          <p className="text-sm font-semibold text-brand">XploChat by XploSys</p>
          <h1 className="mt-4 max-w-4xl text-4xl leading-[1.08] text-ink sm:text-5xl lg:text-[3.25rem]">
            AI assistants that answer your customers on WhatsApp, day and night.
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-relaxed text-ink-2">
            Connect your WhatsApp Business number, give the assistant your business documents, then let it answer
            questions, book appointments and capture leads, with your team stepping in whenever a person is needed.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link
              href="/register"
              className="inline-flex items-center rounded-full bg-ink px-6 py-3.5 text-[15px] font-semibold text-canvas hover:opacity-90"
            >
              Create your business
            </Link>
            <a
              href="#features"
              className="inline-flex items-center rounded-full px-6 py-3.5 text-[15px] font-semibold text-ink shadow-[inset_0_0_0_1.5px_var(--xp-line)] hover:shadow-[inset_0_0_0_1.5px_var(--xp-ring)]"
            >
              See features
            </a>
          </div>
          <p className="mt-8 text-sm text-muted">
            Early access: XploChat is in active development. New features are released phase by phase.
          </p>
        </section>

        {/* Four highlights */}
        <section aria-label="Highlights" className="border-t border-line bg-surface-muted">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 py-16 sm:grid-cols-2 lg:grid-cols-4 lg:gap-8">
            {HIGHLIGHTS.map((h) => (
              <div key={h.title}>
                <h2 className="text-base font-semibold tracking-normal text-ink">{h.title}</h2>
                <p className="mt-3 text-[15px] leading-relaxed text-ink-2">{h.body}</p>
              </div>
            ))}
          </div>
        </section>

        <Section
          id="features"
          eyebrow="Features"
          title="Everything your team needs to run WhatsApp with AI."
          intro="One place for the assistant, your documents, your team's inbox and your customers."
        >
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <Card key={f.title} {...f} />
            ))}
          </div>
        </Section>

        <Section id="solutions" eyebrow="Solutions" title="Put WhatsApp to work across your business." muted>
          <div className="grid gap-5 lg:grid-cols-3">
            {SOLUTIONS.map((s) => (
              <Card key={s.title} {...s} />
            ))}
          </div>
        </Section>

        <Section
          id="industries"
          eyebrow="Industries"
          title="Made for businesses that talk to customers every day."
        >
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {INDUSTRIES.map((i) => (
              <Card key={i.title} {...i} />
            ))}
          </div>
        </Section>

        <Section
          id="pricing"
          eyebrow="Pricing"
          title="Start free, then pick the plan that fits."
          intro="Every new business starts with a 14-day free trial."
          muted
        >
          <div className="grid gap-5 lg:grid-cols-2">
            <div className="rounded-card border border-line bg-surface p-7">
              <h3 className="text-lg font-semibold text-ink">Free trial</h3>
              <p className="mt-1 text-sm text-muted">14 days, core features</p>
              <ul className="mt-5 space-y-2 text-[15px] text-ink-2">
                <li>1 WhatsApp number</li>
                <li>Up to 3 team members</li>
                <li>500 AI replies</li>
                <li>20 knowledge documents</li>
                <li>Shared inbox and lead capture</li>
              </ul>
              <Link
                href="/register"
                className="mt-7 inline-flex items-center rounded-full bg-ink px-5 py-3 text-sm font-semibold text-canvas hover:opacity-90"
              >
                Start your free trial
              </Link>
            </div>
            <div className="rounded-card border border-line bg-surface p-7">
              <h3 className="text-lg font-semibold text-ink">Paid plans</h3>
              <p className="mt-1 text-sm text-muted">Monthly or yearly</p>
              <ul className="mt-5 space-y-2 text-[15px] text-ink-2">
                <li>More numbers, team members, documents and AI replies</li>
                <li>Extra seats can be added at any time</li>
                <li>India: pay in INR with Razorpay and get GST tax invoices</li>
                <li>Everyone else: pay in USD, GBP or EUR with Stripe</li>
                <li>Upgrade, downgrade or cancel from the Billing page</li>
              </ul>
              <p className="mt-7 text-sm text-muted">
                Current prices are shown on the Billing page after you sign up, or{" "}
                <a href={`mailto:${LEGAL.email}`} className="font-semibold text-brand hover:underline">
                  ask us
                </a>
                .
              </p>
            </div>
          </div>
        </Section>

        <Section
          id="healthcare"
          eyebrow="Healthcare"
          title="Patients book doctor appointments on WhatsApp."
          intro="Add your doctors and services with their weekly hours, holidays and leave. The assistant does the rest."
        >
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            <Card title="Only real free times" body="The assistant offers slots from your calendar and never invents a time. Two patients can't take the last place." />
            <Card title="Confirms before booking" body="It repeats the doctor, date and time, waits for a yes, then sends a confirmation with a reference." />
            <Card title="Move or cancel in the chat" body="Patients reschedule or cancel their own appointments, and are told if they already have one booked." />
            <Card title="Reminders" body="An automatic WhatsApp reminder a few hours before. Staff see every appointment on a calendar." />
          </div>
        </Section>

        <Section id="security" eyebrow="Security" title="Secure by design, from the database up." muted>
          <ul className="grid gap-x-10 gap-y-4 text-[15px] leading-relaxed text-ink-2 md:grid-cols-2">
            {SECURITY.map((s) => (
              <li key={s} className="flex gap-3">
                <svg className="mt-1 shrink-0 text-brand" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden>
                  <path d="M5 12.5l4.5 4.5L19 7.5" />
                </svg>
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </Section>

        <Section
          id="docs"
          eyebrow="Docs"
          title="Live in four steps."
          intro="No code needed. Set it up yourself from the dashboard."
        >
          <ol className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s, i) => (
              <li key={s.title} className="rounded-card border border-line bg-surface p-6">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-brand-soft text-sm font-bold text-brand-ink">
                  {i + 1}
                </span>
                <h3 className="mt-4 text-base font-semibold text-ink">{s.title}</h3>
                <p className="mt-2 text-[15px] leading-relaxed text-muted">{s.body}</p>
              </li>
            ))}
          </ol>
          <p className="mt-8 text-sm text-muted">
            Policies:{" "}
            <Link href="/privacy" className="font-semibold text-brand hover:underline">
              Privacy policy
            </Link>
            {" · "}
            <Link href="/terms" className="font-semibold text-brand hover:underline">
              Terms of service
            </Link>
            {" · "}
            <Link href="/data-deletion" className="font-semibold text-brand hover:underline">
              Data deletion
            </Link>
          </p>
        </Section>

        <Section id="contact" eyebrow="Contact" title="Talk to us." muted>
          <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-xl text-[15px] leading-relaxed text-ink-2">
              <p>
                Questions about plans, a demo for your team, or help connecting your number? Write to{" "}
                <a href={`mailto:${LEGAL.email}`} className="font-semibold text-brand hover:underline">
                  {LEGAL.email}
                </a>
                .
              </p>
              <p className="mt-3 text-muted">{LEGAL.operator}, Ranchi, Jharkhand, India</p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/register"
                className="inline-flex items-center rounded-full bg-ink px-6 py-3.5 text-[15px] font-semibold text-canvas hover:opacity-90"
              >
                Create your business
              </Link>
              <a
                href={`mailto:${LEGAL.email}`}
                className="inline-flex items-center rounded-full px-6 py-3.5 text-[15px] font-semibold text-ink shadow-[inset_0_0_0_1.5px_var(--xp-line)] hover:shadow-[inset_0_0_0_1.5px_var(--xp-ring)]"
              >
                Email us
              </a>
            </div>
          </div>
        </Section>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-10 text-sm text-muted md:flex-row md:items-center md:justify-between">
          <div className="flex flex-col gap-2">
            <Logo tagline />
            <p>Exploring simple and ideal solutions.</p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-5 gap-y-2">
            <Link href="/privacy" className="hover:text-ink">Privacy policy</Link>
            <Link href="/terms" className="hover:text-ink">Terms of service</Link>
            <Link href="/data-deletion" className="hover:text-ink">Data deletion</Link>
            <Link href="/login" className="hover:text-ink">Sign in</Link>
          </nav>
          <p>© {new Date().getFullYear()} {LEGAL.operator}</p>
        </div>
      </footer>
    </div>
  );
}

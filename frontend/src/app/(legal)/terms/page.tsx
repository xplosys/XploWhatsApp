import type { Metadata } from "next";

import { LEGAL } from "../legal";

export const metadata: Metadata = { title: "Terms of service · XploChat" };

export default function TermsPage() {
  return (
    <>
      <h1>Terms of service</h1>
      <p className="text-muted">Last updated {LEGAL.updated}</p>
      <p>
        These terms apply to businesses that use XploChat ({LEGAL.site}),
        provided by {LEGAL.operator}. By creating an account you agree to them
        on behalf of your business.
      </p>

      <h2>The service</h2>
      <p>
        XploChat connects your WhatsApp Business number to an inbox and an AI
        assistant that answers your customers using information you provide.
        Messaging charges from Meta are billed to your business by Meta
        directly.
      </p>

      <h2>Your responsibilities</h2>
      <ul>
        <li>
          Follow the WhatsApp Business Messaging Policy, WhatsApp Commerce
          Policy and Meta&apos;s terms.
        </li>
        <li>
          Only message people who have agreed to hear from you, and honour
          opt-outs.
        </li>
        <li>
          No spam, unlawful, misleading or harmful content, and no use of the
          assistant as a general-purpose chatbot.
        </li>
        <li>
          Keep the information you give the assistant accurate. You are
          responsible for replies sent to your customers.
        </li>
        <li>
          Keep your sign-in details secure and tell us about any unauthorised
          use.
        </li>
      </ul>

      <h2>Customer data</h2>
      <p>
        You control your customers&apos; data. We process it for you as
        described in our <a href="/privacy">privacy policy</a>.
      </p>

      <h2>Plans and payment</h2>
      <p>
        Fees, trials and limits are shown on the Billing page. You can cancel
        your subscription at any time; it stays active until the end of the
        period you paid for. Fees already paid are not refunded.
      </p>

      <h2>Availability and liability</h2>
      <p>
        We work to keep XploChat available and secure but cannot promise it will
        be uninterrupted, and AI replies can be wrong. To the extent the law
        allows, our liability is limited to the fees you paid in the three
        months before the claim.
      </p>

      <h2>Ending the service</h2>
      <p>
        You can disconnect WhatsApp or delete your business at any time. We may
        suspend accounts that break these terms or Meta&apos;s policies.
      </p>

      <h2>Contact</h2>
      <p>
        {LEGAL.operator}, {LEGAL.address}. Email: {LEGAL.email}. These terms are
        governed by the laws of India, and the courts of Ranchi, Jharkhand have
        jurisdiction.
      </p>
    </>
  );
}

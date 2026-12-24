import type { Metadata } from "next";

import { LEGAL } from "../legal";

export const metadata: Metadata = { title: "Privacy policy · XploChat" };

export default function PrivacyPage() {
  return (
    <>
      <h1>Privacy policy</h1>
      <p className="text-muted">Last updated {LEGAL.updated}</p>

      <p>
        XploChat ({LEGAL.site}) is a WhatsApp customer-service inbox and AI
        assistant for businesses, operated by {LEGAL.operator}, {LEGAL.address}{" "}
        (&quot;XploSys&quot;, &quot;we&quot;). This policy explains what we
        collect, why, who we share it with, how long we keep it and how to ask
        for it to be deleted.
      </p>

      <h2>Who this covers</h2>
      <ul>
        <li>
          <strong>Businesses</strong> that sign up for XploChat, and their
          staff.
        </li>
        <li>
          <strong>Customers</strong> who message a business on WhatsApp when
          that business uses XploChat. For their data, the business is
          responsible for deciding how it is used, and XploSys processes it on
          the business&apos;s behalf.
        </li>
      </ul>

      <h2>What we collect</h2>
      <ul>
        <li>
          <strong>Account data:</strong> business name, staff names, email
          addresses, hashed passwords, two-factor settings, roles and sign-in
          records.
        </li>
        <li>
          <strong>WhatsApp data:</strong> the business&apos;s WhatsApp Business
          Account and phone number details, message templates, and an access
          token from Meta (stored encrypted).
        </li>
        <li>
          <strong>Conversations:</strong> messages customers send to the
          business and replies sent by its staff or its AI assistant,
          customers&apos; WhatsApp profile names and numbers, delivery statuses,
          internal notes, contact tags, appointment requests and leads. If the
          business keeps using the WhatsApp Business app on the same number, the
          contacts and chat history it chooses to share, and replies it types in
          the app, are also stored.
        </li>
        <li>
          <strong>Business knowledge:</strong> documents, FAQs and business
          details the business uploads so its assistant can answer.
        </li>
        <li>
          <strong>Billing data:</strong> plan, invoices and payment status. Card
          and bank details are handled by the payment provider, not stored by
          us.
        </li>
        <li>
          <strong>Technical data:</strong> IP addresses, browser type and error
          logs, used for security and to fix problems.
        </li>
      </ul>

      <h2>How we use it</h2>
      <ul>
        <li>
          To show the business its WhatsApp conversations and let its staff
          reply.
        </li>
        <li>
          To write automatic replies with the AI assistant, using only the
          conversation and information the business provided.
        </li>
        <li>
          To keep accounts secure, bill for the service, and send account
          emails.
        </li>
      </ul>
      <p>
        We do not sell personal data and do not use it for advertising. We do
        not use conversations to train AI models ourselves. [TO CONFIRM: whether
        the Gemini and Groq accounts are paid plans. On a free plan a provider
        may use submitted data to improve its services, and this sentence must
        then say so.]
      </p>

      <h2>Who we share it with</h2>
      <ul>
        <li>
          <strong>Meta (WhatsApp):</strong> to receive and send WhatsApp
          messages through the WhatsApp Business Platform.
        </li>
        <li>
          <strong>AI providers</strong> (currently Google Gemini and Groq): the
          customer&apos;s message, recent conversation history and relevant
          passages from the business&apos;s own documents, only to write a
          reply.
        </li>
        <li>
          <strong>Service providers</strong> that host and run XploChat on our
          behalf: our hosting provider (Hostinger, with servers in India), our
          email provider, and the payment gateway that processes subscription
          payments.
        </li>
        <li>Authorities, where the law requires it.</li>
      </ul>

      <h2>How long we keep it</h2>
      <ul>
        <li>
          A business can have its messages deleted automatically after a period
          it chooses, from 30 days to 10 years. [TO CONFIRM: XploChat currently
          keeps messages until the business sets a period or deletes them; a
          30-day default needs a code change first]
        </li>
        <li>Raw WhatsApp webhook records are deleted after 30 days.</li>
        <li>
          When a business is deleted, its data is removed after 30 days, except
          invoices, payment records and the audit log, which we keep as the law
          requires.
        </li>
      </ul>

      <h2>Security</h2>
      <p>
        Data is encrypted in transit. Access tokens and API keys are encrypted
        at rest. Each business&apos;s data is kept separate at the database
        level, staff accounts can use two-factor sign-in, and important actions
        are recorded in an audit log.
      </p>

      <h2>Your choices and rights</h2>
      <ul>
        <li>
          Customers can send <strong>STOP</strong> to a business to stop further
          messages, and the assistant stops replying.
        </li>
        <li>
          You can ask to access, correct or delete your data. Customers should
          first contact the business they messaged. You can also write to{" "}
          {LEGAL.email}, and we will pass the request to the business or act on
          it ourselves.
        </li>
        <li>
          See <a href="/data-deletion">data deletion instructions</a> for the
          steps.
        </li>
      </ul>

      <h2>Contact and grievances</h2>
      <p>
        Privacy questions: {LEGAL.email}. Grievance officer under India&apos;s
        Digital Personal Data Protection Act, 2023: {LEGAL.grievanceOfficer}.
      </p>

      <h2>Changes</h2>
      <p>
        We will update the date above when this policy changes, and tell
        businesses by email about material changes.
      </p>
    </>
  );
}

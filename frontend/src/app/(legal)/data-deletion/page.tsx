import type { Metadata } from "next";

import { LEGAL } from "../legal";

export const metadata: Metadata = { title: "Data deletion · XploChat" };

export default function DataDeletionPage() {
  return (
    <>
      <h1>Data deletion instructions</h1>
      <p className="text-muted">Last updated {LEGAL.updated}</p>

      <h2>If you are a business using XploChat</h2>
      <ul>
        <li>
          To export everything first: Settings → Privacy &amp; security →{" "}
          <strong>Export your data</strong>.
        </li>
        <li>
          To delete your business and all its data: Settings → Privacy &amp;
          security → <strong>Delete this business</strong>. Data is removed
          after 30 days. Tax invoices, payment records and the audit log are
          kept as the law requires.
        </li>
        <li>
          To stop XploChat receiving your WhatsApp messages: WhatsApp →
          Disconnect.
        </li>
      </ul>

      <h2>If you messaged a business that uses XploChat</h2>
      <ul>
        <li>
          Ask the business to forget you. Its owner or admin opens Contacts →
          your contact → <strong>Erase</strong>, which deletes your contact
          details, conversations, messages, notes and leads at once.
        </li>
        <li>
          Or email {LEGAL.email} with the WhatsApp number you used and the
          business you messaged. We pass the request to the business and confirm
          when it is done.
        </li>
        <li>
          Send <strong>STOP</strong> to the business on WhatsApp to receive no
          further messages.
        </li>
      </ul>
    </>
  );
}

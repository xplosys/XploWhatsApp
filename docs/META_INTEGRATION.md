# Meta WhatsApp integration: requirements and approval dependencies

**Last checked against Meta documentation:** 2026-11-12 (re-checked at the start of Phase 2). Meta changes this area often. Every value below that comes from Meta (API version, Embedded Signup version, permission names, webhook fields) is configurable and should be re-checked before each release.

Primary sources:
- Embedded Signup overview and implementation: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/implementation/
- Embedded Signup versions: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/versions/
- Onboarding customers as a Tech Provider: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-customers-as-a-tech-provider
- WhatsApp Business Platform changelog: https://developers.facebook.com/documentation/business-messaging/whatsapp/changelog/

---

## 1. Current state of the platform (as of November 2026)

| Item | Current state | What we do |
|---|---|---|
| Graph API version | `v25.0` is current | `META_GRAPH_API_VERSION`, default `v25.0` |
| Embedded Signup | v2 and v3 deprecated 15 Oct 2026 (served as v4). v5 introduced 20 Oct 2026 and turns WhatsApp Business app onboarding (coexistence) on by default | `META_EMBEDDED_SIGNUP_VERSION`, default `v4`. Setting `v5` passes `extras.version` and is needed to connect a WhatsApp Business app number. Coexistence numbers are detected through Graph (`is_on_biz_app`), never re-registered, and their contacts and chat history are requested once (see section 7) |
| ESU v4 configuration | Products (Cloud API, Marketing Messages, Click-to-WhatsApp Ads, Conversions API) are selected in the Facebook Login for Business configuration. `extras` is `{ setup: {} }` | Products chosen in Meta App Dashboard; frontend passes only `config_id` |
| ESU completion | Users may finish with a verified number, an unverified number, or no number | Onboarding must handle a missing `phone_number_id` and let the tenant add a number later |
| Exchangeable code | Returned in `authResponse.code`, roughly 30 second lifetime | Frontend posts it to the backend immediately; backend exchanges at once |
| Pricing | Per-message pricing since 1 July 2025 (marketing, utility, authentication, service) | Versioned rate table, no hard-coded prices |
| Business-scoped user IDs | Webhooks carry `user_id` (BSUID) and may omit the phone number for users with a username. Sends can target `recipient` (BSUID) instead of `to`. Authentication templates still need a phone (error 131062) | Contacts keyed on BSUID or phone; replies use whichever is known; `user_changed_user_id` handled |
| AI chatbot policy | From 15 Jan 2026, general-purpose AI chatbots (where the AI is the product) are prohibited on the Business API. Business-specific assistants are allowed | Assistants are scoped to the tenant's business; see ARCHITECTURE.md §1.4 |

---

## 2. What Xplosys must set up with Meta (owner: Xplosys, not code)

These run in parallel with development and are the main schedule risk. Start them during Phase 1.

1. **Meta Business Portfolio** (business.facebook.com) for Xplosys, with admins who use 2FA.
2. **Business verification** of Xplosys in Security Center (legal name, address, registration documents, domain or phone verification). Required before advanced access and Tech Provider status.
3. **Meta Developer account** and a **Developer App of type Business**, owned by the Xplosys portfolio. Add the **WhatsApp** product.
4. **App basics:** app icon, privacy policy URL, terms of service URL, data deletion instructions or callback URL, category, contact email. These pages must be live on xplowhatsapp.com.
5. **Domains:** add `app.xplowhatsapp.com` (and the dev domain) to **Allowed Domains** for the JS SDK and to **Valid OAuth Redirect URIs**. HTTPS is mandatory, otherwise Embedded Signup does not return session data.
6. **Facebook Login for Business configuration** for WhatsApp Embedded Signup, which gives the `config_id`. Select products in the configuration (v4 behaviour).
7. **Webhooks:** callback `https://api.xplowhatsapp.com/api/v1/webhooks/whatsapp`, verify token from our env, subscribe to WhatsApp Business Account fields including `messages`, `account_update`, `message_template_status_update`, `phone_number_quality_update`, and review the list for others we need (for example `account_review_update`, `business_capability_update`, `template_category_update`).
8. **Tech Provider onboarding** (WhatsApp → become a Tech Provider in the App Dashboard). This includes:
   - **App Review** for `whatsapp_business_management` and `whatsapp_business_messaging` with **Advanced Access**. Meta needs a screencast of a real business connecting through Embedded Signup and a message being sent and received, so a working Phase 2 build is needed first.
   - **Access verification** for Tech Providers, if Meta still requires it at that time.
   - Any further permission (for example `business_management`) only if a feature truly needs it. We will not request permissions we do not use.
9. **System user** in the Xplosys portfolio for platform-level operations (template sync for our own test WABA, debugging). Customer tokens come from Embedded Signup, not from this system user.

## 3. Before and after approval

| Capability | Before App Review / Tech Provider approval | After approval |
|---|---|---|
| Cloud API send/receive | Yes, with Meta's **test WABA and test number** and up to a handful of registered recipient numbers | Yes, for onboarded customers |
| Webhooks | Yes, for our own WABA | Yes, for every customer WABA we subscribe to |
| Embedded Signup | Only for people with a role on the app (admins, developers, testers) | Any business |
| Production customers | No | Yes |

So Phase 2 is fully buildable and testable before approval. Going live with outside businesses depends on approval.

## 4. Server-side sequence after Embedded Signup (Tech Provider)

All calls are server to server. Version shown as `{v}` = `META_GRAPH_API_VERSION`.

1. **Exchange the code:** `GET https://graph.facebook.com/{v}/oauth/access_token?client_id={APP_ID}&client_secret={APP_SECRET}&code={CODE}`. Returns a business integration system user access token for the customer.
2. **Validate:** check token and granted scopes (`GET /debug_token`), confirm the WABA ID and phone number ID from the browser event are actually accessible with this token (`GET /{waba_id}`, `GET /{waba_id}/phone_numbers`). Never trust the browser's IDs alone.
3. **Subscribe our app to the WABA:** `POST /{v}/{waba_id}/subscribed_apps` with the business token.
4. **Register the number for Cloud API:** `POST /{v}/{phone_number_id}/register` with `{"messaging_product": "whatsapp", "pin": "<6 digits>"}`. We generate the PIN, store it encrypted, and show the owner how to see it (it becomes the number's two-step verification PIN).
5. **Persist** account, number, encrypted token, audit log entry. Mark health `connected`.
6. **Customer adds a payment method** in WhatsApp Manager (not an API call). Our UI shows this as a required step with a link, and the account health check reports it if messaging fails for billing reasons.
7. Reconcile with the `account_update` webhook that Meta sends on completion.

Tech Providers do not share a credit line. That is a Solution Partner step and is not part of our launch model.

## 5. Ongoing operations

- **Health checks** (Celery beat, daily and on demand): token still valid (`debug_token`), WABA still shared, number status, quality rating and messaging limit, payment method issues surfaced through errors.
- **Reconnect flow:** if a token is revoked or access is removed, mark the account `needs_reconnect`, pause automatic replies, notify the owner, and offer Embedded Signup again for the same WABA.
- **Disconnect:** `DELETE /whatsapp/accounts/{id}` unsubscribes the app from the WABA (`DELETE /{waba_id}/subscribed_apps`), revokes local credentials, keeps history per retention settings.
- **Templates:** sync from `GET /{waba_id}/message_templates`, track status changes through `message_template_status_update`, create/edit from the dashboard in Phase 5/6.
- **Webhook signature:** `X-Hub-Signature-256: sha256=<hex>` over the raw body using the app secret.

## 6. Policy constraints we enforce in code

- Customer-service window: free-form messages only within 24 hours of the customer's last message. Outside it, approved templates only.
- Opt-in for business-initiated (especially marketing) messages, and honour opt-out.
- Template category rules (marketing, utility, authentication) and Meta's recategorisation.
- Quality rating and messaging limits per number.
- Business-scoped AI only (no general-purpose assistant behaviour), with a path to a human.
- No unofficial APIs, WhatsApp Web automation or scraping.

## 7. Configure XploChat for a Meta app

Set these in `.env` (all are read at start-up; nothing is hard-coded):

| Variable | Where it comes from |
|---|---|
| `META_APP_ID`, `META_APP_SECRET` | App Dashboard → App settings → Basic |
| `META_EMBEDDED_SIGNUP_CONFIG_ID` | Facebook Login for Business → Configurations (WhatsApp Embedded Signup) |
| `META_WEBHOOK_VERIFY_TOKEN` | Any long random string; enter the same value in the webhook settings |
| `META_EMBEDDED_SIGNUP_VERSION` | `v4` (default) or `v5` |
| `META_GRAPH_API_VERSION` | `v25.0` (default) |

Then in the App Dashboard:

1. WhatsApp → Configuration → Webhook: callback URL `https://<your API host>/api/v1/webhooks/whatsapp`, the verify token above, and subscribe to `messages`, `account_update`, `message_template_status_update`, `template_category_update`, `phone_number_quality_update`, and, for WhatsApp Business app numbers, `smb_message_echoes`, `history` and `smb_app_state_sync`. Meta needs a public HTTPS URL; for local testing use a tunnel to port 8000.
2. Facebook Login for Business → Settings: add the app's domain to Allowed Domains for the JavaScript SDK and to Valid OAuth Redirect URIs (HTTPS only).
3. Until App Review is approved, only people with a role on the app can complete Embedded Signup, and only Meta's test number and registered recipients work.

The WhatsApp page in the app lists any missing setting instead of offering a Connect button that cannot work.

**Before business verification (development only).** Meta refuses Embedded Signup ("can't onboard customers right now") until the business is verified. To test real messaging before then, connect the app's own test number from WhatsApp → API Setup: add your phone as a recipient there, generate an access token, then run

```bash
docker compose exec api python -m app.cli connect-test-number <owner email> <WhatsApp Business Account ID> <phone number ID>
```

and paste the token when asked. It runs the same token, account and webhook-subscription checks as Embedded Signup, skips registration (test numbers come registered) and is refused outside development. The API Setup token lasts about 24 hours; run the command again with a fresh one when it expires.

Endpoints XploChat calls: `GET /oauth/access_token`, `GET /debug_token`, `GET /{waba_id}`, `GET /{waba_id}/phone_numbers`, `POST|GET|DELETE /{waba_id}/subscribed_apps`, `POST /{phone_number_id}/register`, `POST /{phone_number_id}/messages`, `GET /{waba_id}/message_templates`.

## 7. WhatsApp Business app numbers (coexistence)

A business can keep using the WhatsApp Business app on its number while XploChat answers
through Cloud API. Requirements: Business app 2.24.17 or newer, the number not already in a
business portfolio, Meta Business Suite inbox or on a Facebook Page, and
`META_EMBEDDED_SIGNUP_VERSION=v5`. Source:
https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users

What XploChat does:

- **Detection.** The full-page sign-up returns no session event, so after the code
  exchange the backend reads `is_on_biz_app` on the number. A Business app number is
  marked `is_coexistence` and is never sent to `/register` (that would take the number
  away from the app).
- **One-time import.** Right after connecting, the backend calls
  `POST /{phone_number_id}/smb_app_data` with `sync_type` `smb_app_state_sync` (contacts)
  and then `history` (chats the business agrees to share in the app). Meta allows each
  once, within 24 hours; after that the business has to disconnect and onboard again.
  A refusal is recorded as an information health issue.
- **`history` webhook.** Imported as past messages: no unread counts, no assistant reply,
  and a service window only if the last customer message really is under 24 hours old.
  Error `2593109` means the business declined to share history.
- **`smb_app_state_sync` webhook.** Saved contact names fill in contacts with no name.
  Removals are not applied.
- **`smb_message_echoes` webhook.** A reply typed in the Business app is stored as an
  outbound agent message and the conversation is taken over by a person (assistant off),
  exactly like a takeover in the inbox. The owner hands it back with **Release** in the
  inbox. Messages sent from the app are free; Cloud API messages follow normal pricing.
- Throughput on these numbers is fixed at 20 messages per second. Groups, disappearing and
  view-once messages are not synced by Meta.


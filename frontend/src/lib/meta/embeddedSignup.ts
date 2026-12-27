// Meta WhatsApp Embedded Signup as a full-page redirect.
//
// The browser goes to Meta's sign-up page with one fixed redirect address (this
// site's /whatsapp page). When the business finishes, Meta sends the browser back to
// that address with ?code=…&state=…. The backend exchanges the code with the same
// address. A popup is not used, because Meta binds the code to whichever address the
// popup picked, and that address is not known in advance.
// Docs: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/

import type { SignupConfig } from "@/lib/api/types";

const SIGNUP_PATH = "/whatsapp";
const STORAGE_KEY = "xplo.whatsapp.signup";
const MODE_KEY = "xplo.whatsapp.signup.mode";

/**
 * "cloud": a number for the Cloud API only (new, or already on the Cloud API).
 * "business_app": a number that stays on the WhatsApp Business app on the phone
 * (coexistence). Meta shows a QR code to scan with the app.
 */
export type SignupMode = "cloud" | "business_app";

/** The session event Meta sends when a Business app number finishes onboarding. */
export const BUSINESS_APP_FINISH_EVENT = "FINISH_WHATSAPP_BUSINESS_APP_ONBOARDING";

export type SignupReturn =
  | { kind: "none" }
  | { kind: "finished"; code: string; sessionId: string; mode: SignupMode }
  | { kind: "failed"; message: string };

/** The one address Meta may return to. It must match Valid OAuth Redirect URIs exactly. */
export function signupRedirectUri(): string {
  return `${window.location.origin}${SIGNUP_PATH}`;
}

function extrasFor(version: string, mode: SignupMode): Record<string, unknown> {
  // v4: products come from the Login for Business configuration; extras.setup stays empty.
  // v5 and previews: the version is named explicitly.
  const extras: Record<string, unknown> = version === "v4" ? { setup: {} } : { setup: {}, version };
  // Business app numbers: Meta's coexistence flow, which links the app by QR code.
  if (mode === "business_app") extras.featureType = "whatsapp_business_app_onboarding";
  return extras;
}

/** Sends the browser to Meta's sign-up page. Call it from a click handler. */
export function startEmbeddedSignup(config: SignupConfig, sessionId: string, mode: SignupMode = "cloud"): void {
  if (!config.app_id || !config.config_id) throw new Error("Meta app is not configured.");
  const params = new URLSearchParams({
    client_id: config.app_id,
    redirect_uri: signupRedirectUri(),
    config_id: config.config_id,
    response_type: "code",
    override_default_response_type: "true",
    state: sessionId,
    extras: JSON.stringify(extrasFor(config.embedded_signup_version, mode)),
  });
  sessionStorage.setItem(STORAGE_KEY, sessionId);
  sessionStorage.setItem(MODE_KEY, mode);
  window.location.assign(`https://www.facebook.com/${config.graph_api_version}/dialog/oauth?${params.toString()}`);
}

/**
 * Reads Meta's return from the address bar. It does not change the page or storage:
 * call clearSignupReturn() once the result has been handled.
 */
export function readSignupReturn(): SignupReturn {
  const params = new URLSearchParams(window.location.search);
  const code = params.get("code");
  const state = params.get("state");
  const error = params.get("error_description") ?? params.get("error");
  if (!code && !state && !error) return { kind: "none" };
  const expected = sessionStorage.getItem(STORAGE_KEY);
  if (!expected || state !== expected) {
    return { kind: "failed", message: "This sign-up link is no longer valid. Start the connection again." };
  }
  if (error || !code) {
    return { kind: "failed", message: error ?? "WhatsApp sign-up was closed before it finished." };
  }
  const mode: SignupMode = sessionStorage.getItem(MODE_KEY) === "business_app" ? "business_app" : "cloud";
  return { kind: "finished", code, sessionId: expected, mode };
}

export function clearSignupReturn(): void {
  sessionStorage.removeItem(STORAGE_KEY);
  sessionStorage.removeItem(MODE_KEY);
  window.history.replaceState(null, "", window.location.pathname);
}

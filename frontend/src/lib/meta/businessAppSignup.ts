// WhatsApp Business app numbers (coexistence) through Meta's pop-up sign-up.
//
// Meta offers the QR-code linking of a WhatsApp Business app only in the Facebook
// JavaScript SDK pop-up (FB.login with extras.featureType), not on the full-page
// sign-up the other button uses. When the business finishes, FB.login returns a
// short-lived code and Meta posts the selected account to this window. Both go to the
// backend, which exchanges the code and re-verifies every ID with Meta.
// Docs: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users

import type { SignupConfig } from "@/lib/api/types";

interface FBLoginResponse {
  authResponse?: { code?: string } | null;
  status?: string;
}

interface FBStatic {
  init(params: { appId: string; autoLogAppEvents: boolean; xfbml: boolean; version: string }): void;
  login(cb: (r: FBLoginResponse) => void, opts: Record<string, unknown>): void;
}

declare global {
  interface Window {
    FB?: FBStatic;
    fbAsyncInit?: () => void;
  }
}

export interface BusinessAppSessionInfo {
  event: string; // FINISH_WHATSAPP_BUSINESS_APP_ONBOARDING, CANCEL, ERROR, ...
  waba_id?: string;
  phone_number_id?: string;
  business_id?: string;
  current_step?: string;
  error_message?: string;
}

export type BusinessAppOutcome =
  | { kind: "finished"; code: string; info: BusinessAppSessionInfo }
  | { kind: "cancelled"; error?: string };

let sdk: FBStatic | null = null;
let sdkPromise: Promise<FBStatic> | null = null;

/** Load the SDK ahead of the click: the pop-up must open straight from the click. */
export function preloadFacebookSdk(config: SignupConfig): Promise<FBStatic> {
  if (!config.app_id) return Promise.reject(new Error("Meta app is not configured."));
  if (sdkPromise) return sdkPromise;
  sdkPromise = new Promise<FBStatic>((resolve, reject) => {
    window.fbAsyncInit = () => {
      if (!window.FB) return reject(new Error("Facebook's sign-up script failed to start."));
      window.FB.init({ appId: config.app_id!, autoLogAppEvents: true, xfbml: false, version: config.graph_api_version });
      sdk = window.FB;
      resolve(window.FB);
    };
    const script = document.createElement("script");
    script.src = "https://connect.facebook.net/en_US/sdk.js";
    script.async = true;
    script.defer = true;
    script.crossOrigin = "anonymous";
    script.onerror = () => {
      sdkPromise = null;
      reject(new Error("Could not load Facebook's sign-up script. Check that it is not blocked by an extension."));
    };
    document.body.appendChild(script);
  });
  return sdkPromise;
}

export function facebookSdkReady(): boolean {
  return sdk !== null;
}

function parseMessage(event: MessageEvent): BusinessAppSessionInfo | null {
  if (typeof event.origin !== "string" || !/^https:\/\/([a-z0-9-]+\.)*facebook\.com$/.test(event.origin)) return null;
  try {
    const data = typeof event.data === "string" ? JSON.parse(event.data) : event.data;
    if (data?.type !== "WA_EMBEDDED_SIGNUP") return null;
    return { event: String(data.event ?? ""), ...(data.data ?? {}) };
  } catch {
    return null;
  }
}

/** Call directly from a click handler, after preloadFacebookSdk has finished. */
export function launchBusinessAppSignup(config: SignupConfig): Promise<BusinessAppOutcome> {
  return new Promise((resolve) => {
    if (!sdk) {
      resolve({ kind: "cancelled", error: "Facebook's sign-up script is still loading. Try again in a moment." });
      return;
    }
    let info: BusinessAppSessionInfo | null = null;
    let code: string | null = null;
    let settled = false;

    const finish = (outcome: BusinessAppOutcome) => {
      if (settled) return;
      settled = true;
      window.removeEventListener("message", onMessage);
      resolve(outcome);
    };
    const maybeFinish = () => {
      if (code && info?.waba_id) finish({ kind: "finished", code, info });
    };
    const onMessage = (event: MessageEvent) => {
      const parsed = parseMessage(event);
      if (!parsed) return;
      info = parsed;
      if (parsed.event === "CANCEL" || parsed.event === "ERROR") {
        finish({ kind: "cancelled", error: parsed.error_message });
        return;
      }
      maybeFinish();
    };
    window.addEventListener("message", onMessage);

    sdk.login(
      (response) => {
        code = response.authResponse?.code ?? null;
        if (!code) {
          finish({ kind: "cancelled", error: info?.error_message });
          return;
        }
        maybeFinish();
        // The account message usually arrives first. If it doesn't, send the code anyway
        // (it expires in about 30 seconds): the server reads the shared account from it.
        window.setTimeout(() => {
          if (!settled) finish({ kind: "finished", code: code!, info: info ?? { event: "" } });
        }, 4000);
      },
      {
        config_id: config.config_id,
        response_type: "code",
        override_default_response_type: true,
        extras: {
          setup: {},
          featureType: "whatsapp_business_app_onboarding",
          sessionInfoVersion: "3",
          ...(config.embedded_signup_version === "v4" ? {} : { version: config.embedded_signup_version }),
        },
      },
    );
  });
}

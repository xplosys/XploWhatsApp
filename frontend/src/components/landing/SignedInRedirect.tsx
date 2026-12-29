"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/lib/auth/AuthProvider";

// The public home page is for visitors. Someone already signed in goes straight to their
// dashboard, as the root address did before the landing page existed.
export function SignedInRedirect() {
  const { status } = useAuth();
  const router = useRouter();
  useEffect(() => {
    if (status === "authenticated") router.replace("/dashboard");
  }, [status, router]);
  return null;
}

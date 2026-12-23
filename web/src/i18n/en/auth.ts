import type { auth as it } from "../it/auth";

export const auth: typeof it = {
  login: {
    bar: "ENTER CAMPUS.EXE",
    subtitle: "Sign in with 42 Intra to enter the cluster.",
    button: "Sign in with 42",
    footer: "42 students only · No admins, just code and community. We are a community from Rome.",
    errState: "Session expired or suspicious. Try signing in again.",
    errOauth: "Don't panic! Signing in with 42 went wrong.",
    errDenied: "You declined 42. Try again whenever you like.",
    errConfig: "Portal not configured yet. Check back soon.",
    errCampus: "This portal is for 42 Roma students only. Sorry!",
  },
};

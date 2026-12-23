import { SITE_NAME } from "@/shared/lib/site";

/** Placeholder until the login screen and the board are ported. */
export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-2 p-6">
      <h1 className="text-3xl font-bold">{SITE_NAME}</h1>
      <p>Siamo una community di Roma.</p>
    </main>
  );
}

import { ogCard } from "@/shared/lib/og-card";

export const dynamic = "force-static";

export function GET() {
  return ogCard(1200, 630);
}

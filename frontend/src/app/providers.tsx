import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { ServerWakeBanner } from "@/components/ServerWakeBanner";
import { Toaster } from "@/components/Toaster";
import { AuthProvider } from "@/features/auth/AuthProvider";

export function AppProviders({ client, children }: { client: QueryClient; children: ReactNode }) {
  return (
    <QueryClientProvider client={client}>
      <AuthProvider>{children}</AuthProvider>
      <ServerWakeBanner />
      <Toaster />
    </QueryClientProvider>
  );
}

import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Company pages are cached server-side with per-block TTLs (M15 §6.3),
      // so the client does not need to be aggressive about refetching.
      staleTime: 60_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

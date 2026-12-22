import { useQuery } from "@tanstack/react-query";

import { ApiError } from "../services/api-client";
import { getMe, type User } from "../services/auth";

export const CURRENT_USER_KEY = ["me"];

/** The logged-in user, or null. Being logged out is a normal answer here, not an error. */
export function useCurrentUser() {
  return useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: async ({ signal }): Promise<User | null> => {
      try {
        return await getMe(signal);
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          return null;
        }
        throw error;
      }
    },
  });
}

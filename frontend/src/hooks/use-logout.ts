import { useMutation, useQueryClient } from "@tanstack/react-query";

import { logout } from "../services/auth";
import { CURRENT_USER_KEY } from "./use-current-user";

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: logout,
    // Every component that uses useCurrentUser() now sees null and renders again.
    onSuccess: () => queryClient.setQueryData(CURRENT_USER_KEY, null),
  });
}

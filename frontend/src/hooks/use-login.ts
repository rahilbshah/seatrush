// TODO(human) 1: useLogin(), a mutation around login() from services/auth.ts.
// After a successful login, put the user into the cache under CURRENT_USER_KEY.
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { login } from "../services/auth";
import { CURRENT_USER_KEY } from "./use-current-user";

export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: login,
    onSuccess: (data) => queryClient.setQueryData(CURRENT_USER_KEY, data),
  });
}

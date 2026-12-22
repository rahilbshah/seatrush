// TODO(human) 2: the login form, in the same form as register-page.tsx.
//   heading "Log in", fields "Email" and "Password", button "Log in"

import type { SubmitEvent } from "react";
import { Button } from "../../components/ui/button";
import { FormError } from "../../components/ui/form-error";
import { TextField } from "../../components/ui/text-field";
import { useLogin } from "../../hooks/use-login";
import { useLocation, useNavigate } from "react-router";

//   after logging in: go to the page the user wanted, or to /account
export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from ?? "/account";
  const { mutate, isPending, error } = useLogin();

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault(); // without this, the browser reloads the page
    const form = new FormData(event.currentTarget);
    mutate(
      {
        email: String(form.get("email")),
        password: String(form.get("password")),
      },
      { onSuccess: () => navigate(from, { replace: true }) },
    );
  }
  return (
    <main className="mx-auto max-w-sm space-y-6 p-8">
      <h1 className="text-2xl font-bold">Log in</h1>
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField label="Email" name="email" type="email" autoComplete="email" required />
        <TextField
          label="Password"
          name="password"
          type="password"
          autoComplete="current-password"
          minLength={8}
          maxLength={128}
          required
        />
        <FormError error={error} />
        <Button type="submit" disabled={isPending}>
          {isPending ? "Logging in..." : "Log in"}
        </Button>
      </form>
    </main>
  );
}

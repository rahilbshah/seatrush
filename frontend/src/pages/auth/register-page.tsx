import type { SubmitEvent } from "react";
import { Link, useNavigate } from "react-router";

import { Button } from "../../components/ui/button";
import { FormError } from "../../components/ui/form-error";
import { TextField } from "../../components/ui/text-field";
import { useRegister } from "../../hooks/use-register";

export function RegisterPage() {
  const navigate = useNavigate();
  const { mutate, isPending, error } = useRegister();

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault(); // without this, the browser reloads the page
    const form = new FormData(event.currentTarget);
    mutate(
      {
        username: String(form.get("username")),
        email: String(form.get("email")),
        password: String(form.get("password")),
      },
      { onSuccess: () => navigate("/login") },
    );
  }

  return (
    <main className="mx-auto max-w-sm space-y-6 p-8">
      <h1 className="text-2xl font-bold">Create an account</h1>
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField label="Username" name="username" autoComplete="username" required />
        <TextField label="Email" name="email" type="email" autoComplete="email" required />
        <TextField
          label="Password"
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          maxLength={128}
          required
        />
        <FormError error={error} />
        <Button type="submit" disabled={isPending}>
          {isPending ? "Creating…" : "Create account"}
        </Button>
      </form>
      <p>
        Already have an account?{" "}
        <Link to="/login" className="underline">
          Log in
        </Link>
      </p>
    </main>
  );
}

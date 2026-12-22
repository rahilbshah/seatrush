import { Button } from "../../components/ui/button";
import { FormError } from "../../components/ui/form-error";
import { useCurrentUser } from "../../hooks/use-current-user";
import { useLogout } from "../../hooks/use-logout";

export function AccountPage() {
  const { data: user } = useCurrentUser();
  const { mutate: logOut, isPending, error } = useLogout();

  if (!user) {
    return null; // ProtectedRoute decides what a logged-out visitor sees
  }

  return (
    <main className="mx-auto max-w-md space-y-4 p-8">
      <h1 className="text-2xl font-bold">Hi, {user.username}</h1>
      <p>{user.email}</p>
      <FormError error={error} />
      <Button onClick={() => logOut()} disabled={isPending}>
        Log out
      </Button>
    </main>
  );
}

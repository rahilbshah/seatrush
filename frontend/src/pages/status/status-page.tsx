import { useHealth } from "../../hooks/use-health";

export function StatusPage() {
  const { isLoading, error, refetch } = useHealth();
  return (
    <main className="mx-auto max-w-md p-8">
      <h1 className="text-2xl font-bold">SeatRush</h1>
      {isLoading && <p>Checking the API…</p>}
      {error && (
        <div>
          <p>The API is not reachable.</p>
          <button type="button" onClick={() => void refetch()}>
            Try again
          </button>
        </div>
      )}
      {!isLoading && !error && <p>The API is up.</p>}
    </main>
  );
}

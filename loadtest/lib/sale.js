// Test data for the scenarios, made through the public API like any client would.
import http from "k6/http";
import { fail } from "k6";

export const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

const PASSWORD = "loadtest-password"; // fake users on a local database, not a secret
const JSON_HEADERS = { "Content-Type": "application/json" };
const DAY_MS = 24 * 60 * 60 * 1000;

function must(response, statuses, what) {
  if (!statuses.includes(response.status)) {
    fail(`${what}: got ${response.status} ${response.body}`);
  }
  return response;
}

// Registers the users (409 = left over from an earlier run, fine) and logs each one in.
// Every request gets its own cookie jar: a login that carries another user's cookie ends
// that user's session.
function logInUsers(count) {
  const users = Array.from({ length: count }, (_, i) => ({
    username: `loadtest-${i + 1}`,
    email: `loadtest-${i + 1}@example.com`,
    password: PASSWORD,
  }));
  const postAll = (path, bodies) =>
    http.batch(
      bodies.map((body) => [
        "POST",
        `${BASE_URL}${path}`,
        JSON.stringify(body),
        { headers: JSON_HEADERS, jar: new http.CookieJar() },
      ]),
    );

  postAll("/auth/register", users).forEach((r) => must(r, [201, 409], "register"));
  return postAll(
    "/auth/login",
    users.map(({ email, password }) => ({ email, password })),
  ).map((r) => must(r, [200], "login").cookies.session_id[0].value);
}

// Creates an event that is on sale now, with one section of `seats` seats.
function openSale(seats, session) {
  const params = { headers: JSON_HEADERS, cookies: { session_id: session } };
  const create = (path, body) =>
    must(http.post(`${BASE_URL}${path}`, JSON.stringify(body), params), [201], path).json();
  const now = Date.now();

  const venue = create("/venues", {
    name: "Load test hall",
    city: "Mumbai",
    sections: [{ name: "Floor", rows: 1, seats_per_row: seats }],
  });
  const sectionId = venue.sections[0].id;
  const event = create("/events", {
    title: "Load test",
    venue_id: venue.id,
    starts_at: new Date(now + DAY_MS).toISOString(),
    sales_open_at: new Date(now - DAY_MS).toISOString(),
    prices: [{ section_id: sectionId, price_paise: 150000 }],
  });

  const url = `${BASE_URL}/events/${event.id}/sections/${sectionId}/seats`;
  const map = must(http.get(url), [200], "seat map").json();
  return { eventId: event.id, seatIds: map.seats.map((seat) => seat.seat_id) };
}

// Call it from setup(). Gives { eventId, seatIds, sessions }: one session cookie per user.
export function prepareSale({ users, seats }) {
  const sessions = logInUsers(users);
  return { ...openSale(seats, sessions[0]), sessions };
}

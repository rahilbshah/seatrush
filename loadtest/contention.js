// 200 buyers want the same 10 seats at the same moment. How many tickets are sold?
// Run it with: make loadtest SCENARIO=contention
import http from "k6/http";
import { check } from "k6";
import { Counter } from "k6/metrics";
import { BASE_URL, prepareSale } from "./lib/sale.js";

const BUYERS = 200;
const SEATS = 10;
const sold = new Counter("orders_sold");
const refused = new Counter("orders_refused");
const errors = new Counter("orders_errors");

export const options = {
  // TODO(human) 1: BUYERS virtual users, each buying exactly once.
  scenarios: {
    rush: { executor: "per-vu-iterations", vus: BUYERS, iterations: 1 }
  }
};

// Runs once, before the buyers start. What it returns is the argument of the function below.
export function setup() {
  return prepareSale({ users: BUYERS, seats: SEATS });
}

// One buyer. `sale` is { eventId, seatIds, sessions }.
export default function (sale) {
  // TODO(human) 2: pick this buyer's session and seat.
  const session = sale.sessions[__VU - 1]
  const seat = sale.seatIds[(__VU - 1) % sale.seatIds.length]
  // TODO(human) 3: send POST /orders as that buyer.
  const response = http.post(`${BASE_URL}/orders`, JSON.stringify({ event_id: sale.eventId, seat_ids: [seat] }), { cookies: { session_id: session }, headers: { "Content-Type": "application/json" } });
  // TODO(human) 4: check the answer: sold, refused, or something that should never happen?
  if (response.status === 201) sold.add(1);
  else if (response.status === 409) refused.add(1);
  else {
    errors.add(1);
    console.error(response.status, response.body);
  }

  check(response, {
    "sold or refused": (r) => r.status === 201 || r.status === 409,
  });
}

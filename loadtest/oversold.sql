-- The newest load test event: how many tickets were sold for its seats?
WITH latest AS (
    SELECT id FROM events WHERE title = 'Load test' ORDER BY created_at DESC LIMIT 1
),
per_seat AS (
    SELECT es.id, count(t.id) AS tickets
    FROM event_seats es
    JOIN latest ON latest.id = es.event_id
    LEFT JOIN tickets t ON t.event_seat_id = es.id
    GROUP BY es.id
)
SELECT count(*) AS seats,
       sum(tickets) AS tickets_sold,
       count(*) FILTER (WHERE tickets > 1) AS oversold_seats,
       max(tickets) AS most_tickets_for_one_seat
FROM per_seat;

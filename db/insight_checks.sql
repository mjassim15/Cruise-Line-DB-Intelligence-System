-- Simple human-readable checks for the intentionally generated business patterns.
SELECT s.ship_name, p.category, ROUND(SUM(cl.line_amount), 2) AS revenue
FROM charge_lines cl
JOIN reservations r ON r.reservation_id = cl.reservation_id
JOIN voyages v ON v.voyage_id = r.voyage_id
JOIN ships s ON s.ship_id = v.ship_id
JOIN products p ON p.product_id = cl.product_id
GROUP BY s.ship_name, p.category
ORDER BY s.ship_name, revenue DESC;

SELECT c.cabin_class, g.loyalty_tier, ROUND(AVG(cl.line_amount), 2) AS average_purchase
FROM charge_lines cl
JOIN reservations r ON r.reservation_id = cl.reservation_id
JOIN cabins c ON c.cabin_id = r.cabin_id
JOIN guests g ON g.guest_id = r.guest_id
GROUP BY c.cabin_class, g.loyalty_tier
ORDER BY c.cabin_class, g.loyalty_tier;

SELECT count(*) AS returning_guests
FROM (
    SELECT guest_id FROM reservations GROUP BY guest_id HAVING count(*) > 1
) returning_guest_rows;

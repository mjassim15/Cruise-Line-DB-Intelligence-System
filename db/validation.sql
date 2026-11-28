-- Stop the build if a relationship or date is wrong.
DO $$
BEGIN
    IF (SELECT count(*) FROM ships) <> 3 THEN RAISE EXCEPTION 'Expected 3 ships'; END IF;
    IF (SELECT count(*) FROM voyages) <> 12 THEN RAISE EXCEPTION 'Expected 12 voyages'; END IF;
    IF EXISTS (SELECT 1 FROM voyages WHERE status <> 'completed') THEN RAISE EXCEPTION 'Found a non-completed voyage'; END IF;
    IF (SELECT count(*) FROM guests) <> 1800 THEN RAISE EXCEPTION 'Expected 1,800 guests'; END IF;
    IF (SELECT count(*) FROM reservations) <> 2400 THEN RAISE EXCEPTION 'Expected 2,400 reservations'; END IF;
    IF (SELECT count(*) FROM charge_lines) NOT BETWEEN 28000 AND 32000 THEN RAISE EXCEPTION 'Charge-line count is outside the expected range'; END IF;
    IF EXISTS (
        SELECT 1 FROM reservations r
        JOIN voyages v ON v.voyage_id = r.voyage_id
        JOIN cabins c ON c.cabin_id = r.cabin_id
        WHERE c.ship_id <> v.ship_id
    ) THEN RAISE EXCEPTION 'A reservation cabin belongs to the wrong ship'; END IF;
    IF EXISTS (
        SELECT 1 FROM charge_lines cl
        JOIN reservations r ON r.reservation_id = cl.reservation_id
        JOIN voyages v ON v.voyage_id = r.voyage_id
        WHERE cl.charged_at::date < v.start_date OR cl.charged_at::date > v.end_date
    ) THEN RAISE EXCEPTION 'A charge falls outside its voyage'; END IF;
END $$;

SELECT 'Validation passed' AS result,
       (SELECT count(*) FROM charge_lines) AS charge_lines_loaded;

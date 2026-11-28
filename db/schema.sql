-- Fictional Cruise Intelligence historical snapshot.
-- IDs connect each table to the others.

CREATE TABLE ports (
    port_id INTEGER PRIMARY KEY,
    port_code TEXT NOT NULL UNIQUE,
    port_name TEXT NOT NULL UNIQUE,
    country TEXT NOT NULL,
    region TEXT NOT NULL
);

CREATE TABLE ships (
    ship_id INTEGER PRIMARY KEY,
    ship_code TEXT NOT NULL UNIQUE,
    ship_name TEXT NOT NULL UNIQUE,
    guest_capacity INTEGER NOT NULL CHECK (guest_capacity > 0),
    launched_year INTEGER NOT NULL CHECK (launched_year BETWEEN 1990 AND 2030)
);

CREATE TABLE voyages (
    voyage_id INTEGER PRIMARY KEY,
    voyage_code TEXT NOT NULL UNIQUE,
    ship_id INTEGER NOT NULL REFERENCES ships(ship_id),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status TEXT NOT NULL CHECK (status = 'completed'),
    CHECK (end_date > start_date)
);

CREATE TABLE voyage_stops (
    voyage_stop_id INTEGER PRIMARY KEY,
    voyage_id INTEGER NOT NULL REFERENCES voyages(voyage_id),
    port_id INTEGER NOT NULL REFERENCES ports(port_id),
    stop_order INTEGER NOT NULL CHECK (stop_order BETWEEN 1 AND 10),
    arrival_at TIMESTAMP NOT NULL,
    departure_at TIMESTAMP NOT NULL,
    UNIQUE (voyage_id, stop_order),
    CHECK (departure_at > arrival_at)
);

CREATE TABLE cabins (
    cabin_id INTEGER PRIMARY KEY,
    ship_id INTEGER NOT NULL REFERENCES ships(ship_id),
    cabin_number TEXT NOT NULL,
    cabin_class TEXT NOT NULL CHECK (cabin_class IN ('Interior', 'Oceanview', 'Balcony', 'Suite')),
    capacity INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 4),
    UNIQUE (ship_id, cabin_number)
);

CREATE TABLE guests (
    guest_id INTEGER PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    loyalty_tier TEXT NOT NULL CHECK (loyalty_tier IN ('Blue', 'Silver', 'Gold', 'Platinum')),
    home_region TEXT NOT NULL CHECK (home_region IN ('North America', 'Europe', 'Latin America', 'Asia Pacific'))
);

CREATE TABLE reservations (
    reservation_id INTEGER PRIMARY KEY,
    reservation_code TEXT NOT NULL UNIQUE,
    guest_id INTEGER NOT NULL REFERENCES guests(guest_id),
    voyage_id INTEGER NOT NULL REFERENCES voyages(voyage_id),
    cabin_id INTEGER NOT NULL REFERENCES cabins(cabin_id),
    booked_on DATE NOT NULL,
    reservation_status TEXT NOT NULL CHECK (reservation_status = 'completed'),
    UNIQUE (guest_id, voyage_id)
);

CREATE TABLE outlets (
    outlet_id INTEGER PRIMARY KEY,
    ship_id INTEGER NOT NULL REFERENCES ships(ship_id),
    outlet_code TEXT NOT NULL,
    outlet_name TEXT NOT NULL,
    outlet_type TEXT NOT NULL CHECK (outlet_type IN ('Dining', 'Beverage', 'Retail', 'Spa', 'Activities')),
    UNIQUE (ship_id, outlet_code)
);

CREATE TABLE products (
    product_id INTEGER PRIMARY KEY,
    outlet_id INTEGER NOT NULL REFERENCES outlets(outlet_id),
    product_code TEXT NOT NULL UNIQUE,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('Dining', 'Beverage', 'Retail', 'Spa', 'Activities')),
    list_price NUMERIC(10, 2) NOT NULL CHECK (list_price > 0)
);

CREATE TABLE charge_lines (
    charge_line_id INTEGER PRIMARY KEY,
    charge_code TEXT NOT NULL UNIQUE,
    reservation_id INTEGER NOT NULL REFERENCES reservations(reservation_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    charged_at TIMESTAMP NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 4),
    unit_amount NUMERIC(10, 2) NOT NULL CHECK (unit_amount > 0),
    line_amount NUMERIC(12, 2) GENERATED ALWAYS AS (quantity * unit_amount) STORED
);

CREATE INDEX voyages_ship_dates_idx ON voyages (ship_id, end_date DESC);
CREATE INDEX reservations_voyage_idx ON reservations (voyage_id);
CREATE INDEX charge_lines_reservation_idx ON charge_lines (reservation_id);
CREATE INDEX charge_lines_product_idx ON charge_lines (product_id);
CREATE INDEX charge_lines_charged_at_idx ON charge_lines (charged_at);

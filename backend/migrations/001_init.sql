CREATE TYPE role AS ENUM ('admin','barber');
CREATE TYPE queue_status AS ENUM ('waiting','ready','in_service','complete','no_show','cancelled');
CREATE TYPE appointment_status AS ENUM ('scheduled','in_service','complete','no_show','cancelled');
CREATE TYPE fee_status AS ENUM ('owed','waived','paid');
CREATE TYPE barber_block_type AS ENUM ('working','break_block');

CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  username VARCHAR(120) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role role NOT NULL
);
CREATE TABLE IF NOT EXISTS barbers (
  id SERIAL PRIMARY KEY,
  name VARCHAR(120) UNIQUE NOT NULL,
  paused_walkins BOOLEAN DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS shop_settings (
  id SERIAL PRIMARY KEY,
  default_service_minutes INT DEFAULT 40,
  cushion_minutes INT DEFAULT 10,
  grace_period_minutes INT DEFAULT 10,
  no_show_fee_amount NUMERIC(10,2) DEFAULT 15,
  accepting_walkins BOOLEAN DEFAULT TRUE,
  public_queue_enabled BOOLEAN DEFAULT TRUE,
  auto_block_booking_for_unpaid_fees BOOLEAN DEFAULT TRUE,
  workday_start TIME DEFAULT '09:00',
  workday_end TIME DEFAULT '18:00'
);
CREATE TABLE IF NOT EXISTS customers (
  id SERIAL PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  phone VARCHAR(40) NOT NULL,
  notes TEXT,
  sms_opted_out BOOLEAN DEFAULT FALSE,
  fee_owed BOOLEAN DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS queue_entries (
  id SERIAL PRIMARY KEY,
  customer_id INT REFERENCES customers(id),
  barber_id INT REFERENCES barbers(id),
  service_type VARCHAR(120) DEFAULT 'haircut',
  estimated_start_at TIMESTAMP,
  estimated_wait_minutes INT DEFAULT 0,
  status queue_status DEFAULT 'waiting',
  created_at TIMESTAMP DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS appointments (
  id SERIAL PRIMARY KEY,
  external_id VARCHAR(120) UNIQUE,
  customer_id INT REFERENCES customers(id),
  barber_id INT REFERENCES barbers(id),
  start_time TIMESTAMP NOT NULL,
  duration_minutes INT NOT NULL,
  status appointment_status DEFAULT 'scheduled'
);
CREATE TABLE IF NOT EXISTS barber_blocks (
  id SERIAL PRIMARY KEY,
  barber_id INT REFERENCES barbers(id),
  block_type barber_block_type NOT NULL,
  start_time TIMESTAMP NOT NULL,
  end_time TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS fee_records (
  id SERIAL PRIMARY KEY,
  customer_id INT REFERENCES customers(id),
  appointment_id INT REFERENCES appointments(id),
  amount NUMERIC(10,2) NOT NULL,
  status fee_status DEFAULT 'owed',
  auto_charge_attempted BOOLEAN DEFAULT FALSE,
  notes TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS service_durations (
  id SERIAL PRIMARY KEY,
  service_type VARCHAR(120) UNIQUE NOT NULL,
  minutes INT NOT NULL
);

-- Flight Reservation System (MySQL 8.0+). Running this file RESETS the database.
-- Backup: mysqldump -u root -p --routines --triggers flight_db > backup.sql
DROP DATABASE IF EXISTS flight_db;
CREATE DATABASE flight_db;
USE flight_db;

-- ===== TABLES (12) =====
CREATE TABLE airlines(
  airline_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE,
  country VARCHAR(50) NOT NULL, website VARCHAR(150));
CREATE TABLE airports(
  airport_code CHAR(3) PRIMARY KEY, name VARCHAR(100) NOT NULL, city VARCHAR(60) NOT NULL,
  country VARCHAR(50) NOT NULL, timezone VARCHAR(40) DEFAULT 'Asia/Karachi');
CREATE TABLE aircrafts(
  aircraft_id INT AUTO_INCREMENT PRIMARY KEY, tail_number VARCHAR(20) NOT NULL UNIQUE,
  model VARCHAR(50) NOT NULL, capacity INT NOT NULL CHECK(capacity > 0), airline_id INT NOT NULL,
  FOREIGN KEY(airline_id) REFERENCES airlines(airline_id));
CREATE TABLE passengers(
  passenger_id INT AUTO_INCREMENT PRIMARY KEY, first_name VARCHAR(50) NOT NULL, last_name VARCHAR(50) NOT NULL,
  email VARCHAR(100) NOT NULL UNIQUE, phone VARCHAR(20), passport_number VARCHAR(20) NOT NULL UNIQUE,
  date_of_birth DATE NOT NULL);
CREATE TABLE promotions(
  promotion_id INT AUTO_INCREMENT PRIMARY KEY, promo_code VARCHAR(20) NOT NULL UNIQUE,
  discount_percent DECIMAL(5,2) NOT NULL CHECK(discount_percent BETWEEN 0 AND 100),
  start_date DATE NOT NULL, end_date DATE NOT NULL, description VARCHAR(200), active BOOLEAN DEFAULT TRUE,
  CHECK(end_date >= start_date));
CREATE TABLE flights(
  flight_id INT AUTO_INCREMENT PRIMARY KEY, flight_number VARCHAR(10) NOT NULL, airline_id INT NOT NULL,
  departure_airport_code CHAR(3) NOT NULL, arrival_airport_code CHAR(3) NOT NULL,
  departure_datetime DATETIME NOT NULL, arrival_datetime DATETIME NOT NULL,
  status ENUM('Scheduled','Delayed','Departed','Arrived','Cancelled') DEFAULT 'Scheduled',
  aircraft_id INT NOT NULL, promotion_id INT, base_price DECIMAL(10,2) NOT NULL CHECK(base_price > 0),
  UNIQUE(flight_number, departure_datetime),
  CHECK(arrival_datetime > departure_datetime),
  CHECK(departure_airport_code <> arrival_airport_code),
  FOREIGN KEY(airline_id) REFERENCES airlines(airline_id),
  FOREIGN KEY(departure_airport_code) REFERENCES airports(airport_code),
  FOREIGN KEY(arrival_airport_code) REFERENCES airports(airport_code),
  FOREIGN KEY(aircraft_id) REFERENCES aircrafts(aircraft_id),
  FOREIGN KEY(promotion_id) REFERENCES promotions(promotion_id));
CREATE TABLE bookings(
  booking_id INT AUTO_INCREMENT PRIMARY KEY, booking_date DATETIME DEFAULT CURRENT_TIMESTAMP,
  total_amount DECIMAL(10,2) NOT NULL DEFAULT 0, status ENUM('Pending','Confirmed','Cancelled') DEFAULT 'Pending');
CREATE TABLE tickets(
  ticket_id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL, flight_id INT NOT NULL, passenger_id INT NOT NULL,
  seat_number VARCHAR(5) NOT NULL, travel_class ENUM('Economy','Business','First') NOT NULL,
  price DECIMAL(10,2) NOT NULL, status ENUM('Active','Cancelled') DEFAULT 'Active',
  active_seat VARCHAR(5) AS (IF(status='Active', seat_number, NULL)) STORED,
  UNIQUE(flight_id, active_seat),  -- no double booking of a seat
  FOREIGN KEY(booking_id) REFERENCES bookings(booking_id),
  FOREIGN KEY(flight_id) REFERENCES flights(flight_id),
  FOREIGN KEY(passenger_id) REFERENCES passengers(passenger_id));
CREATE TABLE baggages(
  baggage_id INT AUTO_INCREMENT PRIMARY KEY, ticket_id INT NOT NULL,
  weight_kg DECIMAL(5,2) NOT NULL CHECK(weight_kg > 0), baggage_type ENUM('Checked','Carry-on') NOT NULL,
  extra_fee DECIMAL(10,2) DEFAULT 0,
  FOREIGN KEY(ticket_id) REFERENCES tickets(ticket_id) ON DELETE CASCADE);
CREATE TABLE payments(
  payment_id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL, amount DECIMAL(10,2) NOT NULL CHECK(amount > 0),
  payment_date DATETIME DEFAULT CURRENT_TIMESTAMP, payment_method ENUM('Credit Card','Debit Card','Cash') NOT NULL,
  status ENUM('Pending','Paid','Refunded','Cancelled') DEFAULT 'Pending',
  FOREIGN KEY(booking_id) REFERENCES bookings(booking_id));
CREATE TABLE crew_members(
  crew_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL,
  role ENUM('Pilot','Co-Pilot','Cabin Crew') NOT NULL, license_number VARCHAR(30) UNIQUE, airline_id INT NOT NULL,
  FOREIGN KEY(airline_id) REFERENCES airlines(airline_id));
CREATE TABLE crew_assignments(
  assignment_id INT AUTO_INCREMENT PRIMARY KEY, flight_id INT NOT NULL, crew_id INT NOT NULL,
  UNIQUE(flight_id, crew_id),
  FOREIGN KEY(flight_id) REFERENCES flights(flight_id),
  FOREIGN KEY(crew_id) REFERENCES crew_members(crew_id));

CREATE INDEX idx_departure ON flights(departure_datetime);
CREATE INDEX idx_route ON flights(departure_airport_code, arrival_airport_code);

-- ===== VIEWS =====
CREATE VIEW v_flight_details AS
SELECT f.flight_id, f.flight_number, al.name AS airline, f.departure_airport_code AS from_code,
  f.arrival_airport_code AS to_code, f.departure_datetime, f.arrival_datetime, f.status, f.base_price,
  ac.capacity - (SELECT COUNT(*) FROM tickets t WHERE t.flight_id=f.flight_id AND t.status='Active') AS seats_left
FROM flights f JOIN airlines al ON al.airline_id=f.airline_id JOIN aircrafts ac ON ac.aircraft_id=f.aircraft_id;
CREATE VIEW v_passenger_manifest AS
SELECT f.flight_id, f.flight_number, t.seat_number, t.travel_class,
  CONCAT(p.first_name,' ',p.last_name) AS passenger, p.passport_number
FROM tickets t JOIN passengers p ON p.passenger_id=t.passenger_id JOIN flights f ON f.flight_id=t.flight_id
WHERE t.status='Active';
CREATE VIEW v_revenue AS
SELECT f.flight_id, f.flight_number, COUNT(t.ticket_id) AS tickets_sold, COALESCE(SUM(t.price),0) AS ticket_revenue
FROM flights f LEFT JOIN tickets t ON t.flight_id=f.flight_id AND t.status='Active'
GROUP BY f.flight_id, f.flight_number;

DELIMITER $$
-- ===== TRIGGERS =====
CREATE TRIGGER trg_ticket_check BEFORE INSERT ON tickets FOR EACH ROW
BEGIN
  IF (SELECT COUNT(*) FROM flights WHERE flight_id=NEW.flight_id
        AND status IN ('Scheduled','Delayed') AND departure_datetime > NOW()) = 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Flight is not open for booking';
  END IF;
  IF (SELECT seats_left FROM v_flight_details WHERE flight_id=NEW.flight_id) <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Flight is full';
  END IF;
END$$
CREATE TRIGGER trg_booking_confirm AFTER INSERT ON payments FOR EACH ROW
BEGIN
  IF NEW.status='Paid' THEN
    UPDATE bookings SET status='Confirmed' WHERE booking_id=NEW.booking_id;
  END IF;
END$$

-- ===== STORED PROCEDURES =====
CREATE PROCEDURE sp_search_flights(IN p_from CHAR(3), IN p_to CHAR(3))
BEGIN
  SELECT * FROM v_flight_details WHERE from_code=p_from AND to_code=p_to
    AND departure_datetime > NOW() AND status IN ('Scheduled','Delayed') AND seats_left > 0
  ORDER BY departure_datetime;
END$$

CREATE PROCEDURE sp_book_ticket(IN p_first VARCHAR(50), IN p_last VARCHAR(50), IN p_email VARCHAR(100),
  IN p_phone VARCHAR(20), IN p_passport VARCHAR(20), IN p_dob DATE, IN p_flight INT,
  IN p_seat VARCHAR(5), IN p_class VARCHAR(10), IN p_method VARCHAR(20))
BEGIN
  DECLARE v_pid INT; DECLARE v_bid INT; DECLARE v_price DECIMAL(10,2); DECLARE v_lock INT;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
  IF UPPER(p_seat) NOT REGEXP '^[1-9][0-9]?[A-F]$' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Seat must look like 12A';
  END IF;
  START TRANSACTION;
  SELECT flight_id INTO v_lock FROM flights WHERE flight_id=p_flight FOR UPDATE;
  SELECT passenger_id INTO v_pid FROM passengers WHERE passport_number=p_passport;
  IF v_pid IS NULL THEN
    INSERT INTO passengers(first_name,last_name,email,phone,passport_number,date_of_birth)
    VALUES(p_first,p_last,p_email,p_phone,p_passport,p_dob);
    SET v_pid = LAST_INSERT_ID();
  END IF;
  SELECT ROUND(f.base_price
      * CASE p_class WHEN 'First' THEN 3 WHEN 'Business' THEN 1.8 ELSE 1 END
      * (1 - COALESCE(pr.discount_percent,0)/100), 2) INTO v_price
  FROM flights f LEFT JOIN promotions pr ON pr.promotion_id=f.promotion_id
    AND pr.active AND CURDATE() BETWEEN pr.start_date AND pr.end_date
  WHERE f.flight_id=p_flight;
  INSERT INTO bookings(total_amount) VALUES(COALESCE(v_price,0));
  SET v_bid = LAST_INSERT_ID();
  INSERT INTO tickets(booking_id,flight_id,passenger_id,seat_number,travel_class,price)
  VALUES(v_bid,p_flight,v_pid,UPPER(p_seat),p_class,v_price);
  INSERT INTO payments(booking_id,amount,payment_method,status) VALUES(v_bid,v_price,p_method,'Paid');
  COMMIT;
  SELECT v_bid AS booking_id, v_price AS amount;
END$$

CREATE PROCEDURE sp_add_baggage(IN p_ticket INT, IN p_weight DECIMAL(5,2), IN p_type VARCHAR(10))
BEGIN
  DECLARE v_bid INT; DECLARE v_fee DECIMAL(10,2) DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
  SELECT booking_id INTO v_bid FROM tickets WHERE ticket_id=p_ticket AND status='Active';
  IF v_bid IS NULL THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='No active ticket with this ID'; END IF;
  IF p_type='Carry-on' AND p_weight > 7 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Carry-on limit is 7 kg';
  END IF;
  IF p_type='Checked' AND p_weight > 20 THEN SET v_fee = (p_weight-20)*200; END IF;
  START TRANSACTION;
  INSERT INTO baggages(ticket_id,weight_kg,baggage_type,extra_fee) VALUES(p_ticket,p_weight,p_type,v_fee);
  IF v_fee > 0 THEN
    UPDATE bookings SET total_amount=total_amount+v_fee WHERE booking_id=v_bid;
    INSERT INTO payments(booking_id,amount,payment_method) VALUES(v_bid,v_fee,'Cash');
  END IF;
  COMMIT;
  SELECT v_fee AS extra_fee;
END$$

CREATE PROCEDURE sp_pay_pending(IN p_booking INT)
BEGIN
  UPDATE payments SET status='Paid', payment_date=NOW() WHERE booking_id=p_booking AND status='Pending';
END$$

CREATE PROCEDURE sp_cancel_booking(IN p_booking INT)
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
  START TRANSACTION;
  UPDATE bookings SET status='Cancelled' WHERE booking_id=p_booking;
  UPDATE tickets SET status='Cancelled' WHERE booking_id=p_booking;
  UPDATE payments SET status=IF(status='Paid','Refunded','Cancelled') WHERE booking_id=p_booking;
  COMMIT;
END$$

CREATE PROCEDURE sp_assign_crew(IN p_flight INT, IN p_crew INT)
BEGIN
  IF (SELECT COUNT(*) FROM flights f JOIN crew_members c ON c.airline_id=f.airline_id
      WHERE f.flight_id=p_flight AND c.crew_id=p_crew) = 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Crew member belongs to another airline';
  END IF;
  IF EXISTS(SELECT 1 FROM crew_assignments ca JOIN flights a ON a.flight_id=ca.flight_id
      JOIN flights b ON b.flight_id=p_flight
      WHERE ca.crew_id=p_crew AND a.departure_datetime < b.arrival_datetime
        AND b.departure_datetime < a.arrival_datetime) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Crew member is busy at that time';
  END IF;
  INSERT INTO crew_assignments(flight_id,crew_id) VALUES(p_flight,p_crew);
END$$
DELIMITER ;

-- ===== SAMPLE DATA =====
INSERT INTO airlines(name,country) VALUES('PIA','Pakistan'),('Emirates','UAE');
INSERT INTO airports(airport_code,name,city,country) VALUES
('KHI','Jinnah International','Karachi','Pakistan'),('LHE','Allama Iqbal International','Lahore','Pakistan'),
('ISB','Islamabad International','Islamabad','Pakistan'),('DXB','Dubai International','Dubai','UAE');
INSERT INTO aircrafts(tail_number,model,capacity,airline_id) VALUES('AP-BCD','Airbus A320',180,1),('A6-EEE','Boeing 777',350,2);
INSERT INTO promotions(promo_code,discount_percent,start_date,end_date,description) VALUES
('WINTER10',10,CURDATE(),CURDATE()+INTERVAL 60 DAY,'Winter sale');
INSERT INTO flights(flight_number,airline_id,departure_airport_code,arrival_airport_code,departure_datetime,arrival_datetime,aircraft_id,promotion_id,base_price) VALUES
('PK-301',1,'KHI','LHE',CURDATE()+INTERVAL 10 DAY+INTERVAL 8 HOUR,CURDATE()+INTERVAL 10 DAY+INTERVAL 10 HOUR,1,1,8500),
('EK-202',2,'LHE','DXB',CURDATE()+INTERVAL 11 DAY+INTERVAL 19 HOUR,CURDATE()+INTERVAL 11 DAY+INTERVAL 22 HOUR,2,NULL,45000),
('PK-305',1,'ISB','KHI',CURDATE()+INTERVAL 12 DAY+INTERVAL 14 HOUR,CURDATE()+INTERVAL 12 DAY+INTERVAL 16 HOUR,1,NULL,9500);
INSERT INTO crew_members(name,role,license_number,airline_id) VALUES
('Capt. Usman Tariq','Pilot','PK-P-101',1),('Sara Malik','Cabin Crew','PK-C-201',1),('Capt. Omar Nasser','Pilot','AE-P-301',2);
CALL sp_assign_crew(1,1); CALL sp_assign_crew(1,2); CALL sp_assign_crew(2,3);
CALL sp_book_ticket('Hilal','Khan','hilal@example.com','03001234567','PA987654','2005-05-15',1,'12A','Economy','Credit Card');
CALL sp_book_ticket('Ali','Ahmed','ali@example.com','03009876543','PA123456','2004-08-20',1,'12B','Economy','Debit Card');
CALL sp_book_ticket('Ali','Ahmed','ali@example.com','03009876543','PA123456','2004-08-20',2,'1A','First','Debit Card');
CALL sp_add_baggage(1,23,'Checked');

-- ===== QUERIES =====
-- Inner join
SELECT p.first_name,p.last_name,f.flight_number,t.seat_number,t.travel_class
FROM passengers p JOIN tickets t ON t.passenger_id=p.passenger_id JOIN flights f ON f.flight_id=t.flight_id;
-- Left join + aggregates
SELECT * FROM v_revenue ORDER BY ticket_revenue DESC;
-- Group by + having
SELECT travel_class, COUNT(*) AS total, SUM(price) AS revenue, AVG(price) AS average, MIN(price) AS lowest, MAX(price) AS highest
FROM tickets WHERE status='Active' GROUP BY travel_class HAVING COUNT(*) >= 1;
-- Right join
SELECT c.name, ca.flight_id FROM crew_assignments ca RIGHT JOIN crew_members c ON c.crew_id=ca.crew_id;
-- Natural join
SELECT flight_id,name,role FROM crew_assignments NATURAL JOIN crew_members;
-- Self join: possible connecting flights
SELECT a.flight_number AS first_leg, b.flight_number AS second_leg, a.arrival_airport_code AS via
FROM flights a JOIN flights b ON a.arrival_airport_code=b.departure_airport_code AND b.departure_datetime>a.arrival_datetime;
-- Subquery: flights priced above average
SELECT flight_number,base_price FROM flights WHERE base_price > (SELECT AVG(base_price) FROM flights);
-- Union: every airport in use
SELECT departure_airport_code AS code FROM flights UNION SELECT arrival_airport_code FROM flights;
-- Intersection (using IN): airports used for both departures and arrivals
SELECT DISTINCT departure_airport_code AS code FROM flights
WHERE departure_airport_code IN (SELECT arrival_airport_code FROM flights);

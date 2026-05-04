CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100),
    role ENUM('customer', 'photographer')
);

CREATE TABLE photographers (
    photographer_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    location VARCHAR(100),
    price_per_hour INT,
    specialization VARCHAR(100),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    photographer_id INT,
    booking_date DATE,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (photographer_id) REFERENCES photographers(photographer_id)
);

INSERT INTO users (name, email, password, role) VALUES
('Rahul', 'rahul@gmail.com', '123', 'photographer'),
('Amit', 'amit@gmail.com', '123', 'customer');

INSERT INTO photographers (user_id, location, price_per_hour, specialization) VALUES
(1, 'Mumbai', 2000, 'Wedding'),
(1, 'Pune', 1500, 'Portrait');

SELECT users.name, photographers.location, photographers.price_per_hour
FROM photographers
JOIN users ON photographers.user_id = users.user_id;

SELECT name FROM users
WHERE user_id IN (
    SELECT user_id FROM photographers WHERE location = 'Mumbai'
);

SELECT location FROM photographers
UNION
SELECT specialization FROM photographers;

DELIMITER $$

CREATE TRIGGER before_booking
BEFORE INSERT ON bookings
FOR EACH ROW
BEGIN
    SET NEW.booking_date = CURDATE();
END$$

DELIMITER ;

INSERT INTO bookings (user_id, photographer_id)
VALUES (2, 1);

SELECT * FROM bookings;

DELIMITER $$

CREATE PROCEDURE GetPhotographers(IN loc VARCHAR(100))
BEGIN
    SELECT * FROM photographers WHERE location = loc;
END$$

DELIMITER ;

DELIMITER $$

CREATE FUNCTION get_total_bookings(p_id INT)
RETURNS INT
DETERMINISTIC
BEGIN
    DECLARE total INT;
    SELECT COUNT(*) INTO total FROM bookings WHERE photographer_id = p_id;
    RETURN total;
END$$

DELIMITER ;

DELIMITER $$

CREATE PROCEDURE list_users()
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE u_name VARCHAR(100);

    DECLARE cur CURSOR FOR SELECT name FROM users;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;

    OPEN cur;

    read_loop: LOOP
        FETCH cur INTO u_name;
        IF done THEN
            LEAVE read_loop;
        END IF;
        SELECT u_name;
    END LOOP;

    CLOSE cur;
END$$

DELIMITER ;
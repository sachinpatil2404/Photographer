# Photographer Booking Database Documentation

This file explains the database objects used in `database/schema.sql`: tables, queries, trigger, procedures, and function. The project is for a photographer booking system where customers can find photographers and create bookings.

## Tables

### `users`

**Use:** Stores all user accounts in the system.

**Problem solved:** Keeps customer and photographer login/profile data in one place.

```sql
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100),
    role ENUM('customer', 'photographer')
);
```

**Important columns:**

- `user_id`: Unique ID for every user.
- `name`: User name.
- `email`: Unique email address.
- `password`: User password.
- `role`: Shows whether the user is a `customer` or `photographer`.

### `photographers`

**Use:** Stores photographer-specific details.

**Problem solved:** Separates photographer profile information from general user account information.

```sql
CREATE TABLE photographers (
    photographer_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    location VARCHAR(100),
    price_per_hour INT,
    specialization VARCHAR(100),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
```

**Important columns:**

- `photographer_id`: Unique ID for each photographer profile.
- `user_id`: Connects the photographer profile to the `users` table.
- `location`: City or area where the photographer works.
- `price_per_hour`: Photographer's hourly charge.
- `specialization`: Type of photography, such as wedding or portrait.

### `bookings`

**Use:** Stores booking records made by customers.

**Problem solved:** Connects a customer with a photographer for a booking.

```sql
CREATE TABLE bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    photographer_id INT,
    booking_date DATE,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (photographer_id) REFERENCES photographers(photographer_id)
);
```

**Important columns:**

- `booking_id`: Unique ID for every booking.
- `user_id`: Customer who made the booking.
- `photographer_id`: Photographer who was booked.
- `booking_date`: Date when the booking was created.

## Sample Data

**Use:** Adds test users and photographer records.

**Problem solved:** Gives sample data so queries, procedure, trigger, and function can be tested.

```sql
INSERT INTO users (name, email, password, role) VALUES
('Rahul', 'rahul@gmail.com', '123', 'photographer'),
('Amit', 'amit@gmail.com', '123', 'customer');

INSERT INTO photographers (user_id, location, price_per_hour, specialization) VALUES
(1, 'Mumbai', 2000, 'Wedding'),
(1, 'Pune', 1500, 'Portrait');
```

## Queries

### Join Query

**Use:** Shows photographer details with the photographer user's name.

**Problem solved:** Photographer information is stored in `photographers`, while name is stored in `users`. The join combines both.

```sql
SELECT users.name, photographers.location, photographers.price_per_hour
FROM photographers
JOIN users ON photographers.user_id = users.user_id;
```

### Subquery

**Use:** Finds users who are photographers in Mumbai.

**Problem solved:** Gets user names based on matching records from the `photographers` table.

```sql
SELECT name FROM users
WHERE user_id IN (
    SELECT user_id FROM photographers WHERE location = 'Mumbai'
);
```

### Union Query

**Use:** Combines photographer locations and specializations into one result list.

**Problem solved:** Returns values from two different columns in a single output.

```sql
SELECT location FROM photographers
UNION
SELECT specialization FROM photographers;
```

## Trigger

### `before_booking`

**Use:** Automatically sets the booking date before a booking is inserted.

**Problem solved:** The user does not need to manually enter the booking date. The database automatically stores the current date.

```sql
DELIMITER $$

CREATE TRIGGER before_booking
BEFORE INSERT ON bookings
FOR EACH ROW
BEGIN
    SET NEW.booking_date = CURDATE();
END$$

DELIMITER ;
```

**How to use:**

```sql
INSERT INTO bookings (user_id, photographer_id)
VALUES (2, 1);

SELECT * FROM bookings;
```

When the insert runs, `booking_date` is filled automatically with `CURDATE()`.

## Procedure

### `GetPhotographers`

**Use:** Gets photographers from a selected location.

**Problem solved:** Makes searching photographers by city reusable. Instead of writing the same `SELECT` query again and again, call the procedure with a location.

```sql
DELIMITER $$

CREATE PROCEDURE GetPhotographers(IN loc VARCHAR(100))
BEGIN
    SELECT * FROM photographers WHERE location = loc;
END$$

DELIMITER ;
```

**How to use:**

```sql
CALL GetPhotographers('Mumbai');
```

This returns all photographers whose location is `Mumbai`.

### `list_users`

**Use:** Reads all user names one by one using a cursor.

**Problem solved:** Demonstrates how to process multiple rows one at a time inside a stored procedure.

```sql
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
```

**How to use:**

```sql
CALL list_users();
```

This returns each user's name one by one.

## Function

### `get_total_bookings`

**Use:** Returns total bookings for a photographer.

**Problem solved:** Makes booking count calculation reusable. This is useful for showing how many times a photographer has been booked.

```sql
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
```

**How to use:**

```sql
SELECT get_total_bookings(1);
```

This returns the total number of bookings for photographer ID `1`.

## Full Flow

1. Create `users`, `photographers`, and `bookings` tables.
2. Insert sample users and photographers.
3. Search photographers using joins, subqueries, or `GetPhotographers`.
4. Insert a booking.
5. The `before_booking` trigger automatically adds the current date.
6. Use `get_total_bookings` to count bookings for a photographer.
7. Use `list_users` to show cursor-based row processing.

## Main Problems Solved

- Stores customers and photographers in a structured database.
- Connects photographer details to user accounts using foreign keys.
- Connects bookings to both customers and photographers.
- Automatically fills booking dates using a trigger.
- Reuses common search logic through a stored procedure.
- Reuses booking count logic through a function.
- Demonstrates cursor usage with the `list_users` procedure.

import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        port=3306,
        user="your_username",
        password="your_password",
        database="photographer_booking_db"
    )

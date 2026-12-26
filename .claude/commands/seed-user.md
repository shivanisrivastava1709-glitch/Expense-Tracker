description	Create a single dummy user in the database
allowed-tools	Read, Bash(python3:*)

The task is to create one new random Indian user and insert that user into the Spendly database.

Follow these steps:

1. Read database/db.py to understand the users table structure and how the get_db() function connects to the database.

2. Generate a random Indian user:
- Name: A realistic Indian first name and surname.
- Email: Create an email using the name and a random 2–3 digit number.
- Password: Use password123 and hash it using Werkzeug's generate_password_hash().
- Created date: Use the current date and time.
3. Check email uniqueness:
- Check whether the generated email already exists in the users table.
- If it exists, generate another email.
- Repeat until you get a unique email.
4. Insert the user:
- Use the existing get_db() function to connect to the database.
- Insert the generated user's details into the users table.
5. Print the result:
After successful insertion, display:
- User ID
- User Name
- User Email
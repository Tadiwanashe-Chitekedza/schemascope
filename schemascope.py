
"""
SchemaScope
-----------

DESCRIPTION
    SchemaScope is a command-line program that reads a SQLite database
    and automatically creates a data dictionary.

    It finds every table and lists each column's name, data type,
    and whether it is part of the primary key.

    The result is saved as a Markdown (.md) report.

HOW TO RUN
    1. Install Python 3.9 or newer.
    2. Install the external module:
           pip install tabulate
    3. Run the program:
           python schemascope.py
    4. A sample database called school.db is created for testing
       if it does not already exist.
    5. Enter the path to a SQLite database.
    6. The Markdown report is saved next to the database.

CURRENT LIMITATIONS / FUTURE IMPROVEMENTS
    - Only SQLite databases are supported.
    - Foreign keys, indexes and row counts are not included yet.
    - Future improvements could include additional database audit checks.
"""

# os helps us work with file paths and filenames
import os

# sqlite3 allows Python to connect to and work with SQLite databases
import sqlite3

# Path helps us safely work with file locations
from pathlib import Path

# datetime allows us to add the date and time to the report
from datetime import datetime

# tabulate creates nicely formatted Markdown tables
from tabulate import tabulate


# ---------------------------------------------------------
# FUNCTION 1: CREATE SAMPLE DATABASE
# ---------------------------------------------------------

def create_sample_database() -> None:
    """
    Creates a small sample SQLite database for testing.

    -> None means this function does not return a value.
    It creates a file called school.db containing two tables.
    """

    # Get the location of this Python program and place school.db
    # in the same folder as schemascope.py
    database_path = Path(__file__).with_name("school.db")

    # Check whether the sample database already exists.
    # This prevents us from overwriting an existing database.
    if database_path.exists():
        return

    # Connect to the database.
    # If school.db does not exist, SQLite creates it.
    connection = sqlite3.connect(database_path)

    # A cursor allows us to execute SQL commands.
    cursor = connection.cursor()

    # Create the Students table.
    # student_id is the primary key.
    # INTEGER and TEXT are the column data types.
    cursor.execute("""
        CREATE TABLE Students (
            student_id INTEGER PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            email TEXT
        )
    """)

    # Create the Courses table.
    # course_id is the primary key.
    cursor.execute("""
        CREATE TABLE Courses (
            course_id INTEGER PRIMARY KEY,
            course_name TEXT,
            instructor TEXT,
            credits INTEGER
        )
    """)

    # Save the database changes.
    connection.commit()

    # Close the connection because we have finished creating the database.
    connection.close()

    print("Sample school.db database created successfully!")


# ---------------------------------------------------------
# FUNCTION 2: GET DATABASE CONNECTION
# ---------------------------------------------------------

def get_database_connection(database_path: str) -> sqlite3.Connection:
    """
    Opens a SQLite database in read-only mode.

    INPUT:
        database_path - The location of the database file.

    OUTPUT:
        Returns a SQLite database connection.
    """

    # Check whether the file actually exists.
    # If it doesn't, raise an error.
    if not os.path.isfile(database_path):
        raise FileNotFoundError(f"File not found: {database_path}")

    # Convert the database path into a safe file URI.
    # mode=ro means read-only, so SchemaScope cannot modify
    # the database it is documenting.
    uri = Path(database_path).resolve().as_uri() + "?mode=ro"

    # Establish the SQLite connection using the URI.
    connection = sqlite3.connect(uri, uri=True)

    # A file might exist but not be a valid SQLite database.
    # We test it by trying to read SQLite's internal table information.
    try:
        connection.execute(
            "SELECT name FROM sqlite_master LIMIT 1"
        )

    except sqlite3.DatabaseError:

        # Close the connection if the file is not a valid database.
        connection.close()

        # Display an error explaining the problem.
        raise sqlite3.DatabaseError(
            "That file is not a valid SQLite database."
        )

    # Return the connection so other functions can use it.
    return connection


# ---------------------------------------------------------
# FUNCTION 3: GET TABLE NAMES
# ---------------------------------------------------------

def get_table_names(connection: sqlite3.Connection) -> list[str]:
    """
    Retrieves the names of all user tables in the database.

    INPUT:
        connection - An open SQLite database connection.

    OUTPUT:
        Returns a list of table names as strings.
    """

    # sqlite_master is an internal SQLite table that stores
    # information about the database structure.
    cursor = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
        "ORDER BY name"
    )

    # fetchall() retrieves all the rows returned by the SQL query.
    # Each row contains a table name.
    # row[0] extracts the table name from each row.
    return [row[0] for row in cursor.fetchall()]


# ---------------------------------------------------------
# FUNCTION 4: GET COLUMN DETAILS
# ---------------------------------------------------------

def get_column_details(
    connection: sqlite3.Connection,
    table_name: str
) -> list[tuple[str, str, bool]]:
    """
    Retrieves information about every column in one table.

    INPUT:
        connection - The open SQLite database connection.
        table_name - The name of the table being inspected.

    OUTPUT:
        Returns a list of tuples containing:
        1. Column name (string)
        2. Data type (string)
        3. Primary key status (Boolean: True or False)
    """

    # Escape quotation marks in table names.
    # This helps safely handle unusual table names.
    safe_name = table_name.replace('"', '""')

    # PRAGMA table_info() is an SQLite command that retrieves
    # information about the columns in a particular table.
    cursor = connection.execute(
        f'PRAGMA table_info("{safe_name}")'
    )

    # Create an empty list to store the column information.
    columns = []

    # fetchall() returns information about every column.
    # Each row contains six pieces of information.
    for _cid, name, data_type, _notnull, _default, pk_position in cursor.fetchall():

        # pk_position is 0 if the column is not a primary key.
        # It is greater than 0 if the column is a primary key.
        is_primary_key = pk_position > 0

        # Add the column name, data type and primary key status
        # as a tuple inside our columns list.
        columns.append((
            name,
            data_type or "(none)",
            is_primary_key
        ))

    # Return the completed list of column details.
    return columns


# ---------------------------------------------------------
# FUNCTION 5: ANALYZE DATABASE
# ---------------------------------------------------------

def analyze_database(
    connection: sqlite3.Connection
) -> dict[str, list[tuple[str, str, bool]]]:
    """
    Analyzes the entire database and collects its schema information.

    INPUT:
        connection - An open SQLite database connection.

    OUTPUT:
        Returns a dictionary containing table names as keys
        and their column information as values.
    """

    # Create an empty dictionary to store the database structure.
    schema = {}

    # Get all the table names by calling get_table_names().
    # This function receives the connection and returns a list.
    table_names = get_table_names(connection)

    # Loop through each table in the list.
    for table_name in table_names:

        # Call get_column_details() for the current table.
        # Store the returned column information in the dictionary.
        schema[table_name] = get_column_details(
            connection,
            table_name
        )

    # Return the completed dictionary containing all tables
    # and their column information.
    return schema


# ---------------------------------------------------------
# FUNCTION 6: GENERATE MARKDOWN
# ---------------------------------------------------------

def generate_markdown(
    schema: dict[str, list[tuple[str, str, bool]]],
    database_name: str = "database"
) -> str:
    """
    Converts the collected database information into Markdown text.

    INPUT:
        schema - The dictionary returned by analyze_database().
        database_name - The name of the database being documented.

    OUTPUT:
        Returns the completed Markdown report as a string.
    """

    # Get the current date and time for the report.
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Create a list containing the beginning of the report.
    lines = [
        f"# Data Dictionary: {database_name}",
        "",
        f"Generated by SchemaScope on {timestamp}. "
        f"Tables found: {len(schema)}.",
        ""
    ]

    # Loop through every table and its column information.
    for table_name, columns in schema.items():

        # Add the table name as a Markdown heading.
        lines.append(f"## {table_name}")
        lines.append("")

        # Prepare the column information for the Markdown table.
        # Convert True to Yes and False to an empty value.
        rows = [
            (name, data_type, "Yes" if is_pk else "")
            for name, data_type, is_pk in columns
        ]

        # Use tabulate to create a Markdown-formatted table.
        lines.append(
            tabulate(
                rows,
                headers=["Column", "Data Type", "Primary Key"],
                tablefmt="github"
            )
        )

        # Check whether the current table has a primary key.
        if not any(is_pk for _name, _type, is_pk in columns):

            # Add a warning if no primary key is found.
            lines.append("")
            lines.append("*Note: this table has no primary key.*")

        lines.append("")

    # Join all the lines together into one Markdown string.
    return "\n".join(lines)


# ---------------------------------------------------------
# FUNCTION 7: SAVE REPORT
# ---------------------------------------------------------

def save_report(report: str, output_path: str) -> None:
    """
    Saves the generated Markdown report to a file.

    INPUT:
        report - The Markdown text returned by generate_markdown().
        output_path - The location and filename for the report.

    OUTPUT:
        None. The function writes the report to a file.
    """

    # Open the output file in write mode.
    # encoding="utf-8" supports different characters.
    with open(output_path, "w", encoding="utf-8") as file:

        # Write the Markdown report into the file.
        file.write(report)


# ---------------------------------------------------------
# FUNCTION 8: MAIN
# ---------------------------------------------------------

def main() -> None:
    """
    Controls the program and calls the other functions.

    This is where the program starts and coordinates the workflow.
    """

    print("=== SchemaScope: SQLite Data Dictionary Generator ===")

    # Create the sample database for testing if it does not exist.
    create_sample_database()

    # Ask the user to enter the path to the database.
    # strip() removes extra spaces and the outside quotes
    # Windows may add when dragging a file into the terminal.
    database_path = input(
        "Enter the path to a SQLite database file: "
    ).strip().strip('"')

    # Start with no connection.
    # We use this variable so the connection can be closed later.
    connection = None

    try:

        # Open the selected database.
        connection = get_database_connection(database_path)

        # Analyze the database.
        # This calls get_table_names() and get_column_details()
        # internally and returns the schema dictionary.
        schema = analyze_database(connection)

        # Extract the database filename.
        database_name = os.path.basename(database_path)

        # Generate the Markdown report using the schema dictionary.
        report = generate_markdown(schema, database_name)

        # Create the output filename by removing the original
        # extension and adding _data_dictionary.md.
        output_path = (
            os.path.splitext(database_path)[0]
            + "_data_dictionary.md"
        )

        # Save the generated report.
        save_report(report, output_path)

        # Tell the user the operation was successful.
        print(f"Success! Documented {len(schema)} table(s).")
        print(f"Report saved to: {output_path}")

    # Handle errors such as missing files, invalid databases
    # or problems writing the report.
    except (FileNotFoundError, sqlite3.Error, OSError) as error:

        print(f"Could not create the report. {error}")

    finally:

        # Always close the database connection when finished.
        # This happens whether the program succeeds or encounters an error.
        if connection is not None:
            connection.close()


# ---------------------------------------------------------
# PROGRAM START
# ---------------------------------------------------------

# This checks whether this file is being run directly.
# If it is, call main() to start SchemaScope.
if __name__ == "__main__":
    main()

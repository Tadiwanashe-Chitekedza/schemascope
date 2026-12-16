# SchemaScope

A command-line tool that reads a SQLite database and automatically generates a **data dictionary** as a Markdown report.

Documenting a database by hand is slow and goes out of date quickly. SchemaScope inspects the database for you and lists every table, with each column's name, data type, and primary key status, so the documentation always matches the real schema.

## Example output

Running SchemaScope on the sample library database in [`examples/`](examples/) produces [`library_test_data_dictionary.md`](examples/library_test_data_dictionary.md). A short excerpt:

```markdown
## books

| Column           | Data Type   | Primary Key   |
|------------------|-------------|---------------|
| book_id          | INTEGER     | Yes           |
| title            | TEXT        |               |
| isbn             | TEXT        |               |
| publication_year | INTEGER     |               |
```

Tables with no primary key are flagged automatically in the report.

## Features

- Finds every user table in a SQLite database
- Lists each column's name, data type, and primary key status
- Warns about tables that have no primary key
- Opens the database in **read-only mode**, so it can never modify the database it documents
- Validates that the file exists and is a real SQLite database
- Saves a Markdown report next to the database file

## Requirements

- Python 3.9 or newer
- [`tabulate`](https://pypi.org/project/tabulate/)

## Installation and usage

```bash
git clone https://github.com/Tadiwanashe-Chitekedza/schemascope.git
cd schemascope
pip install -r requirements.txt
python schemascope.py
```

When prompted, enter the path to a SQLite database. To try it on the included sample:

```
Enter the path to a SQLite database file: examples/library_test.sqlite
```

The report is saved as `<database name>_data_dictionary.md` in the same folder as the database.

On first run, SchemaScope also creates a small `school.db` sample database next to the script for testing.

## How it works

| Function | Purpose |
|---|---|
| `get_database_connection()` | Opens the database read-only and checks it is valid |
| `get_table_names()` | Reads table names from `sqlite_master` |
| `get_column_details()` | Reads column info with `PRAGMA table_info` |
| `analyze_database()` | Collects the schema for every table |
| `generate_markdown()` | Builds the report using `tabulate` |
| `save_report()` | Writes the report to a `.md` file |

## Current limitations

- Only SQLite databases are supported
- Foreign keys, indexes, and row counts are not included yet
- `NOT NULL` constraints and default values are not shown yet

## Roadmap

- [ ] Foreign key relationships
- [ ] Indexes
- [ ] Row counts per table
- [ ] `NOT NULL` and default values
- [ ] Command-line argument for the database path
- [ ] Additional schema audit checks (for example, tables without primary keys or duplicate-looking tables)

## Credits

Created by **Tadiwanashe Chitekedza** and **[PARTNER NAME]** as the final project for PROG 1700 (Logic and Programming) at Nova Scotia Community College (NSCC).

## License

Released under the [MIT License](LICENSE).

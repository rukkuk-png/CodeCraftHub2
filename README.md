# CodeCraftHub

CodeCraftHub is a beginner-friendly REST API built with Python and Flask.

It helps developers track courses they want to learn. Course data is stored in a simple `courses.json` file instead of a database.

This project is designed to help beginners learn:

- REST API concepts
- HTTP methods
- JSON request and response data
- CRUD operations
- HTTP status codes
- Flask routes
- JSON file storage
- Basic statistics endpoints

---

## Features

CodeCraftHub supports:

- Create a course
- View all courses
- View a single course
- Update a course
- Delete a course
- View course statistics
- Automatically generate course IDs
- Automatically generate creation timestamps
- Store course data in `courses.json`
- Automatically create `courses.json` if it does not exist
- Validate required fields
- Validate target dates
- Validate course status values
- Return helpful JSON error messages
- Handle missing courses
- Handle JSON file read and write errors

### Valid course statuses

A course status must be one of these values:

```text
Not Started
In Progress
Completed
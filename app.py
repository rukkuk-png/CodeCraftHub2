"""
CodeCraftHub - Course Tracking REST API

This Flask application provides CRUD operations for courses and stores
course data in a local JSON file instead of using a database.
"""

from datetime import datetime
import json
import os

from flask import Flask, jsonify, request


# Create the Flask application
app = Flask(__name__)

# Store courses.json in the same directory as this app.py file
DATA_FILE = os.path.join(app.root_path, "courses.json")

# Allowed values for a course status
VALID_STATUSES = {
    "Not Started",
    "In Progress",
    "Completed",
}

# Required fields when creating or replacing a course
REQUIRED_FIELDS = {
    "name",
    "description",
    "target_date",
    "status",
}


class DataFileError(Exception):
    """Custom exception for JSON file read/write problems."""

    pass


def create_data_file_if_needed():
    """
    Create courses.json automatically if it does not already exist.

    The file starts with an empty JSON list because courses will be stored
    as a list of objects.
    """
    if not os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as file:
                json.dump([], file, indent=4)
        except OSError as error:
            raise DataFileError(
                f"Could not create the data file: {error}"
            ) from error


def read_courses():
    """
    Read and return all courses from courses.json.

    Returns:
        list: A list of course dictionaries.

    Raises:
        DataFileError: If the file cannot be read or contains invalid JSON.
    """
    create_data_file_if_needed()

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            courses = json.load(file)

    except json.JSONDecodeError as error:
        raise DataFileError(
            "The data file contains invalid JSON."
        ) from error

    except OSError as error:
        raise DataFileError(
            f"Could not read the data file: {error}"
        ) from error

    # The top-level JSON value should always be a list
    if not isinstance(courses, list):
        raise DataFileError(
            "The data file must contain a JSON list."
        )

    return courses


def write_courses(courses):
    """
    Save all courses to courses.json.

    Args:
        courses (list): The list of course dictionaries.

    Raises:
        DataFileError: If the file cannot be written.
    """
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(courses, file, indent=4)

    except OSError as error:
        raise DataFileError(
            f"Could not write to the data file: {error}"
        ) from error


def get_next_course_id(courses):
    """
    Generate the next course ID.

    IDs start at 1. Deleted IDs are not reused, which helps keep IDs
    predictable after a course has been deleted.
    """
    if not courses:
        return 1

    existing_ids = [
        course.get("id", 0)
        for course in courses
        if isinstance(course.get("id"), int)
    ]

    if not existing_ids:
        return 1

    return max(existing_ids) + 1


def validate_course_data(data, require_all_fields=True):
    """
    Validate course data received from a client.

    Args:
        data (dict): JSON data from the request body.
        require_all_fields (bool): When True, all course fields are required.
            When False, only fields included in the request are validated.

    Returns:
        str or None: An error message, or None when the data is valid.
    """
    if not isinstance(data, dict):
        return "Request body must contain a JSON object."

    # For POST and PUT, all required fields must be provided
    if require_all_fields:
        missing_fields = [
            field
            for field in REQUIRED_FIELDS
            if field not in data
            or data[field] is None
            or (
                isinstance(data[field], str)
                and not data[field].strip()
            )
        ]

        if missing_fields:
            return (
                "Missing required field(s): "
                + ", ".join(sorted(missing_fields))
            )

    # Validate only fields supplied by the client
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return "name must be a non-empty string."

    if "description" in data:
        if (
            not isinstance(data["description"], str)
            or not data["description"].strip()
        ):
            return "description must be a non-empty string."

    if "status" in data:
        if data["status"] not in VALID_STATUSES:
            return (
                "Invalid status. Status must be one of: "
                + ", ".join(sorted(VALID_STATUSES))
            )

    if "target_date" in data:
        if not isinstance(data["target_date"], str):
            return "target_date must be a string in YYYY-MM-DD format."

        try:
            # This checks both the format and whether the date is real.
            # For example, 2026-02-30 will be rejected.
            datetime.strptime(data["target_date"], "%Y-%m-%d")
        except ValueError:
            return "target_date must use the YYYY-MM-DD format."

    return None


def find_course(courses, course_id):
    """
    Find a course by its ID.

    Returns:
        dict or None: The matching course, if found.
    """
    for course in courses:
        if course.get("id") == course_id:
            return course

    return None


@app.errorhandler(DataFileError)
def handle_data_file_error(error):
    """
    Return a helpful JSON response when courses.json cannot be read
    or written.
    """
    return jsonify({
        "error": "Data file error",
        "message": str(error),
    }), 500


@app.route("/api/courses", methods=["POST"])
def create_course():
    """Add a new course."""
    data = request.get_json(silent=True)

    validation_error = validate_course_data(data)

    if validation_error:
        return jsonify({"error": validation_error}), 400

    courses = read_courses()

    new_course = {
        "id": get_next_course_id(courses),
        "name": data["name"].strip(),
        "description": data["description"].strip(),
        "target_date": data["target_date"],
        "status": data["status"],
        "created_at": datetime.utcnow().isoformat() + "Z",
    }

    courses.append(new_course)
    write_courses(courses)

    return jsonify(new_course), 201


@app.route("/api/courses", methods=["GET"])
def get_all_courses():
    """Return all courses."""
    courses = read_courses()

    return jsonify(courses), 200


@app.route("/api/courses/<int:course_id>", methods=["GET"])
def get_course(course_id):
    """Return one course by ID."""
    courses = read_courses()
    course = find_course(courses, course_id)

    if course is None:
        return jsonify({
            "error": f"Course with ID {course_id} was not found."
        }), 404

    return jsonify(course), 200

@app.route("/api/courses/stats", methods=["GET"])
def get_course_statistics():
    """
    Return statistics about all courses.

    The response includes:
    - The total number of courses
    - The number of courses in each supported status
    """
    courses = read_courses()

    # Start every status at zero so statuses with no courses
    # are still included in the response.
    courses_by_status = {
        "Not Started": 0,
        "In Progress": 0,
        "Completed": 0,
    }

    # Count each course according to its status
    for course in courses:
        status = course.get("status")

        if status in courses_by_status:
            courses_by_status[status] += 1

    return jsonify({
        "total_courses": len(courses),
        "courses_by_status": courses_by_status,
    }), 200
    
@app.route("/api/courses/<int:course_id>", methods=["PUT"])
def update_course(course_id):
    """
    Replace an existing course.

    PUT requires all editable course fields:
    name, description, target_date, and status.
    """
    data = request.get_json(silent=True)

    validation_error = validate_course_data(data)

    if validation_error:
        return jsonify({"error": validation_error}), 400

    courses = read_courses()
    course = find_course(courses, course_id)

    if course is None:
        return jsonify({
            "error": f"Course with ID {course_id} was not found."
        }), 404

    # Keep the original ID and created_at timestamp
    course["name"] = data["name"].strip()
    course["description"] = data["description"].strip()
    course["target_date"] = data["target_date"]
    course["status"] = data["status"]

    write_courses(courses)

    return jsonify(course), 200


@app.route("/api/courses/<int:course_id>", methods=["DELETE"])
def delete_course(course_id):
    """Delete a course by ID."""
    courses = read_courses()
    course = find_course(courses, course_id)

    if course is None:
        return jsonify({
            "error": f"Course with ID {course_id} was not found."
        }), 404

    courses.remove(course)
    write_courses(courses)

    return jsonify({
        "message": f"Course with ID {course_id} was deleted successfully."
    }), 200


@app.errorhandler(404)
def handle_not_found(error):
    """Return JSON instead of Flask's default HTML 404 page."""
    return jsonify({
        "error": "Endpoint not found."
    }), 404


@app.errorhandler(405)
def handle_method_not_allowed(error):
    """Return JSON when the HTTP method is not supported."""
    return jsonify({
        "error": "HTTP method not allowed for this endpoint."
    }), 405


if __name__ == "__main__":
    # Create courses.json when the application starts.
    # If creation fails, the error is displayed clearly.
    try:
        create_data_file_if_needed()
    except DataFileError as error:
        print(f"Startup error: {error}")

    # debug=True is useful while learning.
    # Turn it off for production deployments.
    print("CodeCraftHub API is starting...")
    print(f"Data will be stored in: {os.path.abspath(DATA_FILE)}")
    print("API will be available at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
from flask import Flask, jsonify, request
from flask_cors import CORS

import db

app = Flask(__name__)
CORS(app)

# Instructions:
# - Use the functions in backend/db.py in your implementation.
# - You are free to use additional data structures in your solution
# - You must define and tell your tutor one edge case you have devised and how you have addressed this


@app.route("/students")
def get_students():
    """
    Route to fetch all students from the database
    return: Array of student objects
    """
    try:
        students = db.get_all_students()
        return jsonify(students), 200
    except Exception:
        # Spec: all errors return 404 (e.g. database unavailable)
        return jsonify({"error": "Could not fetch students"}), 404


@app.route("/students", methods=["POST"])
def create_student():
    """
    Route to create a new student
    param name: The name of the student (from request body)
    param course: The course the student is enrolled in (from request body)
    param mark: The mark the student received (from request body)
    return: The created student if successful
    """
    # Read the body defensively: get_json(silent=True) returns None instead of
    # raising when the body is missing or not valid JSON.
    student_data = request.get_json(silent=True)
    if not student_data:
        return jsonify({"error": "Request body must be JSON"}), 404

    name = student_data.get("name")
    course = student_data.get("course")
    mark = student_data.get("mark")

    # name and course are required, and must be strings.
    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "name is required and must be a string"}), 404
    if not isinstance(course, str) or not course.strip():
        return jsonify({"error": "course is required and must be a string"}), 404

    # mark is optional. If omitted we store None (NULL) rather than guessing a
    # value, so it is excluded from the /stats averages. If provided, it must be
    # a valid mark (integer 0-100). See EDGE_CASE.md.
    if mark is not None and not _is_valid_mark(mark):
        return jsonify({"error": "mark must be an integer between 0 and 100"}), 404

    try:
        new_student = db.insert_student(name.strip(), course.strip(), mark)
        return jsonify(new_student), 200
    except Exception:
        return jsonify({"error": "Could not create student"}), 404


@app.route("/students/<int:student_id>", methods=["PUT"])
def update_student(student_id):
    """
    Route to update student details by id
    param name: The name of the student (from request body)
    param course: The course the student is enrolled in (from request body)
    param mark: The mark the student received (from request body)
    return: The updated student if successful
    """
    student_data = request.get_json(silent=True) or {}

    name = student_data.get("name")
    course = student_data.get("course")
    mark = student_data.get("mark")

    if name is not None and (not isinstance(name, str) or not name.strip()):
        return jsonify({"error": "name must be a non-empty string"}), 404
    if course is not None and (not isinstance(course, str) or not course.strip()):
        return jsonify({"error": "course must be a non-empty string"}), 404
    if mark is not None and not _is_valid_mark(mark):
        return jsonify({"error": "mark must be an integer between 0 and 100"}), 404

    try:
        # First fetch the student; if it does not exist, return 404.
        if db.get_student_by_id(student_id) is None:
            return jsonify({"error": "Student not found"}), 404

        # It exists, so update it. db.update_student keeps any field we pass
        # as None/"" unchanged.
        updated = db.update_student(
            student_id,
            name=name.strip() if isinstance(name, str) else None,
            course=course.strip() if isinstance(course, str) else None,
            mark=mark,
        )
        return jsonify(updated), 200
    except Exception:
        return jsonify({"error": "Could not update student"}), 404


@app.route("/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):
    """
    Route to delete student by id
    return: The deleted student
    """
    try:
        # First fetch the student; if it does not exist, return 404.
        if db.get_student_by_id(student_id) is None:
            return jsonify({"error": "Student not found"}), 404

        deleted = db.delete_student(student_id)
        return jsonify(deleted), 200
    except Exception:
        return jsonify({"error": "Could not delete student"}), 404


@app.route("/stats")
def get_stats():
    """
    Route to show the stats of all student marks
    return: An object with the stats (count, average, min, max)
    """
    try:
        students = db.get_all_students()
    except Exception:
        return jsonify({"error": "Could not compute stats"}), 404

    # Only count real integer marks; students created without a mark (None) are
    # excluded so they do not distort the average/min/max.
    marks = [s["mark"] for s in students if isinstance(s["mark"], int)]

    # Edge case: no marks yet -> avoid division-by-zero / min()/max() on empty.
    if not marks:
        return jsonify({"count": 0, "average": 0, "min": 0, "max": 0}), 200

    return jsonify({
        "count": len(marks),
        "average": round(sum(marks) / len(marks), 2),
        "min": min(marks),
        "max": max(marks),
    }), 200


def _is_valid_mark(mark):
    """A valid mark is an integer in the range 0-100 (bool is rejected)."""
    return isinstance(mark, int) and not isinstance(mark, bool) and 0 <= mark <= 100


@app.route("/")
def health():
    """Health check."""
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

# Edge Case

## 1) The edge case I identified

The `/stats` endpoint has to compute `count`, `average`, `min` and `max` over
student marks, but the spec never says what should happen when there are **no
marks to aggregate**. This actually happens in two ways:

1. **No students at all** (e.g. every student has been deleted). The list of
   marks is empty, so `sum(marks) / len(marks)` raises `ZeroDivisionError` and
   `min([])` / `max([])` raise `ValueError`.
2. **Students exist but some have no mark.** `POST /students` allows `mark` to be
   omitted, in which case it is stored as SQL `NULL` (`None` in Python). Mixing
   `None` into `min`/`max`/`sum` would crash or produce a meaningless result.

Left unhandled, `GET /stats` would return a 500 error instead of a sensible
response, which contradicts the spec's "success returns 200" convention.

## 2) How I accounted for this in my implementation

In `get_stats()` (`backend/app.py`):

- I first build the marks list while **filtering out non-integer marks**:
  `marks = [s["mark"] for s in students if isinstance(s["mark"], int)]`.
  This guarantees `None` (an un-marked student) never reaches the maths and never
  distorts the average.
- I then **guard the empty case**: if `marks` is empty I return
  `{"count": 0, "average": 0, "min": 0, "max": 0}` with status `200`, so the
  endpoint stays consistent and never divides by zero.
- Only when there is at least one real mark do I compute
  `count = len(marks)`, `average = round(sum(marks)/len(marks), 2)`,
  `min(marks)` and `max(marks)`.

Consistently, `POST /students` stores an omitted mark as `None` rather than
defaulting it to `0`, because inventing a `0` would silently pull the class
average down. Treating "no mark" as "excluded from statistics" is the more
honest behaviour, and the `/stats` filter above is what makes that safe.

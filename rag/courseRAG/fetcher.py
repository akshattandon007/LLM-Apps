"""
Fetch course data from MIT OpenCourseWare API.
"""
import logging
import time
from typing import List, Optional

import requests

from config import OCW_COURSES_URL, OCW_COURSE_DETAIL_URL, OCW_PAGE_URL
from config import FETCH_BATCH_SIZE, FETCH_TIMEOUT, MAX_COURSES
from models import Course

logger = logging.getLogger(__name__)


def fetch_course_list() -> List[dict]:
    """Fetch all available courses from the MIT OCW API."""
    courses = []
    offset = 0

    while True:
        url = f"{OCW_COURSES_URL}?limit={FETCH_BATCH_SIZE}&offset={offset}"
        logger.info("Fetching course list: offset=%d", offset)
        resp = requests.get(url, timeout=FETCH_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()

        batch = data.get("results", [])
        if not batch:
            break
        courses.extend(batch)
        offset += FETCH_BATCH_SIZE

        # Check if we've hit the cap
        if MAX_COURSES and len(courses) >= MAX_COURSES:
            courses = courses[:MAX_COURSES]
            break

        # Rate-limit politeness
        time.sleep(0.2)

    logger.info("Fetched %d courses total", len(courses))
    return courses


def fetch_course_detail(course_id: str) -> Optional[dict]:
    """Fetch detailed info for a single course."""
    url = OCW_COURSE_DETAIL_URL.format(course_id=course_id)
    try:
        resp = requests.get(url, timeout=FETCH_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        logger.warning("Failed to fetch detail for %s: %s", course_id, e)
        return None


def parse_course(raw: dict) -> Course:
    """Parse raw API response into a Course dataclass."""
    course_id = raw.get("id", raw.get("course_id", ""))
    title = raw.get("title", raw.get("name", "Unknown Course"))
    description = (
        raw.get("description")
        or raw.get("short_description")
        or raw.get("about", "")
        or ""
    )

    department = ""
    if raw.get("department_number"):
        department = raw["department_number"]
    elif raw.get("department"):
        department = raw["department"]
    elif raw.get("school"):
        department = raw["school"]

    instructors = []
    if raw.get("instructors"):
        if isinstance(raw["instructors"], list):
            instructors = [
                inst.get("name", inst.get("full_name", str(inst)))
                if isinstance(inst, dict)
                else str(inst)
                for inst in raw["instructors"]
            ]
        elif isinstance(raw["instructors"], str):
            instructors = [raw["instructors"]]

    topics = []
    if raw.get("topics"):
        topics = raw["topics"]
    elif raw.get("tags"):
        topics = raw["tags"]
    elif raw.get("subjects"):
        topics = raw["subjects"]

    level = raw.get("level", "")
    if not level and raw.get("course_level"):
        level = raw["course_level"]

    url = raw.get("url", "") or OCW_PAGE_URL.format(course_id=course_id)

    return Course(
        course_id=course_id,
        title=title,
        description=description,
        department=department,
        instructors=instructors,
        topics=topics,
        level=level,
        url=url,
    )


def fetch_all_courses() -> List[Course]:
    """Fetch and parse all available courses."""
    raw_list = fetch_course_list()
    courses = []

    for i, raw in enumerate(raw_list):
        course = parse_course(raw)
        courses.append(course)

        # Fetch detail if we only got summary
        if not course.description or len(course.description) < 50:
            detail = fetch_course_detail(course.course_id)
            if detail:
                course = parse_course(detail)
                courses[-1] = course

        if (i + 1) % 20 == 0:
            logger.info("Processed %d/%d courses", i + 1, len(raw_list))

        time.sleep(0.1)  # rate limit

    return courses

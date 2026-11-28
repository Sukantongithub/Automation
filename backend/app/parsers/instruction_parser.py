"""
Deterministic instruction parser.
Extracts schedule info and suggests task type from natural language.
No AI model is loaded here — pure regex and keyword matching.
"""
import re
from typing import Optional, Dict, Any, List
from datetime import datetime
from app.models.task import (
    TaskFrequency, TaskType, TaskSchedule, ParsedInstruction
)


# ----------------------------------------------------------------
# TIME EXTRACTION
# ----------------------------------------------------------------
def extract_time(text: str) -> Optional[str]:
    """Extract HH:MM time from text. Returns 24h format."""
    text_lower = text.lower()

    # Pattern: "8 AM", "8:30 PM", "08:00", "8:00 AM"
    patterns = [
        r'(\d{1,2}):(\d{2})\s*(am|pm)',
        r'(\d{1,2})\s*(am|pm)',
        r'(\d{2}):(\d{2})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text_lower)
        if match:
            groups = match.groups()
            if len(groups) == 3 and groups[2] in ('am', 'pm'):
                hour, minute, period = int(groups[0]), int(groups[1]), groups[2]
                if period == 'pm' and hour != 12:
                    hour += 12
                elif period == 'am' and hour == 12:
                    hour = 0
                return f"{hour:02d}:{minute:02d}"
            elif len(groups) == 2 and groups[1] in ('am', 'pm'):
                hour, period = int(groups[0]), groups[1]
                if period == 'pm' and hour != 12:
                    hour += 12
                elif period == 'am' and hour == 12:
                    hour = 0
                return f"{hour:02d}:00"
            elif len(groups) == 2:
                hour, minute = int(groups[0]), int(groups[1])
                return f"{hour:02d}:{minute:02d}"

    return "08:00"  # default


# ----------------------------------------------------------------
# FREQUENCY EXTRACTION
# ----------------------------------------------------------------
def extract_frequency(text: str) -> TaskFrequency:
    """Extract scheduling frequency from text."""
    text_lower = text.lower()

    if any(w in text_lower for w in [
        "every day", "daily", "each day", "everyday",
        "each morning", "each evening", "each night",
        "every morning", "every evening", "every night"
    ]):
        return TaskFrequency.daily

    if any(w in text_lower for w in [
        "every week", "weekly", "each week",
        "monday", "tuesday", "wednesday", "thursday",
        "friday", "saturday", "sunday"
    ]):
        return TaskFrequency.weekly

    if any(w in text_lower for w in [
        "every month", "monthly", "each month",
        "1st", "first of", "once a month"
    ]):
        return TaskFrequency.monthly

    return TaskFrequency.daily  # default


# ----------------------------------------------------------------
# DAY OF WEEK EXTRACTION
# ----------------------------------------------------------------
def extract_day_of_week(text: str) -> Optional[str]:
    """Extract day of week if mentioned."""
    days = ["monday", "tuesday", "wednesday", "thursday",
            "friday", "saturday", "sunday"]
    text_lower = text.lower()
    for day in days:
        if day in text_lower:
            return day
    return None


# ----------------------------------------------------------------
# DAY OF MONTH EXTRACTION
# ----------------------------------------------------------------
def extract_day_of_month(text: str) -> Optional[int]:
    """Extract day of month (e.g. '1st', '15th')."""
    match = re.search(r'\b(\d{1,2})(st|nd|rd|th)\b', text.lower())
    if match:
        day = int(match.group(1))
        if 1 <= day <= 31:
            return day
    return None


# ----------------------------------------------------------------
# TIMEZONE EXTRACTION
# ----------------------------------------------------------------
def extract_timezone(text: str) -> str:
    """Extract timezone hint from text."""
    tz_map = {
        "ist": "Asia/Kolkata",
        "india": "Asia/Kolkata",
        "kolkata": "Asia/Kolkata",
        "chennai": "Asia/Kolkata",
        "mumbai": "Asia/Kolkata",
        "utc": "UTC",
        "gmt": "UTC",
        "est": "America/New_York",
        "pst": "America/Los_Angeles",
    }
    text_lower = text.lower()
    for key, tz in tz_map.items():
        if key in text_lower:
            return tz
    return "Asia/Kolkata"  # default


# ----------------------------------------------------------------
# TASK TYPE SUGGESTION
# ----------------------------------------------------------------
def suggest_task_type(text: str) -> tuple[Optional[TaskType], float]:
    """
    Suggest the most likely task type from text.
    Returns (task_type, confidence).
    """
    text_lower = text.lower()

    rules = [
        (TaskType.search_jobs,
         ["job", "jobs", "career", "vacancy", "vacancies", "hiring", "recruit",
          "fresher", "developer", "engineer", "position", "opening"],
         0.9),
        (TaskType.search_and_summarize,
         ["news", "article", "industry", "trend", "update", "summarize",
          "summary", "roundup", "what's happening", "latest", "cricket",
          "sports", "weather", "stock", "price"],
         0.85),
        (TaskType.generate_recommendation,
         ["recommend", "suggest", "pick", "book", "movie", "music",
          "playlist", "outfit", "clothes", "home task", "skill", "course"],
         0.85),
        (TaskType.generate_content,
         ["lesson", "learn", "language", "quote", "fact", "tip", "motivat",
          "teach", "explain", "daily lesson", "word of the day"],
         0.85),
        (TaskType.generate_report,
         ["report", "summary report", "compile", "weekly report",
          "monthly report", "expense", "review"],
         0.80),
        (TaskType.fetch_rss,
         ["rss", "feed", "blog", "subscribe", "channel"],
         0.90),
        (TaskType.run_notebook,
         ["notebook", "kaggle", "script", "run", "execute"],
         0.75),
    ]

    for task_type, keywords, confidence in rules:
        if any(kw in text_lower for kw in keywords):
            return task_type, confidence

    return None, 0.0


# ----------------------------------------------------------------
# PARAMETER EXTRACTION
# ----------------------------------------------------------------
def extract_parameters(text: str, task_type: Optional[TaskType]) -> Dict[str, Any]:
    """Extract task-specific parameters from text."""
    params: Dict[str, Any] = {}
    text_lower = text.lower()

    # Extract number limit (top 10, find 5, etc.)
    limit_match = re.search(r'\b(top|find|get|fetch|show|send me)\s+(\d+)\b', text_lower)
    if limit_match:
        params["limit"] = int(limit_match.group(2))
    else:
        params["limit"] = 10

    # Location
    locations = [
        "chennai", "mumbai", "bangalore", "bengaluru", "delhi",
        "hyderabad", "pune", "kolkata", "india", "remote"
    ]
    for loc in locations:
        if loc in text_lower:
            params["location"] = loc.capitalize()
            break

    # Experience level
    if any(w in text_lower for w in ["fresher", "entry level", "0-1", "junior"]):
        params["experience"] = "fresher"
    elif any(w in text_lower for w in ["senior", "experienced", "5+ year"]):
        params["experience"] = "senior"
    elif any(w in text_lower for w in ["mid", "2-4 year", "3+ year"]):
        params["experience"] = "mid"

    # Topic / subject (last resort — use original instruction as topic)
    params["topic"] = text[:200]

    return params


# ----------------------------------------------------------------
# TASK NAME GENERATION
# ----------------------------------------------------------------
def generate_task_name(text: str, task_type: Optional[TaskType], frequency: TaskFrequency) -> str:
    """Generate a readable task name from the instruction."""
    freq_prefix = {
        TaskFrequency.daily: "Daily",
        TaskFrequency.weekly: "Weekly",
        TaskFrequency.monthly: "Monthly",
        TaskFrequency.once: "One-time",
    }.get(frequency, "Scheduled")

    type_suffix = {
        TaskType.search_jobs: "Job Search",
        TaskType.search_and_summarize: "News Summary",
        TaskType.generate_content: "Content",
        TaskType.generate_recommendation: "Recommendations",
        TaskType.generate_report: "Report",
        TaskType.fetch_rss: "RSS Summary",
        TaskType.run_notebook: "Notebook Run",
        TaskType.process_dataset: "Dataset Processing",
        TaskType.train_model: "Model Training",
    }

    if task_type and task_type in type_suffix:
        return f"{freq_prefix} {type_suffix[task_type]}"

    # Fallback: use first 5 words of instruction
    words = text.strip().split()[:5]
    return f"{freq_prefix} — {' '.join(words)}..."


# ----------------------------------------------------------------
# MAIN PARSER
# ----------------------------------------------------------------
def parse_instruction(instruction: str) -> ParsedInstruction:
    """
    Main deterministic parser.
    Takes natural language instruction, returns ParsedInstruction.
    No AI model is used here.
    """
    warnings: List[str] = []

    # Extract components
    time_str    = extract_time(instruction)
    frequency   = extract_frequency(instruction)
    day_of_week = extract_day_of_week(instruction)
    day_month   = extract_day_of_month(instruction)
    timezone    = extract_timezone(instruction)
    task_type, confidence = suggest_task_type(instruction)
    parameters  = extract_parameters(instruction, task_type)
    task_name   = generate_task_name(instruction, task_type, frequency)

    # Build schedule
    schedule = TaskSchedule(
        frequency=frequency,
        time=time_str,
        timezone=timezone,
        day_of_week=day_of_week if frequency == TaskFrequency.weekly else None,
        day_of_month=day_month if frequency == TaskFrequency.monthly else None,
    )

    # Warnings
    if confidence < 0.5:
        warnings.append(
            "Could not confidently identify task type. "
            "Please select the correct type below."
        )
    if frequency == TaskFrequency.daily and day_of_week:
        warnings.append(
            f"Found day '{day_of_week}' but also detected daily frequency. "
            "Please confirm the schedule."
        )

    return ParsedInstruction(
        task_name=task_name,
        suggested_task_type=task_type,
        schedule=schedule,
        parameters=parameters,
        confidence=confidence,
        warnings=warnings,
    )

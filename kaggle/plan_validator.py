"""
Strict JSON schema validator for Qwen3-4B generated task plans.
- Allows ONLY approved task handlers
- Rejects arbitrary code or unknown handlers
- Supports up to 3 retry attempts with error feedback
"""
import json
import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from pydantic import BaseModel, Field, ValidationError, field_validator

from model_loader import generate_text

logger = logging.getLogger(__name__)

APPROVED_HANDLERS = {
    "search_jobs",
    "search_and_summarize",
    "generate_content",
    "generate_recommendation",
    "generate_report",
    "fetch_rss",
    "process_dataset",
    "train_model",
    "run_notebook",
}


class ExecutionPlan(BaseModel):
    task_name: str = Field(..., min_length=1, max_length=200)
    task_type: str
    can_execute_safely: bool = True
    reason_if_unsafe: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    steps: List[str] = Field(default_factory=list)

    @field_validator("task_type")
    @classmethod
    def validate_task_type(cls, v: str) -> str:
        if v not in APPROVED_HANDLERS and v != "unsupported":
            raise ValueError(
                f"Task type '{v}' is not in approved handlers: {sorted(APPROVED_HANDLERS)}"
            )
        return v


def _extract_json_block(text: str) -> str:
    """Extract raw JSON even if the model wraps it in markdown code fences."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    brace_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if brace_match:
        return brace_match.group(1).strip()
    return cleaned


def build_planner_prompt(task: Dict[str, Any], error_feedback: Optional[str] = None) -> str:
    approved_list = ", ".join(sorted(APPROVED_HANDLERS))
    feedback_section = ""
    if error_feedback:
        feedback_section = (
            f"\nPREVIOUS ATTEMPT FAILED WITH ERROR:\n{error_feedback}\n"
            "Fix the JSON structure and respond with valid raw JSON only.\n"
        )

    return f"""You are a strict JSON task planner.
Convert the user task below into a validated execution plan.
Output RAW JSON ONLY. No markdown, no explanations, no extra text.

Approved task handlers: [{approved_list}]

SECURITY RULES:
1. Never output Python code or shell commands.
2. Only choose a task_type from the approved handlers list above.
3. If the task cannot be safely fulfilled by any approved handler, set "task_type": "unsupported", "can_execute_safely": false, and explain why in "reason_if_unsafe".

Task record:
- Instruction: {task.get("instruction", "")}
- Suggested task_name: {task.get("task_name", "")}
- Suggested task_type: {task.get("task_type", "")}
- Existing parameters: {json.dumps(task.get("parameters", {}))}
{feedback_section}
Required JSON schema:
{{
  "task_name": "string",
  "task_type": "one of the approved handlers or 'unsupported'",
  "can_execute_safely": true,
  "reason_if_unsafe": null,
  "parameters": {{
    "topic": "string",
    "query": "string (search query if applicable)",
    "location": "string or null",
    "experience": "string or null",
    "limit": 10,
    "output_format": "summary | list | report"
  }},
  "steps": ["step 1", "step 2"]
}}"""


def plan_and_validate_task(
    model: Any,
    tokenizer: Any,
    task: Dict[str, Any],
    max_retries: int = 3,
) -> Tuple[Optional[ExecutionPlan], List[str]]:
    """
    Generate and validate a structured ExecutionPlan using Qwen3-4B.
    Retries up to `max_retries` times with error feedback on malformed JSON.
    """
    logs: List[str] = []
    last_error: Optional[str] = None

    for attempt in range(1, max_retries + 1):
        logs.append(f"[Planner] Attempt {attempt}/{max_retries} — generating JSON plan...")
        prompt = build_planner_prompt(task, error_feedback=last_error)

        output = generate_text(
            model=model,
            tokenizer=tokenizer,
            prompt=prompt,
            enable_thinking=False,
            max_new_tokens=512,
        )
        raw_json = _extract_json_block(output["response"])

        try:
            parsed_dict = json.loads(raw_json)
            plan = ExecutionPlan(**parsed_dict)

            # Enforce original task limit if provided in task parameters
            orig_limit = task.get("parameters", {}).get("limit")
            if isinstance(orig_limit, int) and orig_limit > 0:
                plan.parameters["limit"] = orig_limit

            logs.append(f"[Planner] Plan validated: task_type={plan.task_type}, safe={plan.can_execute_safely}")
            return plan, logs

        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            last_error = str(exc)
            logs.append(f"[Planner] Attempt {attempt} failed validation: {last_error}")
            logger.warning(f"Plan validation error on attempt {attempt}: {last_error}")

    logs.append("[Planner] All planning attempts failed JSON validation.")
    return None, logs

"""
LLM helpers — structured output with automatic fallback.

CONCEPT: Retries + graceful degradation
  1) Try .with_structured_output(Pydantic) — best when model supports tool/schema mode
  2) Fall back to JSON mode + manual Pydantic validation
  Real agents need this because models/providers behave differently.

Used by: planner_node, validate_node, report_node
"""

import json
import logging
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def invoke_structured(
    llm: BaseChatModel,
    schema: type[T],
    system_prompt: str,
    user_prompt: str,
    max_retries: int = 2,
) -> T:
    """
    Call LLM and guarantee a validated Pydantic object.

    Why not plain llm.invoke()? Free text is hard to parse reliably in a pipeline.
    """
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        # Path A: native structured output (LangChain binds schema to model)
        try:
            structured_llm = llm.with_structured_output(schema)
            result = structured_llm.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            )
            if isinstance(result, schema):
                return result
            if isinstance(result, dict):
                return schema.model_validate(result)
        except Exception as exc:
            last_error = exc
            logger.debug("Structured output attempt %d failed: %s", attempt + 1, exc)

        # Path B: JSON string + Pydantic validate (works on more models)
        try:
            json_llm = llm.bind(response_format={"type": "json_object"})
            response = json_llm.invoke(
                [
                    SystemMessage(
                        content=(
                            f"{system_prompt}\n\n"
                            f"Respond with valid JSON matching this schema: {schema.model_json_schema()}"
                        )
                    ),
                    HumanMessage(content=user_prompt),
                ]
            )
            content = response.content
            if isinstance(content, str):
                data = json.loads(content)
                return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError, Exception) as exc:
            last_error = exc
            logger.debug("JSON fallback attempt %d failed: %s", attempt + 1, exc)

    raise RuntimeError(
        f"Failed to get structured output for {schema.__name__}: {last_error}"
    ) from last_error

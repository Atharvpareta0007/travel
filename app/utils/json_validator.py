from typing import Any, Callable, Type
from pydantic import ValidationError
import time
from loguru import logger

def validate_with_retry(schema: Type, data: Any, max_retries: int = 3, correction_fn: Callable = None) -> Any:
    """
    Validate data against a Pydantic schema, auto-retry with corrections if invalid.
    :param schema: Pydantic schema class
    :param data: JSON-like data
    :param max_retries: Number of retries
    :param correction_fn: Optional function to auto-correct data
    :return: Validated object
    """
    for attempt in range(max_retries):
        try:
            return schema.parse_obj(data)
        except ValidationError as e:
            logger.warning(f"Validation failed: {e.errors()}")
            if correction_fn:
                data = correction_fn(data, e)
            else:
                logger.info("No correction function provided, aborting.")
                raise
        time.sleep(0.5)
    raise ValidationError(f"Failed after {max_retries} retries.")

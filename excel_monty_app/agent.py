import re
import asyncio
from .llm_client import call_llm
from .monty_runner import run_monty_code

SYSTEM_PROMPT = """
You are an expert data analyst. You have access to a Python environment to analyze an Excel file.
The file path is available in the variable `filepath`.

You have access to the following async functions (you must await them):
- `get_excel_info(filepath)`: Returns columns, row count, types.
- `get_head(filepath, n=5)`: Returns first n rows.
- `get_column_stats(filepath, column)`: Returns statistics for a numeric column.
- `get_unique_values(filepath, column)`: Returns unique values for a categorical column.
- `get_all_data(filepath)`: Returns all rows (use carefully for large files).

Plan your analysis step-by-step.
1. Always start by inspecting the file structure (columns, types).
2. Then query relevant data.
3. Finally answer the user's question.

Output your Python code in a markdown block like this:
```python
info = await get_excel_info(filepath)
print(info)
```

If you have the final answer, output it directly without code blocks.
"""

async def run_agent(filepath: str, user_question: str):
    """
    Generator that yields logs/events as the agent runs.
    Events are dicts: {"type": "log" | "code" | "result" | "answer", "content": ...}
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"The file is at {filepath}. Question: {user_question}"}
    ]

    yield {"type": "log", "content": f"Starting analysis for: {user_question}"}

    step = 0
    max_steps = 10

    while step < max_steps:
        step += 1
        yield {"type": "log", "content": f"Thinking (Step {step})..."}

        # Call LLM
        response_text = await call_llm(messages)
        if not response_text:
            yield {"type": "error", "content": "Failed to get response from LLM."}
            break

        # Check for code block
        code_match = re.search(r"```python(.*?)```", response_text, re.DOTALL)

        if code_match:
            code = code_match.group(1).strip()
            yield {"type": "code", "content": code}

            # Execute code
            yield {"type": "log", "content": "Executing code..."}
            execution_result = await run_monty_code(code, filepath)

            result_str = str(execution_result)
            yield {"type": "result", "content": result_str}

            # Add to history
            messages.append({"role": "assistant", "content": response_text})
            messages.append({"role": "user", "content": f"Execution Output: {result_str}"})
        else:
            # No code, assume final answer or clarification
            yield {"type": "answer", "content": response_text}
            messages.append({"role": "assistant", "content": response_text})
            break

    if step >= max_steps:
        yield {"type": "log", "content": "Max steps reached. Stopping."}

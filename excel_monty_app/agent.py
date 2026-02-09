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

CRITICAL: The environment returns the value of the last expression.
DO NOT use `print()`.
DO NOT use `print()`.
DO NOT use `print()`.
Instead, simply place the variable you want to inspect at the end of the code block.

Example:
```python
info = await get_excel_info(filepath)
info
```

If you have the final answer, output it directly without code blocks.

Note: The LLM model might sometimes try to use tool calls. IGNORE tool calling syntax. ALWAYS use python code blocks.
"""

async def run_agent(filepath: str, user_question: str):
    """
    Generator that yields logs/events as the agent runs.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"The file is at {filepath}. Question: {user_question}"}
    ]

    yield {"type": "log", "content": f"Starting analysis for: {user_question}"}

    step = 0
    max_steps = 10

    tool_call_regex = r"<\|tool_calls_section_begin\|>"

    while step < max_steps:
        step += 1
        yield {"type": "log", "content": f"Thinking (Step {step})..."}

        # Call LLM
        response_text = await call_llm(messages)
        if not response_text or response_text.startswith("Error"):
            yield {"type": "error", "content": f"LLM Error: {response_text}"}
            break

        # Check for tool call artifacts
        if re.search(tool_call_regex, response_text):
             yield {"type": "log", "content": "Model attempted to use tool calls. Retrying with instruction to use Python blocks."}
             match = re.search(r'"code": "(.*?)"', response_text)
             if match:
                 code = match.group(1).replace("\\n", "\n")
                 response_text = f"```python\n{code}\n```"
             else:
                 messages.append({"role": "assistant", "content": response_text})
                 messages.append({"role": "user", "content": "Please generate Python code inside ```python ... ``` blocks. Do not use tool calling syntax. Do not use print(). Return the value at the end."})
                 continue

        # Check for code block
        code_match = re.search(r"```python(.*?)```", response_text, re.DOTALL)

        if code_match:
            code = code_match.group(1).strip()

            # --- AGGRESSIVE CLEANING ---

            # 1. Replace "print(x)" with "x"
            # Handle simple cases: print(var)
            code = re.sub(r'print\(([^)]+)\)', r'\1', code)

            # 2. Fix missing newlines between statements if needed
            # Look for pattern: ) var
            # code = re.sub(r'\)\s+([a-zA-Z_])', r')\n\1', code)

            # 3. Ensure each statement is on a new line (simple heuristic)
            lines = code.split('\n')
            cleaned_lines = []
            for line in lines:
                # If line has multiple statements (e.g., "x=1 y=2" or "x=1; y=2")
                # Python syntax requires ; or \n
                # If we see "await foo() bar", that's likely an error.

                # Replace semicolons with newlines
                line = line.replace(';', '\n')

                # Try to split by " " if it looks like two statements
                # This is risky, but the error "Simple statements must be separated..." suggests "cmd1 cmd2"
                # Let's just trust replace(';', '\n') for now and the previous print sub.

                cleaned_lines.extend(line.split('\n'))

            code = "\n".join(cleaned_lines)

            yield {"type": "code", "content": code}

            # Execute code
            yield {"type": "log", "content": "Executing code..."}
            execution_result = await run_monty_code(code, filepath)

            result_str = str(execution_result)
            yield {"type": "result", "content": result_str}

            # Add to history
            messages.append({"role": "assistant", "content": response_text})
            messages.append({"role": "user", "content": f"Execution Output: {result_str}"})

            # Heuristic: If result is None, warn the agent
            if execution_result is None:
                 messages.append({"role": "user", "content": "The previous code returned None. Did you use print()? Remember to end the block with the expression you want to inspect."})

        else:
            # No code, assume final answer or clarification
            yield {"type": "answer", "content": response_text}
            messages.append({"role": "assistant", "content": response_text})
            break

    if step >= max_steps:
        yield {"type": "log", "content": "Max steps reached. Stopping."}

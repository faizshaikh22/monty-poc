import pydantic_monty
from typing import Any, Dict, List
import asyncio
from . import excel_ops

TYPE_DEFINITIONS = '''
from typing import Any, Dict, List

filepath: str = ''

async def get_excel_info(filepath: str) -> Dict[str, Any]:
    """Returns basic info about the excel file: columns, shape, dtypes."""
    ...

async def get_head(filepath: str, n: int = 5) -> List[Dict[str, Any]]:
    """Returns the first n rows as a list of dictionaries."""
    ...

async def get_column_stats(filepath: str, column: str) -> Dict[str, Any]:
    """Returns descriptive statistics for a specific column."""
    ...

async def get_unique_values(filepath: str, column: str) -> List[Any]:
    """Returns unique values for a column."""
    ...

async def get_all_data(filepath: str) -> List[Dict[str, Any]]:
    """Returns all data."""
    ...
'''

EXTERNAL_FUNCTIONS = {
    'get_excel_info': excel_ops.get_excel_info,
    'get_head': excel_ops.get_head,
    'get_column_stats': excel_ops.get_column_stats,
    'get_unique_values': excel_ops.get_unique_values,
    'get_all_data': excel_ops.get_all_data,
}

async def run_monty_code(code: str, filepath: str) -> Any:
    """
    Executes the given python code in a sandboxed Monty environment.
    The code has access to the excel operations via `filepath`.
    """

    try:
        # Wrap the code in an async function to allow await usage if needed?
        # Monty supports top-level await if configured? Or is it implicit in async run?
        # The example shows top level await in `code`.
        # However, the type checker needs to know `filepath` exists.

        m = pydantic_monty.Monty(
            code,
            inputs=['filepath'],
            external_functions=list(EXTERNAL_FUNCTIONS.keys()),
            script_name='analysis.py',
            type_check=True,
            type_check_stubs=TYPE_DEFINITIONS,
        )

        output = await pydantic_monty.run_monty_async(
            m,
            inputs={'filepath': filepath},
            external_functions=EXTERNAL_FUNCTIONS,
        )
        return output
    except Exception as e:
        # Return the error string so the LLM can see it
        return f"Error executing code: {str(e)}"

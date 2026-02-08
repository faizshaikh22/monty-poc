import pandas as pd
import json
import asyncio

async def get_excel_info(filepath: str) -> dict:
    """Returns basic info about the excel file: columns, shape, dtypes."""
    try:
        df = pd.read_excel(filepath)
        return {
            "columns": df.columns.tolist(),
            "row_count": len(df),
            "column_count": len(df.columns),
            "dtypes": df.dtypes.astype(str).to_dict()
        }
    except Exception as e:
        return {"error": str(e)}

async def get_head(filepath: str, n: int = 5) -> list[dict]:
    """Returns the first n rows as a list of dictionaries."""
    try:
        df = pd.read_excel(filepath)
        return df.head(n).to_dict(orient='records')
    except Exception as e:
        return [{"error": str(e)}]

async def get_column_stats(filepath: str, column: str) -> dict:
    """Returns descriptive statistics for a specific column."""
    try:
        df = pd.read_excel(filepath)
        if column not in df.columns:
            return {"error": f"Column '{column}' not found"}

        desc = df[column].describe()
        return desc.to_dict()
    except Exception as e:
        return {"error": str(e)}

async def get_unique_values(filepath: str, column: str) -> list:
    """Returns unique values for a column."""
    try:
        df = pd.read_excel(filepath)
        if column not in df.columns:
            return []
        return df[column].unique().tolist()
    except Exception as e:
        return [str(e)]

async def get_all_data(filepath: str) -> list[dict]:
    """Returns all data. Use with caution."""
    try:
        df = pd.read_excel(filepath)
        return df.to_dict(orient='records')
    except Exception as e:
        return [{"error": str(e)}]

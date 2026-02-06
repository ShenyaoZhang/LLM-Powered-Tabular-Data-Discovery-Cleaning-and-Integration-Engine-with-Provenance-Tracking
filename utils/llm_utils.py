"""
LLM utility functions for the data integration pipeline.
"""
from typing import List, Dict, Any, Optional
import json
import re


def create_dataset_description_prompt(
    table_name: str,
    column_names: List[str],
    column_types: Dict[str, str],
    sample_rows: List[Dict[str, Any]],
    statistics: Optional[Dict[str, Any]] = None
) -> str:
    """
    Create a prompt for generating dataset descriptions.
    """
    prompt = f"""You are a data analyst examining a dataset called "{table_name}".

Column Information:
"""
    for col in column_names:
        col_type = column_types.get(col, 'unknown')
        prompt += f"- {col} ({col_type})\n"
    
    prompt += f"\nSample Data (first few rows):\n"
    prompt += json.dumps(sample_rows[:3], indent=2)
    
    if statistics:
        prompt += f"\n\nDataset Statistics:\n"
        prompt += f"- Total Rows: {statistics.get('row_count', 'unknown')}\n"
        prompt += f"- Total Columns: {statistics.get('column_count', 'unknown')}\n"
    
    prompt += """

Based on this information, provide:
1. A concise description (2-3 sentences) of what this dataset represents
2. What kind of analysis or business questions this data could answer

Keep your response clear and professional."""
    
    return prompt


def create_column_description_prompt(
    column_name: str,
    data_type: str,
    sample_values: List[Any],
    statistics: Optional[Dict[str, Any]] = None
) -> str:
    """
    Create a prompt for generating column descriptions.
    """
    prompt = f"""Describe the meaning and purpose of a data column.

Column Name: {column_name}
Data Type: {data_type}
Sample Values: {sample_values[:10]}
"""
    
    if statistics:
        prompt += f"\nStatistics:\n"
        prompt += f"- Unique Values: {statistics.get('unique_count', 'unknown')}\n"
        prompt += f"- Missing Values: {statistics.get('missing_count', 'unknown')}\n"
    
    prompt += """\nProvide a brief (1-2 sentences) explanation of what this column likely represents and what information it contains."""
    
    return prompt


def create_semantic_type_prompt(
    column_name: str,
    sample_values: List[Any]
) -> str:
    """
    Create a prompt for semantic type classification.
    """
    semantic_types = [
        "DATE",
        "TIME",
        "DATETIME",
        "LOCATION",
        "ADDRESS",
        "CITY",
        "STATE",
        "COUNTRY",
        "ZIP_CODE",
        "LATITUDE",
        "LONGITUDE",
        "PERSON_NAME",
        "ORGANIZATION",
        "EMAIL",
        "PHONE",
        "URL",
        "ID",
        "CATEGORY",
        "NUMERIC_MEASURE",
        "CURRENCY",
        "PERCENTAGE",
        "TEXT",
        "BOOLEAN",
        "OTHER"
    ]
    
    prompt = f"""Classify the semantic type of this column.

Column Name: {column_name}
Sample Values: {sample_values[:10]}

Available Semantic Types:
{', '.join(semantic_types)}

Respond with ONLY the most appropriate semantic type from the list above. No explanation needed."""
    
    return prompt


def create_join_suggestion_prompt(
    table1_name: str,
    table1_columns: List[str],
    table2_name: str,
    table2_columns: List[str],
    column_samples: Dict[str, List[Any]]
) -> str:
    """
    Create a prompt for suggesting joins between tables.
    """
    prompt = f"""Analyze these two tables and suggest potential join columns.

Table 1: {table1_name}
Columns: {', '.join(table1_columns)}

Table 2: {table2_name}
Columns: {', '.join(table2_columns)}

Sample values for key columns:
"""
    
    for col, samples in list(column_samples.items())[:6]:
        prompt += f"\n{col}: {samples[:5]}"
    
    prompt += """

Based on column names and sample values, suggest:
1. Which columns from Table 1 and Table 2 could be used to join these tables
2. What type of join would be most appropriate (inner, left, right, full)
3. Confidence level (high, medium, low)

Format your response as:
JOIN: table1.column = table2.column
TYPE: [join_type]
CONFIDENCE: [confidence_level]
REASON: [brief explanation]"""
    
    return prompt


def parse_llm_response(response: str, response_type: str = "description") -> Any:
    """
    Parse LLM response based on type.
    """
    response = response.strip()
    
    if response_type == "semantic_type":
        # Extract just the semantic type
        lines = response.split('\n')
        for line in lines:
            line = line.strip().upper()
            if line and not line.startswith('#'):
                return line
        return "OTHER"
    
    elif response_type == "join_suggestion":
        # Parse join suggestion
        join_info = {
            'join_columns': None,
            'join_type': 'inner',
            'confidence': 'low',
            'reason': ''
        }
        
        for line in response.split('\n'):
            line = line.strip()
            if line.startswith('JOIN:'):
                join_info['join_columns'] = line.replace('JOIN:', '').strip()
            elif line.startswith('TYPE:'):
                join_info['join_type'] = line.replace('TYPE:', '').strip().lower()
            elif line.startswith('CONFIDENCE:'):
                join_info['confidence'] = line.replace('CONFIDENCE:', '').strip().lower()
            elif line.startswith('REASON:'):
                join_info['reason'] = line.replace('REASON:', '').strip()
        
        return join_info
    
    else:
        # Return as-is for descriptions
        return response


def batch_prompts(prompts: List[str], batch_size: int = 5) -> List[List[str]]:
    """
    Split prompts into batches for processing.
    """
    return [prompts[i:i + batch_size] for i in range(0, len(prompts), batch_size)]


def truncate_for_context(text: str, max_tokens: int = 500) -> str:
    """
    Truncate text to fit within token limit (rough approximation).
    """
    # Rough estimate: 1 token ≈ 4 characters
    max_chars = max_tokens * 4
    if len(text) <= max_chars:
        return text
    
    return text[:max_chars] + "..."


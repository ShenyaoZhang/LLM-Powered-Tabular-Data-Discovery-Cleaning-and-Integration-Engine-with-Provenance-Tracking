"""
Utility helper functions for the data integration pipeline.
"""
import os
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime


def normalize_column_name(col_name: str) -> str:
    """
    Normalize column names to a standard format.
    - Convert to lowercase
    - Replace spaces and special chars with underscores
    - Remove consecutive underscores
    """
    # Convert to lowercase
    normalized = col_name.lower()
    # Replace spaces and special characters with underscores
    normalized = re.sub(r'[^a-z0-9]+', '_', normalized)
    # Remove leading/trailing underscores
    normalized = normalized.strip('_')
    # Remove consecutive underscores
    normalized = re.sub(r'_+', '_', normalized)
    return normalized


def infer_data_type(series: pd.Series) -> str:
    """
    Infer the semantic data type of a pandas Series.
    """
    # Check for numeric types
    if pd.api.types.is_numeric_dtype(series):
        if pd.api.types.is_integer_dtype(series):
            return 'integer'
        return 'float'
    
    # Check for datetime
    if pd.api.types.is_datetime64_any_dtype(series):
        return 'datetime'
    
    # For object types, try to infer more specific types
    if pd.api.types.is_object_dtype(series):
        # Try parsing as datetime
        non_null = series.dropna()
        if len(non_null) == 0:
            return 'unknown'
        
        # Sample a few values
        sample = non_null.head(min(100, len(non_null)))
        
        # Check if it looks like dates
        try:
            pd.to_datetime(sample, errors='coerce')
            if sample.notna().sum() / len(sample) > 0.8:
                return 'datetime_string'
        except:
            pass
        
        return 'string'
    
    return 'unknown'


def detect_file_encoding(file_path: str) -> str:
    """
    Detect the encoding of a text file.
    """
    import chardet
    
    with open(file_path, 'rb') as f:
        result = chardet.detect(f.read(10000))
    
    return result.get('encoding', 'utf-8')


def safe_json_serialize(obj: Any) -> Any:
    """
    Safely serialize objects to JSON-compatible format.
    """
    if isinstance(obj, (np.integer, np.floating)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    elif pd.isna(obj):
        return None
    return obj


def get_sample_values(series: pd.Series, n: int = 5) -> List[Any]:
    """
    Get sample values from a series, excluding nulls.
    """
    non_null = series.dropna()
    if len(non_null) == 0:
        return []
    
    # Get unique values if possible
    unique_vals = non_null.unique()
    if len(unique_vals) <= n:
        return [safe_json_serialize(v) for v in unique_vals[:n]]
    
    # Otherwise, sample
    sample = non_null.sample(min(n, len(non_null))).tolist()
    return [safe_json_serialize(v) for v in sample]


def calculate_cardinality(series: pd.Series) -> Dict[str, Any]:
    """
    Calculate cardinality metrics for a series.
    """
    total = len(series)
    unique = series.nunique()
    
    return {
        'total_count': int(total),
        'unique_count': int(unique),
        'cardinality_ratio': round(unique / total if total > 0 else 0, 4),
        'is_unique': unique == total and total > 0
    }


def detect_potential_id_column(series: pd.Series, column_name: str) -> bool:
    """
    Detect if a column is likely an ID column.
    """
    # Check column name
    name_patterns = ['id', 'key', 'code', 'number', 'no']
    if any(pattern in column_name.lower() for pattern in name_patterns):
        # Check if values are unique or mostly unique
        cardinality = calculate_cardinality(series)
        if cardinality['cardinality_ratio'] > 0.95:
            return True
    
    return False


def create_directory_structure(base_path: str, subdirs: List[str]) -> None:
    """
    Create directory structure if it doesn't exist.
    """
    base = Path(base_path)
    base.mkdir(parents=True, exist_ok=True)
    
    for subdir in subdirs:
        (base / subdir).mkdir(parents=True, exist_ok=True)


def load_config(config_path: str) -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    """
    import yaml
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    return config


def save_json(data: Dict[str, Any], file_path: str) -> None:
    """
    Save data to JSON file with pretty printing.
    """
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2, default=safe_json_serialize)


def load_json(file_path: str) -> Dict[str, Any]:
    """
    Load data from JSON file.
    """
    with open(file_path, 'r') as f:
        return json.load(f)


def format_bytes(bytes_size: int) -> str:
    """
    Format bytes to human-readable format.
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} PB"


def get_dataframe_memory_usage(df: pd.DataFrame) -> str:
    """
    Get memory usage of a DataFrame in human-readable format.
    """
    memory_bytes = df.memory_usage(deep=True).sum()
    return format_bytes(memory_bytes)


"""
Data Ingestion Module
Handles loading of CSV, JSON, and XLSX files with automatic format detection.
"""
import os
import pandas as pd
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging

from utils.helpers import (
    normalize_column_name,
    detect_file_encoding,
    format_bytes
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataIngestionEngine:
    """
    Handles ingestion of heterogeneous tabular data files.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.loaded_datasets = {}
        self.ingestion_metadata = {}
    
    def detect_file_format(self, file_path: str) -> str:
        """
        Detect file format based on extension.
        """
        suffix = Path(file_path).suffix.lower()
        
        format_map = {
            '.csv': 'csv',
            '.json': 'json',
            '.jsonl': 'jsonl',
            '.xlsx': 'excel',
            '.xls': 'excel',
            '.parquet': 'parquet'
        }
        
        return format_map.get(suffix, 'unknown')
    
    def load_csv(self, file_path: str) -> pd.DataFrame:
        """
        Load CSV file with encoding detection.
        """
        try:
            # Try UTF-8 first
            df = pd.read_csv(file_path, encoding='utf-8')
        except UnicodeDecodeError:
            # Detect encoding
            encoding = detect_file_encoding(file_path)
            logger.info(f"Detected encoding: {encoding}")
            df = pd.read_csv(file_path, encoding=encoding)
        except Exception as e:
            logger.error(f"Error loading CSV {file_path}: {e}")
            raise
        
        return df
    
    def load_json(self, file_path: str) -> pd.DataFrame:
        """
        Load JSON file. Handles both JSON array and JSON Lines format.
        """
        try:
            # Try as JSON array first
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, list):
                df = pd.DataFrame(data)
            elif isinstance(data, dict):
                # If it's a dict, try to convert to DataFrame
                df = pd.DataFrame([data])
            else:
                raise ValueError("Unsupported JSON structure")
            
        except json.JSONDecodeError:
            # Try JSON Lines format
            df = pd.read_json(file_path, lines=True)
        
        return df
    
    def load_excel(self, file_path: str) -> Dict[str, pd.DataFrame]:
        """
        Load Excel file. Returns dict with sheet names as keys.
        """
        excel_file = pd.ExcelFile(file_path)
        sheets = {}
        
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            sheets[sheet_name] = df
        
        return sheets
    
    def standardize_dataframe(self, df: pd.DataFrame, source_name: str) -> pd.DataFrame:
        """
        Standardize DataFrame:
        - Normalize column names
        - Add metadata columns
        """
        # Create a copy
        df_standardized = df.copy()
        
        # Normalize column names
        column_mapping = {col: normalize_column_name(col) for col in df.columns}
        df_standardized.rename(columns=column_mapping, inplace=True)
        
        # Add source tracking column
        df_standardized['_source_file'] = source_name
        df_standardized['_ingestion_timestamp'] = datetime.now()
        
        return df_standardized
    
    def load_file(self, file_path: str) -> Tuple[str, pd.DataFrame]:
        """
        Load a single file and return (dataset_name, dataframe).
        """
        file_name = Path(file_path).stem
        file_format = self.detect_file_format(file_path)
        
        logger.info(f"Loading {file_name} ({file_format})")
        
        if file_format == 'csv':
            df = self.load_csv(file_path)
            df_standardized = self.standardize_dataframe(df, file_name)
            return file_name, df_standardized
        
        elif file_format == 'json' or file_format == 'jsonl':
            df = self.load_json(file_path)
            df_standardized = self.standardize_dataframe(df, file_name)
            return file_name, df_standardized
        
        elif file_format == 'excel':
            sheets = self.load_excel(file_path)
            # For Excel files with multiple sheets, return first sheet
            # or combine them based on config
            if len(sheets) == 1:
                sheet_name, df = list(sheets.items())[0]
                df_standardized = self.standardize_dataframe(df, f"{file_name}_{sheet_name}")
                return f"{file_name}_{sheet_name}", df_standardized
            else:
                # Return first non-empty sheet
                for sheet_name, df in sheets.items():
                    if not df.empty:
                        df_standardized = self.standardize_dataframe(df, f"{file_name}_{sheet_name}")
                        return f"{file_name}_{sheet_name}", df_standardized
        
        elif file_format == 'parquet':
            df = pd.read_parquet(file_path)
            df_standardized = self.standardize_dataframe(df, file_name)
            return file_name, df_standardized
        
        else:
            raise ValueError(f"Unsupported file format: {file_format}")
    
    def ingest_directory(self, directory_path: str) -> Dict[str, pd.DataFrame]:
        """
        Ingest all supported files from a directory.
        """
        directory = Path(directory_path)
        
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        supported_extensions = ['.csv', '.json', '.jsonl', '.xlsx', '.xls', '.parquet']
        files = [f for f in directory.iterdir() 
                if f.is_file() and f.suffix.lower() in supported_extensions]
        
        if not files:
            logger.warning(f"No supported files found in {directory_path}")
            return {}
        
        logger.info(f"Found {len(files)} files to ingest")
        
        datasets = {}
        metadata = {}
        
        for file_path in files:
            try:
                dataset_name, df = self.load_file(str(file_path))
                datasets[dataset_name] = df
                
                # Store metadata
                metadata[dataset_name] = {
                    'source_file': str(file_path),
                    'file_format': self.detect_file_format(str(file_path)),
                    'file_size': format_bytes(file_path.stat().st_size),
                    'rows': len(df),
                    'columns': len(df.columns) - 2,  # Exclude metadata columns
                    'ingestion_time': datetime.now().isoformat()
                }
                
                logger.info(f"✓ Loaded {dataset_name}: {len(df)} rows, {len(df.columns)-2} columns")
                
            except Exception as e:
                logger.error(f"✗ Failed to load {file_path}: {e}")
                continue
        
        self.loaded_datasets = datasets
        self.ingestion_metadata = metadata
        
        return datasets
    
    def get_datasets(self) -> Dict[str, pd.DataFrame]:
        """
        Get all loaded datasets.
        """
        return self.loaded_datasets
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        Get ingestion metadata.
        """
        return self.ingestion_metadata
    
    def save_standardized_data(self, output_dir: str) -> None:
        """
        Save standardized datasets to output directory.
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        for dataset_name, df in self.loaded_datasets.items():
            output_file = output_path / f"{dataset_name}_standardized.csv"
            df.to_csv(output_file, index=False)
            logger.info(f"Saved standardized data: {output_file}")


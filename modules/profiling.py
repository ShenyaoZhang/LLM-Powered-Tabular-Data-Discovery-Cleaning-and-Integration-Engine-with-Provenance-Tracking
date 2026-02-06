"""
Data Profiling Module
Generates comprehensive statistics and metadata about datasets.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

from utils.helpers import (
    infer_data_type,
    get_sample_values,
    calculate_cardinality,
    detect_potential_id_column,
    safe_json_serialize
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataProfilingEngine:
    """
    Profiles datasets and generates metadata catalog.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.profiling_config = config.get('profiling', {})
        self.sample_size = self.profiling_config.get('sample_size', 1000)
        self.max_unique_values = self.profiling_config.get('max_unique_values', 50)
        self.profiles = {}
    
    def profile_column(self, series: pd.Series, column_name: str) -> Dict[str, Any]:
        """
        Generate detailed profile for a single column.
        """
        profile = {
            'column_name': column_name,
            'data_type': str(series.dtype),
            'inferred_type': infer_data_type(series),
        }
        
        # Basic statistics
        total_count = len(series)
        missing_count = series.isna().sum()
        non_missing_count = total_count - missing_count
        
        profile['statistics'] = {
            'total_count': int(total_count),
            'missing_count': int(missing_count),
            'missing_percentage': round(missing_count / total_count * 100, 2) if total_count > 0 else 0,
            'non_missing_count': int(non_missing_count)
        }
        
        # Cardinality
        cardinality = calculate_cardinality(series)
        profile['cardinality'] = cardinality
        
        # Detect if this is an ID column
        profile['is_potential_id'] = detect_potential_id_column(series, column_name)
        
        # Sample values
        profile['sample_values'] = get_sample_values(series, n=5)
        
        # Type-specific statistics
        if pd.api.types.is_numeric_dtype(series):
            non_null = series.dropna()
            if len(non_null) > 0:
                profile['numeric_stats'] = {
                    'min': safe_json_serialize(non_null.min()),
                    'max': safe_json_serialize(non_null.max()),
                    'mean': safe_json_serialize(non_null.mean()),
                    'median': safe_json_serialize(non_null.median()),
                    'std': safe_json_serialize(non_null.std()),
                    'q25': safe_json_serialize(non_null.quantile(0.25)),
                    'q75': safe_json_serialize(non_null.quantile(0.75))
                }
        
        # Value distribution (for categorical-like columns)
        if cardinality['unique_count'] <= self.max_unique_values:
            value_counts = series.value_counts().head(self.max_unique_values)
            profile['value_distribution'] = {
                str(k): int(v) for k, v in value_counts.items()
            }
        
        return profile
    
    def profile_dataset(self, df: pd.DataFrame, dataset_name: str) -> Dict[str, Any]:
        """
        Generate comprehensive profile for entire dataset.
        Uses sampling for very large datasets to save memory.
        """
        logger.info(f"Profiling dataset: {dataset_name} ({len(df)} rows)")
        
        # Remove metadata columns added during ingestion
        data_columns = [col for col in df.columns 
                       if not col.startswith('_source') and not col.startswith('_ingestion')]
        df_data = df[data_columns]
        
        # For very large datasets, use sampling for detailed profiling
        LARGE_DATASET_THRESHOLD = 100000
        use_sampling = len(df_data) > LARGE_DATASET_THRESHOLD
        
        if use_sampling:
            sample_size = min(self.sample_size * 10, LARGE_DATASET_THRESHOLD)
            logger.info(f"  Large dataset detected - using sample of {sample_size} rows for profiling")
            df_sample = df_data.sample(n=sample_size, random_state=42)
        else:
            df_sample = df_data
        
        profile = {
            'dataset_name': dataset_name,
            'profiling_timestamp': datetime.now().isoformat(),
            'overview': {
                'row_count': len(df_data),
                'column_count': len(df_data.columns),
                'total_cells': len(df_data) * len(df_data.columns),
                'memory_usage': df_data.memory_usage(deep=True).sum(),
                'sampled': use_sampling
            },
            'columns': {}
        }
        
        if use_sampling:
            profile['overview']['sample_size'] = len(df_sample)
        
        # Profile each column (using sample if applicable)
        for column in df_data.columns:
            try:
                # Use sample for profiling if dataset is large
                col_data = df_sample[column] if use_sampling else df_data[column]
                col_profile = self.profile_column(col_data, column)
                
                # Add note if sampled
                if use_sampling:
                    col_profile['note'] = f'Statistics based on sample of {len(df_sample)} rows'
                
                profile['columns'][column] = col_profile
            except Exception as e:
                logger.error(f"Error profiling column {column}: {e}")
                profile['columns'][column] = {
                    'column_name': column,
                    'error': str(e)
                }
        
        # Data quality summary
        total_cells = profile['overview']['total_cells']
        total_missing = sum(
            col.get('statistics', {}).get('missing_count', 0) 
            for col in profile['columns'].values()
        )
        
        profile['data_quality'] = {
            'completeness_percentage': round((total_cells - total_missing) / total_cells * 100, 2) if total_cells > 0 else 0,
            'total_missing_cells': int(total_missing),
            'columns_with_missing': sum(
                1 for col in profile['columns'].values() 
                if col.get('statistics', {}).get('missing_count', 0) > 0
            )
        }
        
        # Identify potential key columns
        potential_keys = [
            col_name for col_name, col_profile in profile['columns'].items()
            if col_profile.get('is_potential_id', False)
        ]
        profile['potential_key_columns'] = potential_keys
        
        return profile
    
    def profile_all_datasets(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        Profile all datasets and create metadata catalog.
        """
        catalog = {
            'catalog_created': datetime.now().isoformat(),
            'total_datasets': len(datasets),
            'datasets': {}
        }
        
        for dataset_name, df in datasets.items():
            try:
                profile = self.profile_dataset(df, dataset_name)
                catalog['datasets'][dataset_name] = profile
                self.profiles[dataset_name] = profile
                logger.info(f"✓ Profiled {dataset_name}")
            except Exception as e:
                logger.error(f"✗ Failed to profile {dataset_name}: {e}")
                continue
        
        return catalog
    
    def get_profiles(self) -> Dict[str, Any]:
        """
        Get all dataset profiles.
        """
        return self.profiles
    
    def get_profile(self, dataset_name: str) -> Optional[Dict[str, Any]]:
        """
        Get profile for a specific dataset.
        """
        return self.profiles.get(dataset_name)
    
    def generate_profiling_report(self, output_path: str) -> None:
        """
        Generate a human-readable profiling report.
        """
        from utils.helpers import save_json
        
        report = {
            'summary': {
                'total_datasets': len(self.profiles),
                'report_generated': datetime.now().isoformat()
            },
            'dataset_profiles': self.profiles
        }
        
        save_json(report, output_path)
        logger.info(f"Profiling report saved to: {output_path}")


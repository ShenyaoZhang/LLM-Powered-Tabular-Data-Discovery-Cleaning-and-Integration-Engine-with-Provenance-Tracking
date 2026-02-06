"""
Purpose-Driven Data Cleaning Module
Applies cleaning rules based on semantic column types.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataCleaningEngine:
    """
    Applies purpose-driven cleaning based on semantic types.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.cleaning_config = config.get('cleaning', {})
        self.cleaning_reports = {}
    
    def clean_date_column(self, series: pd.Series, column_name: str) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Clean and standardize date columns.
        """
        report = {
            'column': column_name,
            'type': 'DATE',
            'actions': []
        }
        
        original_nulls = series.isna().sum()
        
        # Try to parse as datetime
        try:
            cleaned = pd.to_datetime(series, errors='coerce')
            
            new_nulls = cleaned.isna().sum()
            parsing_failures = new_nulls - original_nulls
            
            if parsing_failures > 0:
                report['actions'].append(f"Failed to parse {parsing_failures} date values")
            
            report['actions'].append(f"Standardized {len(series) - new_nulls} dates to datetime format")
            
        except Exception as e:
            logger.error(f"Error cleaning date column {column_name}: {e}")
            cleaned = series
            report['actions'].append(f"Error: {str(e)}")
        
        return cleaned, report
    
    def clean_numeric_column(self, series: pd.Series, column_name: str) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Clean numeric columns, handle outliers.
        """
        report = {
            'column': column_name,
            'type': 'NUMERIC',
            'actions': []
        }
        
        cleaned = series.copy()
        
        # Convert to numeric if possible
        if cleaned.dtype == 'object':
            # Remove currency symbols, commas
            cleaned = cleaned.astype(str).str.replace('[$,]', '', regex=True)
            cleaned = pd.to_numeric(cleaned, errors='coerce')
            report['actions'].append("Converted text to numeric")
        
        # Handle outliers if configured
        if self.cleaning_config.get('outlier_detection', True):
            method = self.cleaning_config.get('outlier_method', 'iqr')
            
            if method == 'iqr':
                cleaned, outlier_report = self._remove_outliers_iqr(cleaned)
                if outlier_report['outliers_removed'] > 0:
                    report['actions'].append(outlier_report['message'])
            
            elif method == 'zscore':
                cleaned, outlier_report = self._remove_outliers_zscore(cleaned)
                if outlier_report['outliers_removed'] > 0:
                    report['actions'].append(outlier_report['message'])
        
        return cleaned, report
    
    def _remove_outliers_iqr(self, series: pd.Series) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Remove outliers using IQR method.
        """
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return series, {'outliers_removed': 0, 'message': ''}
        
        Q1 = non_null.quantile(0.25)
        Q3 = non_null.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 3 * IQR
        upper_bound = Q3 + 3 * IQR
        
        outliers = (series < lower_bound) | (series > upper_bound)
        outlier_count = outliers.sum()
        
        cleaned = series.copy()
        cleaned[outliers] = np.nan
        
        return cleaned, {
            'outliers_removed': int(outlier_count),
            'message': f"Removed {outlier_count} outliers using IQR method"
        }
    
    def _remove_outliers_zscore(self, series: pd.Series, threshold: float = 3) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Remove outliers using Z-score method.
        """
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return series, {'outliers_removed': 0, 'message': ''}
        
        z_scores = np.abs((series - series.mean()) / series.std())
        outliers = z_scores > threshold
        outlier_count = outliers.sum()
        
        cleaned = series.copy()
        cleaned[outliers] = np.nan
        
        return cleaned, {
            'outliers_removed': int(outlier_count),
            'message': f"Removed {outlier_count} outliers using Z-score method"
        }
    
    def clean_text_column(self, series: pd.Series, column_name: str) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Clean text columns.
        """
        report = {
            'column': column_name,
            'type': 'TEXT',
            'actions': []
        }
        
        cleaned = series.copy()
        
        # Strip whitespace
        if cleaned.dtype == 'object':
            cleaned = cleaned.str.strip()
            report['actions'].append("Stripped leading/trailing whitespace")
            
            # Normalize whitespace
            cleaned = cleaned.str.replace(r'\s+', ' ', regex=True)
            
            # Replace empty strings with NaN
            cleaned = cleaned.replace('', np.nan)
        
        return cleaned, report
    
    def clean_location_column(self, series: pd.Series, column_name: str) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Clean and standardize location columns.
        """
        report = {
            'column': column_name,
            'type': 'LOCATION',
            'actions': []
        }
        
        cleaned = series.copy()
        
        if cleaned.dtype == 'object':
            # Standardize common abbreviations
            cleaned = cleaned.str.strip()
            
            # Capitalize properly
            cleaned = cleaned.str.title()
            
            report['actions'].append("Standardized location formatting")
        
        return cleaned, report
    
    def clean_category_column(self, series: pd.Series, column_name: str) -> Tuple[pd.Series, Dict[str, Any]]:
        """
        Clean categorical columns.
        """
        report = {
            'column': column_name,
            'type': 'CATEGORY',
            'actions': []
        }
        
        cleaned = series.copy()
        
        if cleaned.dtype == 'object':
            # Standardize case
            cleaned = cleaned.str.strip().str.lower()
            
            # Map similar values (simple fuzzy matching)
            value_counts = cleaned.value_counts()
            
            # Convert to categorical dtype for efficiency
            cleaned = cleaned.astype('category')
            
            report['actions'].append(f"Standardized {len(value_counts)} categories")
        
        return cleaned, report
    
    def clean_dataset(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        semantic_types: Dict[str, Any]
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Clean a dataset based on semantic types.
        """
        logger.info(f"Cleaning dataset: {dataset_name}")
        
        df_cleaned = df.copy()
        dataset_report = {
            'dataset_name': dataset_name,
            'timestamp': datetime.now().isoformat(),
            'columns_cleaned': [],
            'summary': {}
        }
        
        ds_types = semantic_types.get(dataset_name, {})
        
        for column in df_cleaned.columns:
            # Skip metadata columns
            if column.startswith('_source') or column.startswith('_ingestion'):
                continue
            
            col_type_info = ds_types.get(column, {})
            semantic_type = col_type_info.get('semantic_type', 'OTHER')
            
            # Apply appropriate cleaning based on type
            if semantic_type in ['DATE', 'DATETIME']:
                df_cleaned[column], report = self.clean_date_column(df_cleaned[column], column)
                dataset_report['columns_cleaned'].append(report)
            
            elif semantic_type in ['NUMERIC_MEASURE', 'CURRENCY']:
                df_cleaned[column], report = self.clean_numeric_column(df_cleaned[column], column)
                dataset_report['columns_cleaned'].append(report)
            
            elif semantic_type == 'TEXT':
                df_cleaned[column], report = self.clean_text_column(df_cleaned[column], column)
                dataset_report['columns_cleaned'].append(report)
            
            elif semantic_type == 'LOCATION':
                df_cleaned[column], report = self.clean_location_column(df_cleaned[column], column)
                dataset_report['columns_cleaned'].append(report)
            
            elif semantic_type == 'CATEGORY':
                df_cleaned[column], report = self.clean_category_column(df_cleaned[column], column)
                dataset_report['columns_cleaned'].append(report)
        
        # Remove duplicates if configured
        if self.cleaning_config.get('remove_duplicates', True):
            original_len = len(df_cleaned)
            df_cleaned = df_cleaned.drop_duplicates()
            duplicates_removed = original_len - len(df_cleaned)
            
            if duplicates_removed > 0:
                dataset_report['summary']['duplicates_removed'] = duplicates_removed
                logger.info(f"  Removed {duplicates_removed} duplicate rows")
        
        # Handle missing values if configured
        if self.cleaning_config.get('handle_missing_values', True):
            # For now, just report missing values
            missing_summary = df_cleaned.isna().sum()
            dataset_report['summary']['missing_values'] = {
                col: int(count) for col, count in missing_summary.items() if count > 0
            }
        
        logger.info(f"✓ Cleaned {dataset_name}")
        
        return df_cleaned, dataset_report
    
    def clean_all_datasets(
        self,
        datasets: Dict[str, pd.DataFrame],
        semantic_types: Dict[str, Any]
    ) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
        """
        Clean all datasets.
        """
        cleaned_datasets = {}
        all_reports = {}
        
        for dataset_name, df in datasets.items():
            df_cleaned, report = self.clean_dataset(df, dataset_name, semantic_types)
            cleaned_datasets[dataset_name] = df_cleaned
            all_reports[dataset_name] = report
        
        self.cleaning_reports = all_reports
        return cleaned_datasets, all_reports
    
    def get_cleaning_reports(self) -> Dict[str, Any]:
        """
        Get all cleaning reports.
        """
        return self.cleaning_reports


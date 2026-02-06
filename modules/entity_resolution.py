"""
Entity Resolution Module
Detects and merges records referring to the same real-world entity.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from fuzzywuzzy import fuzz
import recordlinkage as rl
from recordlinkage.preprocessing import clean

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EntityResolutionEngine:
    """
    Performs entity resolution and deduplication.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.resolution_config = config.get('entity_resolution', {})
        self.threshold = self.resolution_config.get('similarity_threshold', 0.85)
        self.duplicate_pairs = {}
    
    def find_string_columns(self, df: pd.DataFrame, semantic_types: Dict[str, Any]) -> List[str]:
        """
        Find string columns suitable for entity resolution.
        """
        string_cols = []
        
        for col in df.columns:
            if col.startswith('_source') or col.startswith('_ingestion'):
                continue
            
            # Check semantic type
            col_type = semantic_types.get(col, {}).get('semantic_type', 'OTHER')
            
            if col_type in ['PERSON_NAME', 'ORGANIZATION', 'TEXT', 'LOCATION', 'ADDRESS']:
                if df[col].dtype == 'object':
                    string_cols.append(col)
        
        return string_cols
    
    def normalize_string(self, text: str) -> str:
        """
        Normalize string for comparison.
        """
        if pd.isna(text):
            return ''
        
        text = str(text).lower()
        text = text.strip()
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text
    
    def calculate_string_similarity(self, str1: str, str2: str) -> float:
        """
        Calculate similarity between two strings using fuzzy matching.
        """
        if not str1 or not str2:
            return 0.0
        
        # Use token sort ratio for better handling of word order
        similarity = fuzz.token_sort_ratio(str1, str2) / 100.0
        
        return similarity
    
    def find_duplicates_simple(
        self,
        df: pd.DataFrame,
        key_columns: List[str]
    ) -> pd.DataFrame:
        """
        Find duplicates using simple exact matching on key columns.
        """
        if not key_columns:
            return df
        
        # Find duplicate groups
        duplicates = df[df.duplicated(subset=key_columns, keep=False)].copy()
        
        if len(duplicates) > 0:
            logger.info(f"Found {len(duplicates)} duplicate records")
        
        return duplicates
    
    def find_duplicates_fuzzy(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        string_columns: List[str]
    ) -> List[Tuple[int, int, float]]:
        """
        Find duplicates using fuzzy matching on string columns.
        """
        if not string_columns or len(df) == 0:
            return []
        
        # Skip entity resolution for very large datasets (memory protection)
        MAX_ROWS_FOR_ENTITY_RESOLUTION = 50000
        if len(df) > MAX_ROWS_FOR_ENTITY_RESOLUTION:
            logger.warning(f"Dataset {dataset_name} has {len(df)} rows - too large for entity resolution")
            logger.warning(f"Skipping entity resolution for this dataset (limit: {MAX_ROWS_FOR_ENTITY_RESOLUTION} rows)")
            return []
        
        logger.info(f"Performing fuzzy matching on {dataset_name} ({len(df)} rows) using columns: {string_columns}")
        
        duplicate_pairs = []
        
        # Use recordlinkage for efficient comparison
        try:
            indexer = rl.Index()
            
            # Use sorted neighborhood for blocking (more efficient)
            # Adjust window size based on dataset size
            if len(df) > 10000:
                window = 3  # Smaller window for larger datasets
            elif len(df) > 1000:
                window = 5
            else:
                window = 10
            
            if len(df) > 1000:
                indexer.sortedneighbourhood(left_on=string_columns[0], window=window)
            else:
                indexer.full()
            
            candidate_pairs = indexer.index(df)
            
            if len(candidate_pairs) == 0:
                return []
            
            # Compare records
            compare = rl.Compare()
            
            for col in string_columns[:3]:  # Limit to first 3 columns for performance
                if col in df.columns:
                    compare.string(col, col, method='jarowinkler', threshold=0.85, label=col)
            
            features = compare.compute(candidate_pairs, df)
            
            # Find matches above threshold
            # Sum similarity scores across columns
            total_similarity = features.sum(axis=1) / len(string_columns[:3])
            
            matches = total_similarity[total_similarity >= self.threshold]
            
            for (idx1, idx2), sim in matches.items():
                duplicate_pairs.append((idx1, idx2, float(sim)))
            
            logger.info(f"Found {len(duplicate_pairs)} potential duplicate pairs")
            
        except Exception as e:
            logger.error(f"Error in fuzzy matching: {e}")
            return []
        
        return duplicate_pairs
    
    def merge_duplicates(
        self,
        df: pd.DataFrame,
        duplicate_pairs: List[Tuple[int, int, float]]
    ) -> pd.DataFrame:
        """
        Merge duplicate records, keeping the most complete version.
        """
        if not duplicate_pairs:
            return df
        
        df_merged = df.copy()
        
        # Group duplicates into clusters
        from collections import defaultdict
        clusters = defaultdict(set)
        
        for idx1, idx2, _ in duplicate_pairs:
            # Find existing cluster
            cluster_id = None
            for cid, members in clusters.items():
                if idx1 in members or idx2 in members:
                    cluster_id = cid
                    break
            
            if cluster_id is None:
                cluster_id = idx1
            
            clusters[cluster_id].add(idx1)
            clusters[cluster_id].add(idx2)
        
        # Merge each cluster
        indices_to_drop = []
        
        for cluster_id, indices in clusters.items():
            if len(indices) < 2:
                continue
            
            indices_list = list(indices)
            
            # Keep the record with most non-null values
            completeness = df_merged.loc[indices_list].notna().sum(axis=1)
            best_idx = completeness.idxmax()
            
            # Mark others for dropping
            for idx in indices_list:
                if idx != best_idx:
                    indices_to_drop.append(idx)
        
        # Drop duplicates
        if indices_to_drop:
            df_merged = df_merged.drop(indices_to_drop)
            logger.info(f"Merged {len(indices_to_drop)} duplicate records")
        
        return df_merged
    
    def resolve_entities(
        self,
        datasets: Dict[str, pd.DataFrame],
        semantic_types: Dict[str, Any]
    ) -> Dict[str, pd.DataFrame]:
        """
        Perform entity resolution on all datasets.
        Skips very large datasets to prevent memory issues.
        """
        resolved_datasets = {}
        
        for dataset_name, df in datasets.items():
            logger.info(f"Resolving entities in {dataset_name} ({len(df)} rows)...")
            
            # Skip very large datasets
            MAX_ROWS = 50000
            if len(df) > MAX_ROWS:
                logger.warning(f"  Dataset too large ({len(df)} rows) - skipping entity resolution")
                logger.warning(f"  (Limit: {MAX_ROWS} rows to prevent memory issues)")
                resolved_datasets[dataset_name] = df
                continue
            
            ds_types = semantic_types.get(dataset_name, {})
            
            # Find suitable string columns for matching
            string_cols = self.find_string_columns(df, ds_types)
            
            if not string_cols:
                logger.info(f"  No suitable columns for entity resolution in {dataset_name}")
                resolved_datasets[dataset_name] = df
                continue
            
            try:
                # Find duplicates
                duplicate_pairs = self.find_duplicates_fuzzy(df, dataset_name, string_cols)
                
                # Merge duplicates
                df_resolved = self.merge_duplicates(df, duplicate_pairs)
                
                resolved_datasets[dataset_name] = df_resolved
                
                removed = len(df) - len(df_resolved)
                if removed > 0:
                    logger.info(f"✓ Removed {removed} duplicate records from {dataset_name}")
                else:
                    logger.info(f"✓ No duplicates found in {dataset_name}")
            
            except MemoryError:
                logger.error(f"  ✗ Memory error during entity resolution for {dataset_name}")
                logger.error(f"  Continuing without entity resolution for this dataset")
                resolved_datasets[dataset_name] = df
            except Exception as e:
                logger.error(f"  ✗ Error during entity resolution for {dataset_name}: {e}")
                logger.error(f"  Continuing without entity resolution for this dataset")
                resolved_datasets[dataset_name] = df
        
        return resolved_datasets


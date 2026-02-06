"""
Schema Matching and Join Suggestion Module
Suggests how tables can be joined based on semantic similarity.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from itertools import combinations

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SchemaMatchingEngine:
    """
    Matches schemas across tables and suggests joins.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.matching_config = config.get('schema_matching', {})
        self.threshold = self.matching_config.get('join_confidence_threshold', 0.8)
        self.max_suggestions = self.matching_config.get('max_join_suggestions', 5)
        self.embedding_model = None
        self.join_suggestions = []
    
    def initialize_embedding_model(self):
        """
        Load embedding model for semantic matching.
        """
        if self.embedding_model is None:
            embeddings_config = self.config.get('embeddings', {})
            model_name = embeddings_config.get('model', 'sentence-transformers/all-MiniLM-L6-v2')
            logger.info(f"Loading embedding model for schema matching: {model_name}")
            try:
                self.embedding_model = SentenceTransformer(model_name)
                logger.info("✓ Embedding model loaded")
            except Exception as e:
                logger.error(f"Failed to load embedding model: {e}")
                raise
    
    def calculate_column_similarity(
        self,
        col1_name: str,
        col1_type: str,
        col1_samples: List[Any],
        col2_name: str,
        col2_type: str,
        col2_samples: List[Any]
    ) -> float:
        """
        Calculate similarity between two columns.
        """
        self.initialize_embedding_model()
        
        # Name similarity (simple)
        name_sim = 1.0 if col1_name.lower() == col2_name.lower() else 0.0
        if '_' in col1_name or '_' in col2_name:
            # Try matching without underscores
            if col1_name.replace('_', '') == col2_name.replace('_', ''):
                name_sim = 0.9
        
        # Type similarity
        type_sim = 1.0 if col1_type == col2_type else 0.3
        
        # Semantic similarity using embeddings
        text1 = f"{col1_name}: {', '.join(str(v) for v in col1_samples[:5])}"
        text2 = f"{col2_name}: {', '.join(str(v) for v in col2_samples[:5])}"
        
        emb1 = self.embedding_model.encode([text1])[0]
        emb2 = self.embedding_model.encode([text2])[0]
        
        semantic_sim = cosine_similarity([emb1], [emb2])[0][0]
        
        # Weighted combination
        total_sim = (name_sim * 0.4 + type_sim * 0.2 + semantic_sim * 0.4)
        
        return float(total_sim)
    
    def find_matching_columns(
        self,
        dataset1_name: str,
        dataset1_columns: Dict[str, Any],
        dataset1_types: Dict[str, Any],
        dataset2_name: str,
        dataset2_columns: Dict[str, Any],
        dataset2_types: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Find potential matching columns between two datasets.
        """
        matches = []
        
        for col1, col1_info in dataset1_columns.items():
            col1_type = dataset1_types.get(col1, {}).get('semantic_type', 'OTHER')
            col1_samples = col1_info.get('sample_values', [])
            
            for col2, col2_info in dataset2_columns.items():
                col2_type = dataset2_types.get(col2, {}).get('semantic_type', 'OTHER')
                col2_samples = col2_info.get('sample_values', [])
                
                # Skip if types are completely incompatible
                if col1_type in ['DATE', 'DATETIME'] and col2_type not in ['DATE', 'DATETIME', 'OTHER']:
                    continue
                if col1_type == 'BOOLEAN' and col2_type not in ['BOOLEAN', 'OTHER']:
                    continue
                
                # Calculate similarity
                similarity = self.calculate_column_similarity(
                    col1, col1_type, col1_samples,
                    col2, col2_type, col2_samples
                )
                
                if similarity > self.threshold:
                    matches.append({
                        'table1': dataset1_name,
                        'column1': col1,
                        'type1': col1_type,
                        'table2': dataset2_name,
                        'column2': col2,
                        'type2': col2_type,
                        'similarity': round(similarity, 3),
                        'confidence': self._get_confidence_level(similarity)
                    })
        
        # Sort by similarity
        matches.sort(key=lambda x: x['similarity'], reverse=True)
        
        return matches
    
    def _get_confidence_level(self, similarity: float) -> str:
        """
        Convert similarity score to confidence level.
        """
        if similarity >= 0.95:
            return 'very_high'
        elif similarity >= 0.85:
            return 'high'
        elif similarity >= 0.75:
            return 'medium'
        else:
            return 'low'
    
    def suggest_join_type(
        self,
        dataset1_name: str,
        col1: str,
        dataset2_name: str,
        col2: str,
        dataset1_card: Dict[str, Any],
        dataset2_card: Dict[str, Any]
    ) -> str:
        """
        Suggest appropriate join type based on cardinality.
        """
        # Get cardinality info
        card1_ratio = dataset1_card.get('cardinality_ratio', 0)
        card2_ratio = dataset2_card.get('cardinality_ratio', 0)
        
        is_unique1 = dataset1_card.get('is_unique', False)
        is_unique2 = dataset2_card.get('is_unique', False)
        
        # If both are unique, inner join is fine
        if is_unique1 and is_unique2:
            return 'inner'
        
        # If one is unique (like an ID), suggest appropriate directional join
        if is_unique1 and not is_unique2:
            return 'left'  # Assuming dataset1 is the dimension/lookup table
        elif is_unique2 and not is_unique1:
            return 'right'
        
        # Otherwise, suggest inner join as safe default
        return 'inner'
    
    def suggest_joins(
        self,
        datasets: Dict[str, pd.DataFrame],
        profiles: Dict[str, Any],
        semantic_types: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Suggest joins across all pairs of datasets.
        """
        dataset_names = list(datasets.keys())
        
        if len(dataset_names) < 2:
            logger.warning("Need at least 2 datasets to suggest joins")
            return []
        
        all_suggestions = []
        
        # Compare each pair of datasets
        for ds1_name, ds2_name in combinations(dataset_names, 2):
            logger.info(f"Finding matches between {ds1_name} and {ds2_name}...")
            
            ds1_profile = profiles.get(ds1_name, {})
            ds2_profile = profiles.get(ds2_name, {})
            
            ds1_columns = ds1_profile.get('columns', {})
            ds2_columns = ds2_profile.get('columns', {})
            
            ds1_types = semantic_types.get(ds1_name, {})
            ds2_types = semantic_types.get(ds2_name, {})
            
            # Find matching columns
            matches = self.find_matching_columns(
                ds1_name, ds1_columns, ds1_types,
                ds2_name, ds2_columns, ds2_types
            )
            
            # Create join suggestions
            for match in matches[:self.max_suggestions]:
                col1_card = ds1_columns.get(match['column1'], {}).get('cardinality', {})
                col2_card = ds2_columns.get(match['column2'], {}).get('cardinality', {})
                
                join_type = self.suggest_join_type(
                    ds1_name, match['column1'],
                    ds2_name, match['column2'],
                    col1_card, col2_card
                )
                
                suggestion = {
                    'table1': ds1_name,
                    'column1': match['column1'],
                    'table2': ds2_name,
                    'column2': match['column2'],
                    'join_type': join_type,
                    'similarity_score': match['similarity'],
                    'confidence': match['confidence'],
                    'semantic_type1': match['type1'],
                    'semantic_type2': match['type2']
                }
                
                all_suggestions.append(suggestion)
                logger.info(f"  ✓ Suggested: {ds1_name}.{match['column1']} = {ds2_name}.{match['column2']} "
                          f"({match['confidence']}, {match['similarity']:.2f})")
        
        self.join_suggestions = all_suggestions
        return all_suggestions
    
    def get_join_suggestions(self) -> List[Dict[str, Any]]:
        """
        Get all join suggestions.
        """
        return self.join_suggestions
    
    def get_joins_for_dataset(self, dataset_name: str) -> List[Dict[str, Any]]:
        """
        Get join suggestions involving a specific dataset.
        """
        return [
            s for s in self.join_suggestions
            if s['table1'] == dataset_name or s['table2'] == dataset_name
        ]
    
    def generate_join_sql(self, suggestion: Dict[str, Any]) -> str:
        """
        Generate SQL for a join suggestion.
        """
        table1 = suggestion['table1']
        col1 = suggestion['column1']
        table2 = suggestion['table2']
        col2 = suggestion['column2']
        join_type = suggestion['join_type'].upper()
        
        sql = f"""
SELECT *
FROM {table1} t1
{join_type} JOIN {table2} t2
  ON t1.{col1} = t2.{col2}
"""
        return sql.strip()


"""
Semantic Column Typing Module
Classifies columns into semantic types using embeddings and LLM.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import logging
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from utils.llm_utils import create_semantic_type_prompt, parse_llm_response
from LLM_import import generate_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SemanticTypingEngine:
    """
    Classifies columns into semantic types.
    """
    
    SEMANTIC_TYPES = {
        'DATE': ['date', 'day', 'month', 'year', 'time', 'timestamp', 'datetime'],
        'LOCATION': ['location', 'place', 'address', 'lat', 'lon', 'latitude', 'longitude', 
                    'city', 'state', 'country', 'zip', 'postal', 'coordinate'],
        'ID': ['id', 'key', 'code', 'number', 'identifier', 'uuid', 'guid'],
        'PERSON_NAME': ['name', 'person', 'customer', 'user', 'employee', 'contact'],
        'ORGANIZATION': ['company', 'organization', 'business', 'vendor', 'supplier'],
        'CATEGORY': ['type', 'category', 'class', 'status', 'level', 'group'],
        'NUMERIC_MEASURE': ['amount', 'count', 'total', 'sum', 'avg', 'value', 'score',
                           'quantity', 'measure', 'metric'],
        'CURRENCY': ['price', 'cost', 'revenue', 'sales', 'payment', 'fee', 'charge'],
        'TEXT': ['description', 'comment', 'note', 'text', 'message', 'detail'],
        'CONTACT': ['email', 'phone', 'fax', 'mobile', 'telephone'],
        'URL': ['url', 'link', 'website', 'uri'],
        'BOOLEAN': ['flag', 'is_', 'has_', 'active', 'enabled', 'valid']
    }
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.embeddings_config = config.get('embeddings', {})
        self.embedding_model = None
        self.semantic_types = {}
    
    def initialize_embedding_model(self):
        """
        Load sentence transformer model for embeddings.
        """
        if self.embedding_model is None:
            model_name = self.embeddings_config.get('model', 'sentence-transformers/all-MiniLM-L6-v2')
            logger.info(f"Loading embedding model: {model_name}")
            try:
                self.embedding_model = SentenceTransformer(model_name)
                logger.info("✓ Embedding model loaded")
            except Exception as e:
                logger.error(f"Failed to load embedding model: {e}")
                raise
    
    def classify_by_name(self, column_name: str) -> Optional[str]:
        """
        Classify column based on name patterns (rule-based).
        """
        col_lower = column_name.lower()
        
        # Check each semantic type
        for semantic_type, keywords in self.SEMANTIC_TYPES.items():
            for keyword in keywords:
                if keyword in col_lower:
                    return semantic_type
        
        return None
    
    def classify_by_embedding(self, column_name: str, sample_values: List[Any]) -> Optional[str]:
        """
        Classify column using embedding similarity.
        """
        self.initialize_embedding_model()
        
        # Create description from column name and samples
        col_text = f"{column_name}: " + ", ".join([str(v) for v in sample_values[:5]])
        
        # Get embedding
        col_embedding = self.embedding_model.encode([col_text])[0]
        
        # Compare with semantic type descriptions
        best_match = None
        best_score = 0
        
        threshold = self.embeddings_config.get('similarity_threshold', 0.75)
        
        for semantic_type, keywords in self.SEMANTIC_TYPES.items():
            type_description = f"Column containing {semantic_type.lower()}: {', '.join(keywords[:5])}"
            type_embedding = self.embedding_model.encode([type_description])[0]
            
            similarity = cosine_similarity([col_embedding], [type_embedding])[0][0]
            
            if similarity > best_score and similarity > threshold:
                best_score = similarity
                best_match = semantic_type
        
        return best_match
    
    def classify_by_content(self, series: pd.Series) -> Optional[str]:
        """
        Classify column by analyzing content patterns.
        """
        non_null = series.dropna()
        if len(non_null) == 0:
            return None
        
        sample = non_null.head(100)
        
        # Check for boolean-like
        unique_vals = set(str(v).lower() for v in sample.unique())
        if unique_vals.issubset({'true', 'false', '0', '1', 'yes', 'no', 't', 'f', 'y', 'n'}):
            return 'BOOLEAN'
        
        # Check for numeric
        if pd.api.types.is_numeric_dtype(series):
            # Check if it's a currency (has limited decimal places)
            if pd.api.types.is_float_dtype(series):
                decimals = sample.apply(lambda x: len(str(x).split('.')[-1]) if '.' in str(x) else 0)
                if decimals.max() <= 2:
                    return 'CURRENCY'
            return 'NUMERIC_MEASURE'
        
        # Check for datetime
        if pd.api.types.is_datetime64_any_dtype(series):
            return 'DATE'
        
        # Try parsing as datetime
        try:
            parsed = pd.to_datetime(sample, errors='coerce')
            if parsed.notna().sum() / len(sample) > 0.8:
                return 'DATE'
        except:
            pass
        
        # Check for email pattern
        if sample.astype(str).str.contains(r'@.*\.', regex=True).sum() / len(sample) > 0.8:
            return 'CONTACT'
        
        # Check for URL pattern
        if sample.astype(str).str.contains(r'http[s]?://', regex=True).sum() / len(sample) > 0.5:
            return 'URL'
        
        # Check cardinality for category vs text
        unique_ratio = len(sample.unique()) / len(sample)
        if unique_ratio < 0.1:
            return 'CATEGORY'
        elif unique_ratio > 0.9:
            # High cardinality - could be ID or TEXT
            avg_length = sample.astype(str).str.len().mean()
            if avg_length > 50:
                return 'TEXT'
            else:
                return 'ID'
        
        return 'TEXT'
    
    def classify_column(
        self,
        column_name: str,
        series: pd.Series,
        sample_values: List[Any],
        use_llm: bool = False
    ) -> Dict[str, Any]:
        """
        Classify a column using multiple methods.
        """
        result = {
            'column_name': column_name,
            'semantic_type': 'OTHER',
            'confidence': 'low',
            'methods': {}
        }
        
        # Method 1: Name-based classification
        name_type = self.classify_by_name(column_name)
        if name_type:
            result['methods']['name_based'] = name_type
            result['semantic_type'] = name_type
            result['confidence'] = 'medium'
        
        # Method 2: Content-based classification
        content_type = self.classify_by_content(series)
        if content_type:
            result['methods']['content_based'] = content_type
            if not name_type or content_type == name_type:
                result['semantic_type'] = content_type
                result['confidence'] = 'high'
            elif name_type != content_type:
                # Conflict - prefer content-based
                result['semantic_type'] = content_type
                result['confidence'] = 'medium'
        
        # Method 3: Embedding-based classification (optional)
        try:
            embedding_type = self.classify_by_embedding(column_name, sample_values)
            if embedding_type:
                result['methods']['embedding_based'] = embedding_type
        except Exception as e:
            logger.debug(f"Embedding classification failed for {column_name}: {e}")
        
        return result
    
    def classify_all_columns(
        self,
        datasets: Dict[str, pd.DataFrame],
        profiles: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Classify all columns in all datasets.
        """
        all_semantic_types = {}
        
        for dataset_name, df in datasets.items():
            logger.info(f"Classifying columns in {dataset_name}...")
            
            profile = profiles.get(dataset_name, {})
            columns_info = profile.get('columns', {})
            
            dataset_types = {}
            
            # Remove metadata columns
            data_columns = [col for col in df.columns 
                           if not col.startswith('_source') and not col.startswith('_ingestion')]
            
            for col in data_columns:
                col_info = columns_info.get(col, {})
                sample_values = col_info.get('sample_values', [])
                
                classification = self.classify_column(
                    col,
                    df[col],
                    sample_values
                )
                
                dataset_types[col] = classification
                logger.debug(f"  {col}: {classification['semantic_type']} ({classification['confidence']})")
            
            all_semantic_types[dataset_name] = dataset_types
            logger.info(f"✓ Classified {len(dataset_types)} columns in {dataset_name}")
        
        self.semantic_types = all_semantic_types
        return all_semantic_types
    
    def get_semantic_types(self) -> Dict[str, Any]:
        """
        Get all semantic type classifications.
        """
        return self.semantic_types
    
    def get_columns_by_type(self, dataset_name: str, semantic_type: str) -> List[str]:
        """
        Get all columns of a specific semantic type in a dataset.
        """
        dataset_types = self.semantic_types.get(dataset_name, {})
        return [
            col for col, info in dataset_types.items()
            if info['semantic_type'] == semantic_type
        ]


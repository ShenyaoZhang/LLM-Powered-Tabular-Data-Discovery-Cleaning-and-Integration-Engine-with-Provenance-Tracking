"""
LLM-Based Dataset Description Module
Uses LLM to generate natural language descriptions of datasets and columns.
"""
import pandas as pd
from typing import Dict, List, Any, Optional
import logging
from tqdm import tqdm

from LLM_import import get_llm, generate_text
from utils.llm_utils import (
    create_dataset_description_prompt,
    create_column_description_prompt,
    parse_llm_response
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMDescriptionEngine:
    """
    Generates natural language descriptions using LLM.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.llm_config = config.get('llm', {})
        self.descriptions = {}
        self.llm = None
    
    def initialize_llm(self):
        """
        Lazy load the LLM model.
        """
        if self.llm is None:
            logger.info("Loading LLM model...")
            try:
                self.llm = get_llm()
                logger.info("✓ LLM model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load LLM: {e}")
                raise
    
    def generate_dataset_description(
        self,
        dataset_name: str,
        df: pd.DataFrame,
        profile: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate description for an entire dataset.
        """
        # Remove metadata columns
        data_columns = [col for col in df.columns 
                       if not col.startswith('_source') and not col.startswith('_ingestion')]
        df_data = df[data_columns]
        
        # Prepare column information
        column_types = {}
        for col in data_columns:
            col_profile = profile.get('columns', {}).get(col, {})
            col_type = col_profile.get('inferred_type', 'unknown')
            column_types[col] = col_type
        
        # Get sample rows
        sample_rows = df_data.head(3).to_dict('records')
        
        # Create prompt
        prompt = create_dataset_description_prompt(
            table_name=dataset_name,
            column_names=data_columns,
            column_types=column_types,
            sample_rows=sample_rows,
            statistics=profile.get('overview', {})
        )
        
        # Generate description
        logger.info(f"Generating description for {dataset_name}...")
        try:
            description = generate_text(
                prompt,
                max_tokens=self.llm_config.get('max_tokens', 512),
                temperature=self.llm_config.get('temperature', 0.7)
            )
            
            return {
                'dataset_name': dataset_name,
                'description': description,
                'status': 'success'
            }
        except Exception as e:
            logger.error(f"Error generating description for {dataset_name}: {e}")
            return {
                'dataset_name': dataset_name,
                'description': '',
                'status': 'failed',
                'error': str(e)
            }
    
    def generate_column_descriptions(
        self,
        dataset_name: str,
        profile: Dict[str, Any],
        max_columns: int = 10
    ) -> Dict[str, str]:
        """
        Generate descriptions for important columns in a dataset.
        """
        column_descriptions = {}
        columns_info = profile.get('columns', {})
        
        # Prioritize non-ID columns
        columns_to_describe = [
            (col, info) for col, info in columns_info.items()
            if not info.get('is_potential_id', False)
        ][:max_columns]
        
        logger.info(f"Generating descriptions for {len(columns_to_describe)} columns in {dataset_name}")
        
        for col_name, col_info in tqdm(columns_to_describe, desc="Column descriptions"):
            try:
                prompt = create_column_description_prompt(
                    column_name=col_name,
                    data_type=col_info.get('inferred_type', 'unknown'),
                    sample_values=col_info.get('sample_values', []),
                    statistics=col_info.get('statistics', {})
                )
                
                description = generate_text(
                    prompt,
                    max_tokens=150,
                    temperature=0.7
                )
                
                column_descriptions[col_name] = description
                
            except Exception as e:
                logger.error(f"Error describing column {col_name}: {e}")
                column_descriptions[col_name] = f"Error: {str(e)}"
        
        return column_descriptions
    
    def generate_all_descriptions(
        self,
        datasets: Dict[str, pd.DataFrame],
        profiles: Dict[str, Any],
        include_column_descriptions: bool = True
    ) -> Dict[str, Any]:
        """
        Generate descriptions for all datasets.
        """
        self.initialize_llm()
        
        all_descriptions = {}
        
        for dataset_name, df in datasets.items():
            logger.info(f"Processing {dataset_name}...")
            
            profile = profiles.get(dataset_name, {})
            
            # Generate dataset description
            dataset_desc = self.generate_dataset_description(dataset_name, df, profile)
            
            descriptions_entry = {
                'dataset_description': dataset_desc['description'],
                'status': dataset_desc['status']
            }
            
            # Optionally generate column descriptions
            if include_column_descriptions and dataset_desc['status'] == 'success':
                column_descs = self.generate_column_descriptions(dataset_name, profile)
                descriptions_entry['column_descriptions'] = column_descs
            
            all_descriptions[dataset_name] = descriptions_entry
            logger.info(f"✓ Completed {dataset_name}")
        
        self.descriptions = all_descriptions
        return all_descriptions
    
    def get_descriptions(self) -> Dict[str, Any]:
        """
        Get all generated descriptions.
        """
        return self.descriptions
    
    def get_dataset_description(self, dataset_name: str) -> Optional[str]:
        """
        Get description for a specific dataset.
        """
        return self.descriptions.get(dataset_name, {}).get('dataset_description')


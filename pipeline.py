"""
Main Data Integration Pipeline
Orchestrates the entire data discovery, cleaning, and integration process.
"""
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import time

from utils.helpers import load_config, save_json, create_directory_structure
from modules.ingestion import DataIngestionEngine
from modules.profiling import DataProfilingEngine
from modules.llm_description import LLMDescriptionEngine
from modules.semantic_typing import SemanticTypingEngine
from modules.schema_matching import SchemaMatchingEngine
from modules.entity_resolution import EntityResolutionEngine
from modules.cleaning import DataCleaningEngine
from modules.warehouse import WarehouseConstructionEngine
from modules.provenance import ProvenanceEngine

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataIntegrationPipeline:
    """
    Main pipeline for automated data discovery, cleaning, and integration.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the pipeline with configuration.
        """
        logger.info("=" * 80)
        logger.info("LLM-Powered Data Discovery, Cleaning, and Integration Engine")
        logger.info("=" * 80)
        
        # Load configuration
        self.config = load_config(config_path)
        logger.info(f"✓ Configuration loaded from {config_path}")
        
        # Initialize engines
        self.ingestion_engine = DataIngestionEngine(self.config)
        self.profiling_engine = DataProfilingEngine(self.config)
        self.llm_engine = LLMDescriptionEngine(self.config)
        self.semantic_typing_engine = SemanticTypingEngine(self.config)
        self.schema_matching_engine = SchemaMatchingEngine(self.config)
        self.entity_resolution_engine = EntityResolutionEngine(self.config)
        self.cleaning_engine = DataCleaningEngine(self.config)
        self.warehouse_engine = WarehouseConstructionEngine(self.config)
        self.provenance_engine = ProvenanceEngine(self.config)
        
        # Pipeline state
        self.datasets = {}
        self.profiles = {}
        self.descriptions = {}
        self.semantic_types = {}
        self.join_suggestions = []
        self.cleaned_datasets = {}
        self.cleaning_reports = {}
        
        # Setup output directories
        self._setup_directories()
    
    def _setup_directories(self):
        """
        Create necessary output directories.
        """
        base_path = self.config['data_sources'].get('output_directory', './data/processed')
        subdirs = ['profiles', 'descriptions', 'semantic_types', 'cleaning_reports', 'provenance']
        create_directory_structure(base_path, subdirs)
        
        warehouse_path = self.config['data_sources'].get('warehouse_directory', './data/warehouse')
        Path(warehouse_path).mkdir(parents=True, exist_ok=True)
    
    def run(
        self,
        input_directory: Optional[str] = None,
        skip_llm_descriptions: bool = False,
        skip_entity_resolution: bool = False
    ) -> Dict[str, Any]:
        """
        Run the complete pipeline.
        
        Args:
            input_directory: Path to directory containing input files
            skip_llm_descriptions: Skip LLM description generation (faster)
            skip_entity_resolution: Skip entity resolution (faster)
        
        Returns:
            Dictionary containing pipeline results
        """
        start_time = time.time()
        
        logger.info("\n" + "=" * 80)
        logger.info("STARTING PIPELINE")
        logger.info("=" * 80)
        
        try:
            # Step 1: Ingestion
            logger.info("\n[STEP 1/9] DATA INGESTION")
            logger.info("-" * 80)
            input_dir = input_directory or self.config['data_sources']['input_directory']
            self.datasets = self.ingestion_engine.ingest_directory(input_dir)
            ingestion_metadata = self.ingestion_engine.get_metadata()
            
            if not self.datasets:
                logger.error("No datasets loaded. Pipeline stopped.")
                return {}
            
            logger.info(f"✓ Loaded {len(self.datasets)} datasets")
            
            # Track in provenance
            self.provenance_engine.track_ingestion(ingestion_metadata)
            
            # Step 2: Profiling
            logger.info("\n[STEP 2/9] DATA PROFILING")
            logger.info("-" * 80)
            catalog = self.profiling_engine.profile_all_datasets(self.datasets)
            self.profiles = self.profiling_engine.get_profiles()
            
            # Save profiling report
            output_path = Path(self.config['data_sources']['output_directory']) / 'profiles' / 'profiling_catalog.json'
            save_json(catalog, str(output_path))
            logger.info(f"✓ Profiling catalog saved to: {output_path}")
            
            # Track in provenance
            self.provenance_engine.track_profiling(list(self.datasets.keys()))
            
            # Step 3: LLM Descriptions (optional)
            if not skip_llm_descriptions:
                logger.info("\n[STEP 3/9] LLM DATASET DESCRIPTIONS")
                logger.info("-" * 80)
                try:
                    self.descriptions = self.llm_engine.generate_all_descriptions(
                        self.datasets,
                        self.profiles,
                        include_column_descriptions=False  # Set to True for detailed descriptions
                    )
                    
                    # Save descriptions
                    output_path = Path(self.config['data_sources']['output_directory']) / 'descriptions' / 'llm_descriptions.json'
                    save_json(self.descriptions, str(output_path))
                    logger.info(f"✓ LLM descriptions saved to: {output_path}")
                    
                    # Track in provenance
                    self.provenance_engine.track_llm_description(list(self.datasets.keys()))
                    
                except Exception as e:
                    logger.warning(f"LLM description generation failed: {e}")
                    logger.warning("Continuing pipeline without LLM descriptions...")
            else:
                logger.info("\n[STEP 3/9] LLM DATASET DESCRIPTIONS - SKIPPED")
            
            # Step 4: Semantic Column Typing
            logger.info("\n[STEP 4/9] SEMANTIC COLUMN TYPING")
            logger.info("-" * 80)
            self.semantic_types = self.semantic_typing_engine.classify_all_columns(
                self.datasets,
                self.profiles
            )
            
            # Save semantic types
            output_path = Path(self.config['data_sources']['output_directory']) / 'semantic_types' / 'semantic_types.json'
            save_json(self.semantic_types, str(output_path))
            logger.info(f"✓ Semantic types saved to: {output_path}")
            
            # Track in provenance
            self.provenance_engine.track_semantic_typing(list(self.datasets.keys()))
            
            # Step 5: Schema Matching
            logger.info("\n[STEP 5/9] SCHEMA MATCHING AND JOIN SUGGESTIONS")
            logger.info("-" * 80)
            try:
                self.join_suggestions = self.schema_matching_engine.suggest_joins(
                    self.datasets,
                    self.profiles,
                    self.semantic_types
                )
                
                # Save join suggestions
                output_path = Path(self.config['data_sources']['output_directory']) / 'join_suggestions.json'
                save_json({'suggestions': self.join_suggestions}, str(output_path))
                logger.info(f"✓ Join suggestions saved to: {output_path}")
                
                # Track in provenance
                self.provenance_engine.track_schema_matching(self.join_suggestions)
                
            except Exception as e:
                logger.warning(f"Schema matching failed: {e}")
                logger.warning("Continuing pipeline without join suggestions...")
            
            # Step 6: Entity Resolution (optional)
            if not skip_entity_resolution:
                logger.info("\n[STEP 6/9] ENTITY RESOLUTION")
                logger.info("-" * 80)
                try:
                    self.datasets = self.entity_resolution_engine.resolve_entities(
                        self.datasets,
                        self.semantic_types
                    )
                    
                    # Track in provenance
                    self.provenance_engine.track_entity_resolution(list(self.datasets.keys()))
                    
                except Exception as e:
                    logger.warning(f"Entity resolution failed: {e}")
                    logger.warning("Continuing pipeline without entity resolution...")
            else:
                logger.info("\n[STEP 6/9] ENTITY RESOLUTION - SKIPPED")
            
            # Step 7: Data Cleaning
            logger.info("\n[STEP 7/9] PURPOSE-DRIVEN DATA CLEANING")
            logger.info("-" * 80)
            self.cleaned_datasets, self.cleaning_reports = self.cleaning_engine.clean_all_datasets(
                self.datasets,
                self.semantic_types
            )
            
            # Save cleaning reports
            output_path = Path(self.config['data_sources']['output_directory']) / 'cleaning_reports' / 'cleaning_reports.json'
            save_json(self.cleaning_reports, str(output_path))
            logger.info(f"✓ Cleaning reports saved to: {output_path}")
            
            # Track in provenance
            self.provenance_engine.track_cleaning(self.cleaning_reports)
            
            # Step 8: Warehouse Construction
            logger.info("\n[STEP 8/9] SQL WAREHOUSE CONSTRUCTION")
            logger.info("-" * 80)
            self.warehouse_engine.build_warehouse(
                self.cleaned_datasets,
                self.semantic_types,
                self.profiles,
                self.join_suggestions
            )
            
            # Track in provenance
            self.provenance_engine.track_warehouse_construction(list(self.cleaned_datasets.keys()))
            
            # Step 9: Provenance Export
            logger.info("\n[STEP 9/9] PROVENANCE TRACKING")
            logger.info("-" * 80)
            
            # Export provenance data
            prov_dir = Path(self.config['data_sources']['output_directory']) / 'provenance'
            self.provenance_engine.export_provenance(str(prov_dir / 'provenance.json'))
            self.provenance_engine.export_graph(str(prov_dir / 'provenance_graph.json'), format='json')
            
            # Create visualization
            if self.config.get('provenance', {}).get('visualization', True):
                try:
                    self.provenance_engine.visualize(str(prov_dir / 'provenance_graph.png'))
                except Exception as e:
                    logger.warning(f"Could not create provenance visualization: {e}")
            
            # Pipeline complete
            elapsed_time = time.time() - start_time
            
            logger.info("\n" + "=" * 80)
            logger.info("PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("=" * 80)
            logger.info(f"Total execution time: {elapsed_time:.2f} seconds")
            logger.info(f"Datasets processed: {len(self.datasets)}")
            logger.info(f"Tables in warehouse: {len(self.warehouse_engine.tables_created)}")
            logger.info(f"Join suggestions: {len(self.join_suggestions)}")
            
            # Return summary
            return {
                'success': True,
                'execution_time': elapsed_time,
                'datasets_count': len(self.datasets),
                'tables_created': self.warehouse_engine.tables_created,
                'join_suggestions_count': len(self.join_suggestions),
                'warehouse_path': self.warehouse_engine.db_path
            }
            
        except Exception as e:
            logger.error(f"\n!!! PIPELINE FAILED !!!")
            logger.error(f"Error: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
        
        finally:
            # Cleanup
            if self.warehouse_engine.connection:
                # Keep connection open for queries
                pass
    
    def get_metadata_catalog(self) -> Dict[str, Any]:
        """Get the complete metadata catalog."""
        return self.profiles
    
    def get_warehouse_connection(self):
        """Get the warehouse database connection for queries."""
        return self.warehouse_engine.get_connection()
    
    def get_provenance_graph(self) -> Dict[str, Any]:
        """Get the provenance graph data."""
        return self.provenance_engine.get_provenance_data()
    
    def query_warehouse(self, sql: str):
        """Execute SQL query on the warehouse."""
        return self.warehouse_engine.query(sql)
    
    def get_join_suggestions(self) -> List[Dict[str, Any]]:
        """Get all join suggestions."""
        return self.join_suggestions
    
    def get_table_list(self) -> List[str]:
        """Get list of tables in the warehouse."""
        return self.warehouse_engine.get_table_list()


if __name__ == "__main__":
    # Example usage
    import sys
    
    # Get input directory from command line or use default
    input_dir = sys.argv[1] if len(sys.argv) > 1 else None
    
    # Create and run pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    
    # Run with options
    results = pipeline.run(
        input_directory=input_dir,
        skip_llm_descriptions=False,  # Set to True to skip LLM (faster)
        skip_entity_resolution=False   # Set to True to skip entity resolution (faster)
    )
    
    if results.get('success'):
        print("\n✓ Pipeline completed successfully!")
        print(f"  Warehouse: {results['warehouse_path']}")
        print(f"  Tables: {', '.join(results['tables_created'])}")
        
        # Example: Query the warehouse
        print("\n--- Example Query ---")
        tables = pipeline.get_table_list()
        if tables:
            sql = f"SELECT * FROM integrated.{tables[0]} LIMIT 5"
            print(f"SQL: {sql}")
            result = pipeline.query_warehouse(sql)
            print(result)
    else:
        print(f"\n✗ Pipeline failed: {results.get('error')}")
        sys.exit(1)


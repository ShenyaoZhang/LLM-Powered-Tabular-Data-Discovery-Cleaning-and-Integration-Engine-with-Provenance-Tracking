"""
Example usage of the Data Integration Pipeline.
"""
from pipeline import DataIntegrationPipeline
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_basic_usage():
    """
    Basic example: Run the full pipeline.
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 1: Basic Pipeline Usage")
    print("=" * 80)
    
    # Create pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    
    # Run the pipeline
    results = pipeline.run(input_directory="./data/raw")
    
    if results.get('success'):
        print("\n✓ Pipeline completed!")
        print(f"  Execution time: {results['execution_time']:.2f} seconds")
        print(f"  Datasets processed: {results['datasets_count']}")
        print(f"  Tables created: {', '.join(results['tables_created'])}")
        print(f"  Warehouse location: {results['warehouse_path']}")
    else:
        print(f"\n✗ Pipeline failed: {results.get('error')}")


def example_query_warehouse():
    """
    Example: Query the warehouse after pipeline runs.
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Querying the Warehouse")
    print("=" * 80)
    
    # Create pipeline (assumes it has already run)
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    
    # Get connection
    conn = pipeline.get_warehouse_connection()
    
    # List available tables
    tables = pipeline.get_table_list()
    print(f"\nAvailable tables: {', '.join(tables)}")
    
    if tables:
        # Query first table
        table_name = tables[0]
        print(f"\nQuerying table: {table_name}")
        
        sql = f"SELECT * FROM integrated.{table_name} LIMIT 5"
        result = pipeline.query_warehouse(sql)
        
        print("\nResults:")
        print(result)
        
        # Get table info
        print(f"\nSchema for {table_name}:")
        schema = pipeline.warehouse_engine.get_table_info(table_name)
        print(schema)


def example_access_metadata():
    """
    Example: Access metadata and profiling information.
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Accessing Metadata")
    print("=" * 80)
    
    # Create and run pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    pipeline.run(input_directory="./data/raw", skip_llm_descriptions=True)
    
    # Get metadata catalog
    catalog = pipeline.get_metadata_catalog()
    
    print(f"\nDatasets in catalog: {len(catalog)}")
    
    # Print summary for each dataset
    for dataset_name, profile in catalog.items():
        overview = profile.get('overview', {})
        print(f"\n{dataset_name}:")
        print(f"  Rows: {overview.get('row_count', 'N/A')}")
        print(f"  Columns: {overview.get('column_count', 'N/A')}")
        
        # Print potential key columns
        keys = profile.get('potential_key_columns', [])
        if keys:
            print(f"  Potential keys: {', '.join(keys)}")


def example_join_suggestions():
    """
    Example: View and use join suggestions.
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Join Suggestions")
    print("=" * 80)
    
    # Create and run pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    pipeline.run(input_directory="./data/raw", skip_llm_descriptions=True)
    
    # Get join suggestions
    suggestions = pipeline.get_join_suggestions()
    
    print(f"\nFound {len(suggestions)} join suggestions:")
    
    for i, suggestion in enumerate(suggestions, 1):
        print(f"\n{i}. {suggestion['table1']}.{suggestion['column1']} = "
              f"{suggestion['table2']}.{suggestion['column2']}")
        print(f"   Join type: {suggestion['join_type']}")
        print(f"   Confidence: {suggestion['confidence']} ({suggestion['similarity_score']:.2f})")
        
        # Generate SQL
        sql = pipeline.schema_matching_engine.generate_join_sql(suggestion)
        print(f"   SQL:\n{sql}")


def example_provenance():
    """
    Example: Explore data provenance.
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 5: Data Provenance")
    print("=" * 80)
    
    # Create and run pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    pipeline.run(input_directory="./data/raw", skip_llm_descriptions=True)
    
    # Get provenance data
    provenance = pipeline.get_provenance_graph()
    
    print(f"\nProvenance nodes: {len(provenance['nodes'])}")
    print(f"Provenance edges: {len(provenance['edges'])}")
    print(f"Transformations tracked: {len(provenance['transformations'])}")
    
    print("\nTransformation pipeline:")
    for transform in provenance['transformations']:
        print(f"  - {transform['type']}: {transform['description']}")


def example_fast_mode():
    """
    Example: Run pipeline in fast mode (skip expensive operations).
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 6: Fast Mode (Skip LLM and Entity Resolution)")
    print("=" * 80)
    
    # Create pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    
    # Run with skipped steps for speed
    results = pipeline.run(
        input_directory="./data/raw",
        skip_llm_descriptions=True,      # Skip LLM (saves time)
        skip_entity_resolution=True      # Skip entity resolution (saves time)
    )
    
    if results.get('success'):
        print(f"\n✓ Fast pipeline completed in {results['execution_time']:.2f} seconds!")


def main():
    """
    Run all examples.
    """
    import sys
    
    examples = {
        '1': ('Basic Pipeline Usage', example_basic_usage),
        '2': ('Query Warehouse', example_query_warehouse),
        '3': ('Access Metadata', example_access_metadata),
        '4': ('Join Suggestions', example_join_suggestions),
        '5': ('Data Provenance', example_provenance),
        '6': ('Fast Mode', example_fast_mode)
    }
    
    if len(sys.argv) > 1:
        # Run specific example
        example_num = sys.argv[1]
        if example_num in examples:
            name, func = examples[example_num]
            print(f"\nRunning: {name}")
            func()
        else:
            print(f"Unknown example: {example_num}")
            print(f"Available examples: {', '.join(examples.keys())}")
    else:
        # Show menu
        print("\n" + "=" * 80)
        print("Data Integration Pipeline - Examples")
        print("=" * 80)
        print("\nAvailable examples:")
        for num, (name, _) in examples.items():
            print(f"  {num}. {name}")
        print("\nUsage: python example_usage.py <example_number>")
        print("Example: python example_usage.py 1")


if __name__ == "__main__":
    main()


"""
Quick test of the pipeline with small sample datasets.
This runs much faster by skipping expensive operations.
"""
from pipeline import DataIntegrationPipeline
import sys

def main():
    print("=" * 80)
    print("QUICK PIPELINE TEST - Small Sample Datasets")
    print("=" * 80)
    print("\nUsing datasets:")
    print("  - customers.csv (5 rows)")
    print("  - orders.csv (7 rows)")
    print("  - products.json (5 rows)")
    print("  - stores.xlsx (4 rows)")
    print("\nRunning in FAST MODE (skipping LLM descriptions and entity resolution)")
    print("=" * 80)
    
    # Create pipeline
    pipeline = DataIntegrationPipeline(config_path="config.yaml")
    
    # Run with fast mode - skip expensive operations
    results = pipeline.run(
        input_directory="./data/raw",
        skip_llm_descriptions=True,   # Skip LLM (faster)
        skip_entity_resolution=True   # Skip entity resolution (faster)
    )
    
    if results.get('success'):
        print("\n" + "=" * 80)
        print("✅ PIPELINE TEST SUCCESSFUL!")
        print("=" * 80)
        print(f"Execution time: {results['execution_time']:.2f} seconds")
        print(f"Datasets processed: {results['datasets_count']}")
        print(f"Tables created: {', '.join(results['tables_created'])}")
        print(f"\nWarehouse: {results['warehouse_path']}")
        
        # Show join suggestions
        if results['join_suggestions_count'] > 0:
            print(f"\n📊 Found {results['join_suggestions_count']} potential joins!")
            suggestions = pipeline.get_join_suggestions()
            for i, s in enumerate(suggestions[:3], 1):
                print(f"  {i}. {s['table1']}.{s['column1']} = {s['table2']}.{s['column2']}")
        
        # Query example
        print("\n" + "=" * 80)
        print("EXAMPLE QUERY")
        print("=" * 80)
        tables = pipeline.get_table_list()
        if 'customers' in tables:
            print("\nSQL: SELECT * FROM integrated.customers")
            result = pipeline.query_warehouse("SELECT * FROM integrated.customers")
            print(result.to_string())
        
        print("\n✅ All outputs saved to ./data/processed/ and ./data/warehouse/")
        return 0
    else:
        print("\n" + "=" * 80)
        print("❌ PIPELINE TEST FAILED")
        print("=" * 80)
        print(f"Error: {results.get('error')}")
        return 1


if __name__ == "__main__":
    sys.exit(main())


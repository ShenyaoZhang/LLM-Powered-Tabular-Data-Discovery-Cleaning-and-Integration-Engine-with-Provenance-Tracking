# Quick Start Guide

Get started with the LLM-Powered Data Integration Engine in 5 minutes!

## Step 1: Install Dependencies

```bash
# Create and activate conda environment
conda create -n data-engine python=3.11
conda activate data-engine

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Fetch Sample Data

```bash
# Download sample datasets (creates ./data/raw/ with sample files)
python fetch_sample_data.py
```

This will create:
- Synthetic datasets (customers, orders, products, stores)
- NYC Open Data samples (if internet available)

## Step 3: Run the Pipeline

### Option A: Full Pipeline (includes LLM descriptions)

```bash
python pipeline.py
```

### Option B: Fast Mode (skip LLM descriptions)

```python
from pipeline import DataIntegrationPipeline

pipeline = DataIntegrationPipeline()
pipeline.run(
    input_directory="./data/raw",
    skip_llm_descriptions=True,
    skip_entity_resolution=True
)
```

## Step 4: Explore Results

### Query the Warehouse

```python
from pipeline import DataIntegrationPipeline

pipeline = DataIntegrationPipeline()
conn = pipeline.get_warehouse_connection()

# List tables
tables = pipeline.get_table_list()
print(tables)

# Query a table
result = pipeline.query_warehouse("SELECT * FROM integrated.customers LIMIT 10")
print(result)
```

### View Metadata Catalog

```python
catalog = pipeline.get_metadata_catalog()
print(catalog)
```

### Check Join Suggestions

```python
suggestions = pipeline.get_join_suggestions()
for s in suggestions:
    print(f"{s['table1']}.{s['column1']} = {s['table2']}.{s['column2']}")
```

## Step 5: View Outputs

All outputs are saved in `./data/`:

```
data/
├── raw/                    # Input datasets
├── processed/              
│   ├── profiles/           # Data profiling results
│   ├── descriptions/       # LLM-generated descriptions
│   ├── semantic_types/     # Column semantic types
│   ├── cleaning_reports/   # Data cleaning reports
│   └── provenance/         # Lineage tracking
└── warehouse/              
    └── data_warehouse.duckdb  # SQL warehouse
```

## Examples

Run specific examples:

```bash
# Basic usage
python example_usage.py 1

# Query warehouse
python example_usage.py 2

# View metadata
python example_usage.py 3

# Join suggestions
python example_usage.py 4

# Provenance tracking
python example_usage.py 5

# Fast mode
python example_usage.py 6
```

## Configuration

Edit `config.yaml` to customize:

- LLM model settings
- Embedding model
- Cleaning parameters
- Join thresholds
- Output paths

## Troubleshooting

### Issue: LLM model not loading

**Solution**: The model will download automatically on first use (may take a few minutes)

### Issue: Out of memory

**Solution**: Use fast mode or process fewer files

```python
pipeline.run(skip_llm_descriptions=True, skip_entity_resolution=True)
```

### Issue: No datasets found

**Solution**: Ensure files are in `./data/raw/` and have supported extensions (.csv, .json, .xlsx)

## Next Steps

1. **Add your own data**: Place CSV/JSON/XLSX files in `./data/raw/`
2. **Customize cleaning**: Edit semantic type rules in `modules/semantic_typing.py`
3. **Adjust joins**: Modify join confidence threshold in `config.yaml`
4. **Export results**: Query the warehouse and export to your format of choice

## Performance Tips

- Use `skip_llm_descriptions=True` for faster processing
- Use `skip_entity_resolution=True` if data is already clean
- Limit input file size for initial testing
- Adjust `sample_size` in config for faster profiling

## Support

For issues or questions:
- Check the main `README.md`
- Review `example_usage.py` for code examples
- Examine output logs for detailed error messages


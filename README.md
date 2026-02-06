# LLM-Powered Tabular Data Discovery, Cleaning, and Integration Engine

An automated system that discovers, understands, cleans, and integrates heterogeneous tabular datasets using Large Language Models and semantic matching.

## Features

- 📊 **Automatic Data Profiling**: Discovers what each dataset contains
- 🤖 **LLM-Generated Descriptions**: Natural language explanations of datasets and columns
- 🔗 **Semantic Join Suggestions**: Finds relationships between tables using embeddings
- 🧹 **Purpose-Driven Cleaning**: Applies semantic-aware data cleaning
- 🏛️ **Auto-Warehouse Construction**: Builds optimized SQL warehouse
- 📜 **Full Provenance Tracking**: Complete lineage of all transformations

## Installation

```bash
# Create conda environment
conda create -n data-engine python=3.11
conda activate data-engine

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

```python
from pipeline import DataIntegrationPipeline

# Initialize pipeline
pipeline = DataIntegrationPipeline(config_path="config.yaml")

# Run full pipeline
pipeline.run(input_directory="./data/raw")

# Access results
catalog = pipeline.get_metadata_catalog()
warehouse = pipeline.get_warehouse_connection()
provenance = pipeline.get_provenance_graph()
```

## Project Structure

```
.
├── data/
│   ├── raw/              # Input datasets (CSV, JSON, XLSX)
│   ├── processed/        # Cleaned datasets
│   └── warehouse/        # SQL warehouse
├── modules/
│   ├── ingestion.py      # Data loading and standardization
│   ├── profiling.py      # Data profiling and discovery
│   ├── llm_description.py # LLM-based descriptions
│   ├── semantic_typing.py # Column semantic typing
│   ├── schema_matching.py # Join suggestions
│   ├── entity_resolution.py # Entity matching
│   ├── cleaning.py       # Data cleaning
│   ├── warehouse.py      # SQL warehouse construction
│   └── provenance.py     # Lineage tracking
├── utils/
│   ├── llm_utils.py      # LLM helpers
│   └── helpers.py        # Utility functions
├── pipeline.py           # Main orchestrator
├── LLM_import.py         # LLM model loading
├── config.yaml           # Configuration
└── requirements.txt      # Dependencies
```

## Pipeline Steps

1. **Ingestion**: Load CSV, JSON, and XLSX files
2. **Profiling**: Compute statistics, types, missing values
3. **LLM Descriptions**: Generate natural language descriptions
4. **Semantic Typing**: Classify columns (DATE, LOCATION, ID, etc.)
5. **Schema Matching**: Suggest joins across tables
6. **Entity Resolution**: Merge duplicate entities
7. **Cleaning**: Apply purpose-driven cleaning rules
8. **Warehouse**: Load into DuckDB with optimized schema
9. **Provenance**: Track all transformations

## Data Sources

The system works with heterogeneous datasets from:
- NYC Open Data (taxi trips, 311 complaints, restaurant inspections)
- NOAA weather data
- Kaggle datasets
- Custom CSV/JSON/XLSX files

## Configuration

Edit `config.yaml` to customize:
- LLM model settings
- Cleaning parameters
- Join thresholds
- Warehouse configuration

## License

MIT License


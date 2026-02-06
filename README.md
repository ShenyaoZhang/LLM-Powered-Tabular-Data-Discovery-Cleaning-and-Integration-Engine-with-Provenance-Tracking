# LLM-Powered Tabular Data Discovery, Cleaning, and Integration Engine

## Overview

An **intelligent, automated data engineering system** that acts like a data engineer to discover, understand, clean, and integrate messy tabular datasets using **Large Language Models (LLMs)** and **semantic understanding**.

### The Problem

In real organizations, data is rarely clean and ready for analysis. Instead, it exists as:
- **Dozens or hundreds of scattered files** (CSV, JSON, Excel)
- **Inconsistent schemas and naming conventions**
- **Missing values, duplicates, and type errors**
- **No documentation** describing what the data means
- **Unclear relationships** between tables

Data engineers spend **60-80% of their time** manually discovering, cleaning, and integrating data before any analysis can begin.

### The Solution

This system **automates the entire process** by:
1. **Understanding what data contains** using AI (LLM-based semantic analysis)
2. **Discovering relationships** between tables automatically
3. **Cleaning data intelligently** based on semantic meaning (not just rules)
4. **Building an integrated SQL warehouse** ready for analysis
5. **Tracking complete provenance** for reproducibility and trust

---

## Key Features

| Feature | Description | Technology |
|---------|-------------|------------|
| **Intelligent Discovery** | Automatically understands what each dataset and column represents | Local LLM (GPU-accelerated) |
| **Semantic Understanding** | Classifies columns into 15+ types (DATE, LOCATION, CURRENCY, etc.) | Sentence Transformers + Embeddings |
| **Smart Join Suggestions** | Finds which tables can be joined and suggests join keys | Cosine similarity on embeddings |
| **Purpose-Driven Cleaning** | Cleans data based on semantic type (e.g., standardize dates, detect outliers) | Pandas + Custom rules |
| **Automated Warehouse** | Builds optimized SQL schema and loads data | DuckDB |
| **Data Profiling** | Generates comprehensive statistics and metadata catalog | Pandas profiling |
| **Entity Resolution** | Detects and merges duplicate records | Fuzzy matching + recordlinkage |
| **Full Provenance** | Tracks every transformation with complete lineage | NetworkX graph |
| **Zero API Costs** | Runs entirely locally with no cloud API calls | llama.cpp |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    INPUT: Messy Data Files                   │
│         (CSV, JSON, Excel - different schemas)              │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: INGESTION & STANDARDIZATION                        │
│  • Detect file formats automatically                         │
│  • Load data into DataFrames                                │
│  • Normalize column names                                   │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 2: DATA PROFILING                                     │
│  • Compute statistics (min, max, mean, missing%, etc.)      │
│  • Detect data types and cardinality                        │
│  • Identify potential ID columns                            │
│  • Create metadata catalog                                  │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 3: LLM-BASED DESCRIPTION (AI)                         │
│  • Generate natural language descriptions of datasets        │
│  • Explain what each column represents                      │
│  • Runs on local GPU (no API costs)                         │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 4: SEMANTIC COLUMN TYPING (AI)                        │
│  • Classify columns: DATE, LOCATION, CURRENCY, ID, etc.     │
│  • Use embeddings + pattern matching                        │
│  • 15+ semantic types recognized                            │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 5: SCHEMA MATCHING & JOIN SUGGESTIONS (AI)            │
│  • Find matching columns across tables                      │
│  • Suggest join keys using semantic similarity              │
│  • Score confidence for each suggestion                     │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 6: ENTITY RESOLUTION                                  │
│  • Detect duplicate records (fuzzy matching)                │
│  • Merge entities that refer to same real-world object      │
│  • Memory-safe (skips very large datasets)                  │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 7: PURPOSE-DRIVEN DATA CLEANING                       │
│  • Clean dates: parse and standardize                       │
│  • Clean numbers: remove $, handle outliers                 │
│  • Clean text: normalize whitespace, casing                 │
│  • Clean based on semantic type (not blind rules)           │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 8: SQL WAREHOUSE CONSTRUCTION                         │
│  • Design optimized schema based on semantic types          │
│  • Create tables in DuckDB                                  │
│  • Load cleaned data                                        │
│  • Generate joined views from suggestions                   │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 9: PROVENANCE TRACKING                                │
│  • Build complete lineage graph                             │
│  • Track every transformation                               │
│  • Export as JSON and visualization                         │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│     OUTPUT: Clean, Integrated SQL Warehouse + Full Audit    │
│  • Ready for queries and analysis                           │
│  • Complete documentation of all changes                    │
└─────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites
- Python 3.11+
- 8GB+ RAM recommended
- Apple Silicon (M1/M2/M3/M4) for GPU acceleration (optional but recommended)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/ShenyaoZhang/LLM-Powered-Tabular-Data-Discovery-Cleaning-and-Integration-Engine-with-Provenance-Tracking.git
cd LLM-Powered-Tabular-Data-Discovery-Cleaning-and-Integration-Engine-with-Provenance-Tracking

# 2. Create conda environment
conda create -n data-engine python=3.11
conda activate data-engine

# 3. Install dependencies
pip install -r requirements.txt

# 4. Fetch sample data
python fetch_sample_data.py
```

### Run Your First Pipeline

```bash
# Quick test with small datasets (1-2 minutes)
python test_pipeline.py
```

This will:
- Load 4 sample datasets (customers, orders, products, stores)
- Profile and understand the data
- Suggest how to join the tables
- Clean and integrate everything
- Create a SQL warehouse
- Show you example queries

---

## Usage Examples

### Example 1: Basic Pipeline

```python
from pipeline import DataIntegrationPipeline

# Initialize pipeline
pipeline = DataIntegrationPipeline(config_path="config.yaml")

# Run on your data
results = pipeline.run(input_directory="./data/raw")

if results['success']:
    print(f"Processed {results['datasets_count']} datasets")
    print(f"Created {len(results['tables_created'])} tables")
    print(f"Warehouse: {results['warehouse_path']}")
```

### Example 2: Query the Warehouse

```python
# Get database connection
conn = pipeline.get_warehouse_connection()

# Query integrated data
result = pipeline.query_warehouse("""
    SELECT c.name, c.city, COUNT(o.order_id) as total_orders
    FROM integrated.customers c
    LEFT JOIN integrated.orders o ON c.customer_id = o.customer_id
    GROUP BY c.name, c.city
""")

print(result)
```

### Example 3: View Join Suggestions

```python
# Get AI-suggested joins
suggestions = pipeline.get_join_suggestions()

for s in suggestions:
    print(f"Join: {s['table1']}.{s['column1']} = {s['table2']}.{s['column2']}")
    print(f"  Confidence: {s['confidence']} ({s['similarity_score']:.2f})")
    print(f"  SQL: {pipeline.schema_matching_engine.generate_join_sql(s)}")
```

### Example 4: Access Metadata

```python
# Get comprehensive metadata catalog
catalog = pipeline.get_metadata_catalog()

for dataset_name, profile in catalog.items():
    print(f"\n{dataset_name}:")
    print(f"  Rows: {profile['overview']['row_count']}")
    print(f"  Columns: {profile['overview']['column_count']}")
    print(f"  Completeness: {profile['data_quality']['completeness_percentage']}%")
```

---

## Project Structure

```
.
├── README.md                    # This file
├── QUICKSTART.md               # 5-minute getting started guide
├── PROJECT_SUMMARY.md          # Detailed feature overview
├── GPU_OPTIMIZATION.md         # Apple Silicon GPU optimization guide
│
├── pipeline.py                 # Main orchestrator (runs all 9 steps)
├── config.yaml                 # Configuration file
├── requirements.txt            # Python dependencies
│
├── LLM_import.py              # LLM model loading (GPU-accelerated)
├── fetch_sample_data.py       # Download sample datasets
├── test_pipeline.py           # Quick test script
├── example_usage.py           # 6 usage examples
│
├── modules/                    # Core pipeline modules (9 modules)
│   ├── ingestion.py           # Load CSV/JSON/Excel files
│   ├── profiling.py           # Generate statistics & metadata
│   ├── llm_description.py     # LLM-based descriptions
│   ├── semantic_typing.py     # Classify column types (AI)
│   ├── schema_matching.py     # Suggest joins (AI)
│   ├── entity_resolution.py   # Deduplicate records
│   ├── cleaning.py            # Clean data by semantic type
│   ├── warehouse.py           # Build DuckDB warehouse
│   └── provenance.py          # Track lineage
│
├── utils/                      # Utility functions
│   ├── helpers.py             # Common utilities
│   └── llm_utils.py           # LLM prompt engineering
│
└── data/                       # Data directories (created on first run)
    ├── raw/                   # Put your input files here
    ├── processed/             # Cleaned outputs
    └── warehouse/             # DuckDB database
```

---

## Real-World Use Cases

### 1. Enterprise Data Integration
**Scenario**: Company has customer data in 50+ CSV files from different departments
- **Input**: Scattered CSV files with inconsistent schemas
- **Output**: Unified customer database ready for CRM

### 2. Research Data Consolidation
**Scenario**: Researcher has datasets from multiple sources
- **Input**: NYC Open Data, weather data, census data
- **Output**: Integrated dataset with documented joins

### 3. Data Pipeline Prototyping
**Scenario**: Data engineer needs to quickly prototype data pipeline
- **Input**: Sample data files
- **Output**: Working SQL warehouse + cleaning pipeline code

### 4. Data Quality Audit
**Scenario**: Need to assess quality of datasets before migration
- **Input**: Legacy database exports
- **Output**: Comprehensive data quality reports

---

## Configuration

Edit `config.yaml` to customize behavior:

```yaml
# LLM Settings
llm:
  context_window: 4096      # Larger for GPU
  temperature: 0.7          # Creativity level
  max_tokens: 512          # Max response length

# Embeddings
embeddings:
  model: "sentence-transformers/all-MiniLM-L6-v2"
  similarity_threshold: 0.75

# Cleaning
cleaning:
  remove_duplicates: true
  handle_missing_values: true
  outlier_method: "iqr"    # or "zscore"

# Join Suggestions
schema_matching:
  join_confidence_threshold: 0.8
  max_join_suggestions: 5

# Entity Resolution
entity_resolution:
  similarity_threshold: 0.85
  max_rows: 50000          # Skip if larger (memory protection)
```

---

## Technical Details

### AI/ML Components

1. **Local LLM** (llama.cpp)
   - Model: Llama 3.2 3B quantized
   - Runs on Apple Silicon GPU via Metal
   - Zero API costs, fully private

2. **Embeddings** (Sentence Transformers)
   - Model: all-MiniLM-L6-v2 (384-dimensional)
   - Used for semantic similarity matching
   - Cosine similarity for join suggestions

3. **Entity Resolution** (recordlinkage)
   - Fuzzy string matching (Jaro-Winkler)
   - Blocking strategies for efficiency
   - Configurable similarity thresholds

### Data Processing

- **Pandas**: Primary data manipulation
- **DuckDB**: Fast analytical database (embedded)
- **NetworkX**: Provenance graph representation

### Performance Optimizations

- **GPU Acceleration**: M4 chip uses Metal for 10-20x speedup
- **Sampling**: Large datasets (>100K rows) use sampling for profiling
- **Memory Protection**: Entity resolution skips datasets >50K rows
- **Streaming**: Processes data in chunks where possible

---

## Sample Output

After running the pipeline, you'll get:

```
data/
├── processed/
│   ├── profiles/
│   │   └── profiling_catalog.json          # Full metadata catalog
│   ├── descriptions/
│   │   └── llm_descriptions.json           # AI-generated descriptions
│   ├── semantic_types/
│   │   └── semantic_types.json             # Column classifications
│   ├── cleaning_reports/
│   │   └── cleaning_reports.json           # What was cleaned
│   └── provenance/
│       ├── provenance.json                 # Complete lineage
│       ├── provenance_graph.json           # Graph structure
│       └── provenance_graph.png            # Visual graph
│
└── warehouse/
    └── data_warehouse.duckdb               # SQL database
```

### Example Query Results

```sql
SELECT * FROM integrated.customers LIMIT 3;
```

| customer_id | name         | email              | city        | total_orders |
|-------------|--------------|-------------------|-------------|--------------|
| 1           | John Doe     | john@example.com  | New York    | 15           |
| 2           | Jane Smith   | jane@example.com  | Los Angeles | 23           |
| 3           | Bob Johnson  | bob@example.com   | Chicago     | 8            |

---

## Pipeline Options

### Fast Mode (Skip Expensive Operations)

```python
pipeline.run(
    input_directory="./data/raw",
    skip_llm_descriptions=True,     # Skip LLM (faster)
    skip_entity_resolution=True     # Skip deduplication (faster)
)
```

**Use when**: Prototyping, testing, or LLM not needed

### Full Mode (All Features)

```python
pipeline.run(
    input_directory="./data/raw",
    skip_llm_descriptions=False,    # Use LLM descriptions
    skip_entity_resolution=False    # Run deduplication
)
```

**Use when**: Production, research, or need complete insights

---

## Performance Benchmarks

| Dataset Size | Fast Mode | Full Mode (with LLM) |
|--------------|-----------|---------------------|
| Small (4 files, <100 rows) | 30 seconds | 2 minutes |
| Medium (10 files, 1K rows) | 2 minutes | 5 minutes |
| Large (20 files, 10K rows) | 10 minutes | 20 minutes |

*Benchmarks on M4 MacBook Pro, 16GB RAM*

---

## Troubleshooting

### Issue: Out of Memory

**Solution**: The pipeline has built-in memory protection:
- Entity resolution auto-skips datasets >50K rows
- Profiling uses sampling for datasets >100K rows
- Move large files to `data/large_datasets/` temporarily

### Issue: LLM Not Using GPU

**Solution**: Reinstall with Metal support:
```bash
CMAKE_ARGS="-DLLAMA_METAL=on" pip install llama-cpp-python --force-reinstall
```

### Issue: Import Errors

**Solution**: Install all dependencies:
```bash
pip install -r requirements.txt
```

### Issue: No Join Suggestions

**Solution**: 
- Check if tables have common column types
- Lower `join_confidence_threshold` in `config.yaml`
- Verify semantic typing worked correctly

---

## Additional Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Get started in 5 minutes
- **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** - Complete feature list
- **[GPU_OPTIMIZATION.md](GPU_OPTIMIZATION.md)** - Optimize for Apple Silicon
- **[example_usage.py](example_usage.py)** - 6 detailed code examples

---

## Contributing

Contributions welcome! Areas for improvement:
- Additional semantic types
- More cleaning strategies
- Support for more file formats (Parquet, Avro, etc.)
- Web UI for pipeline visualization
- Incremental updates to warehouse

---

## License

MIT License - see LICENSE file for details

---

## Acknowledgments

- Built for **NYU DS-GA 3001 Data Engineering** course
- Uses open-source models and libraries
- Optimized for Apple Silicon (M1/M2/M3/M4)

---

## Contact

**Project by**: Shenyao Zhang  
**Repository**: [GitHub](https://github.com/ShenyaoZhang/LLM-Powered-Tabular-Data-Discovery-Cleaning-and-Integration-Engine-with-Provenance-Tracking)

---

**Ready to get started?** See [QUICKSTART.md](QUICKSTART.md) for a 5-minute tutorial!

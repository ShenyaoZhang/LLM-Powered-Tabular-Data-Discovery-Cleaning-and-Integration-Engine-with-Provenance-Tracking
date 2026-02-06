"""
Fetch sample datasets from NYC Open Data and other sources.
"""
import requests
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def download_file(url: str, output_path: str) -> bool:
    """
    Download a file from URL.
    """
    try:
        logger.info(f"Downloading {output_path}...")
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        
        # Save to file
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        logger.info(f"  ✓ Downloaded {output_path}")
        return True
    except Exception as e:
        logger.error(f"  ✗ Failed to download {output_path}: {e}")
        return False


def fetch_nyc_open_data():
    """
    Fetch sample datasets from NYC Open Data.
    """
    logger.info("Fetching NYC Open Data samples...")
    
    datasets = {
        # Small sample datasets for testing
        'nyc_dog_licensing': {
            'url': 'https://data.cityofnewyork.us/api/views/nu7n-tubp/rows.csv?accessType=DOWNLOAD',
            'description': 'NYC Dog Licensing Dataset'
        },
        'nyc_sat_results': {
            'url': 'https://data.cityofnewyork.us/api/views/f9bf-2cp4/rows.csv?accessType=DOWNLOAD',
            'description': 'NYC SAT Results by School'
        },
        'nyc_wifi_hotspots': {
            'url': 'https://data.cityofnewyork.us/api/views/yjub-udmw/rows.csv?accessType=DOWNLOAD',
            'description': 'NYC WiFi Hotspot Locations'
        }
    }
    
    output_dir = Path('./data/raw')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for name, info in datasets.items():
        output_path = output_dir / f"{name}.csv"
        
        # Skip if already exists
        if output_path.exists():
            logger.info(f"  ⊙ {name} already exists, skipping")
            continue
        
        # Try to download with row limit for testing
        url = info['url']
        # Add row limit for smaller files (comment out for full datasets)
        if '?' in url:
            url += '&$limit=1000'
        else:
            url += '?$limit=1000'
        
        download_file(url, str(output_path))


def create_sample_datasets():
    """
    Create some synthetic sample datasets for testing.
    """
    logger.info("Creating sample synthetic datasets...")
    
    output_dir = Path('./data/raw')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Sample 1: Customer data
    customers = pd.DataFrame({
        'customer_id': [1, 2, 3, 4, 5],
        'name': ['John Doe', 'Jane Smith', 'Bob Johnson', 'Alice Williams', 'Charlie Brown'],
        'email': ['john@example.com', 'jane@example.com', 'bob@example.com', 
                 'alice@example.com', 'charlie@example.com'],
        'signup_date': pd.date_range('2023-01-01', periods=5, freq='M'),
        'city': ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix'],
        'total_orders': [15, 23, 8, 31, 12]
    })
    customers.to_csv(output_dir / 'customers.csv', index=False)
    logger.info("  ✓ Created customers.csv")
    
    # Sample 2: Orders data (with some messiness)
    orders = pd.DataFrame({
        'order_id': [101, 102, 103, 104, 105, 106, 107],
        'customer_id': [1, 2, 1, 3, 2, 4, 5],
        'order_date': ['2023-03-15', '2023-03-16', '2023-03-17', '2023-03-18', 
                      '2023-03-19', '2023-03-20', '2023-03-21'],
        'amount': ['$45.99', '$123.50', '$67.25', '$89.99', '$234.00', '$156.75', '$92.50'],
        'status': ['completed', 'Completed', 'pending', 'completed', 'COMPLETED', 'shipped', 'pending']
    })
    orders.to_csv(output_dir / 'orders.csv', index=False)
    logger.info("  ✓ Created orders.csv")
    
    # Sample 3: Products data (JSON format)
    products = [
        {'product_id': 'P001', 'name': 'Laptop', 'category': 'Electronics', 'price': 899.99, 'stock': 45},
        {'product_id': 'P002', 'name': 'Mouse', 'category': 'Accessories', 'price': 24.99, 'stock': 120},
        {'product_id': 'P003', 'name': 'Keyboard', 'category': 'Accessories', 'price': 79.99, 'stock': 67},
        {'product_id': 'P004', 'name': 'Monitor', 'category': 'Electronics', 'price': 299.99, 'stock': 34},
        {'product_id': 'P005', 'name': 'Desk Chair', 'category': 'Furniture', 'price': 189.99, 'stock': 23}
    ]
    pd.DataFrame(products).to_json(output_dir / 'products.json', orient='records', indent=2)
    logger.info("  ✓ Created products.json")
    
    # Sample 4: Store locations (Excel format)
    stores = pd.DataFrame({
        'store_id': ['S01', 'S02', 'S03', 'S04'],
        'store_name': ['Downtown Store', 'Westside Mall', 'Airport Location', 'Suburban Center'],
        'city': ['New York', 'Los Angeles', 'Chicago', 'Houston'],
        'state': ['NY', 'CA', 'IL', 'TX'],
        'opened_date': pd.date_range('2020-01-01', periods=4, freq='6M'),
        'employees': [25, 32, 18, 28]
    })
    stores.to_excel(output_dir / 'stores.xlsx', index=False, engine='openpyxl')
    logger.info("  ✓ Created stores.xlsx")


def main():
    """
    Main function to fetch all sample data.
    """
    logger.info("=" * 80)
    logger.info("Fetching Sample Data")
    logger.info("=" * 80)
    
    # Create synthetic datasets (always available)
    create_sample_datasets()
    
    # Try to fetch NYC Open Data (requires internet)
    try:
        fetch_nyc_open_data()
    except Exception as e:
        logger.warning(f"Could not fetch NYC Open Data: {e}")
        logger.warning("Continuing with synthetic datasets only...")
    
    logger.info("\n" + "=" * 80)
    logger.info("✓ Sample data ready in ./data/raw/")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()


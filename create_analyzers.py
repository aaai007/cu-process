"""
Create custom Content Understanding analyzers from JSON schema files.
This script reads analyzer schema definitions from JSON files and creates
custom analyzers via the Azure Content Understanding REST API.
"""

import os
import json
import requests
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
ENDPOINT = os.getenv("AZURE_CU_ENDPOINT")
API_KEY = os.getenv("AZURE_CU_API_KEY")
API_VERSION = "2025-05-01-preview"

# Analyzer configurations
ANALYZERS = {
    "mainform": {
        "schema_file": "CU_WorkShop_Schema_MainForm.json",
        "analyzer_id": "k1-mainform-analyzer-v1",
        "description": "Form 1065 Schedule K-1 Main Form Analyzer",
        "base_analyzer": "prebuilt-layout"
    },
    "mainform_structured": {
        "schema_file": "CU_WorkShop_Schema_MainForm_Structured.json",
        "analyzer_id": "k1-mainform-structured-analyzer-v1",
        "description": "Form 1065 Schedule K-1 Main Form Structured Analyzer (Object-based)",
        "base_analyzer": "prebuilt-layout"
    },
    "supplement": {
        "schema_file": "CU_WorkShop_Schema_Supplement_Owen.json",
        "analyzer_id": "k1-supplement-analyzer-v1",
        "description": "Form 1065 Schedule K-1 Supplement Analyzer",
        "base_analyzer": "prebuilt-layout"
    },
    "supplement_structured": {
        "schema_file": "CU_WorkShop_Schema_Supplement_Structured.json",
        "analyzer_id": "k1-supplement-structured-analyzer-v2",
        "description": "Form 1065 Schedule K-1 Supplement Structured Analyzer (Array-based)",
        "base_analyzer": "prebuilt-layout"
    },
    "mainform_owen": {
        "schema_file": "Owen-MainForm.json",
        "analyzer_id": "k1-mainform-owen-analyzer-v1",
        "description": "Form 1065 Schedule K-1 Main Form Owen's Custom Analyzer (Generate-based)",
        "base_analyzer": "prebuilt-layout"
    },
    "mainform_owen_structured": {
        "schema_file": "Owen-MainForm-Structured.json",
        "analyzer_id": "k1-mainform-owen-structured-analyzer-v1",
        "description": "Form 1065 Schedule K-1 Main Form Owen's Structured Analyzer (Array-based with Part1/2/3, Extract method)",
        "base_analyzer": "prebuilt-layout"
    }
}

class AnalyzerCreator:
    """Handles creation of custom Content Understanding analyzers."""
    
    def __init__(self, endpoint: str, api_key: str):
        """
        Initialize the analyzer creator.
        
        Args:
            endpoint: Azure Content Understanding endpoint
            api_key: Azure Content Understanding API key
        """
        self.endpoint = endpoint.rstrip('/')
        self.api_key = api_key
        self.headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    def load_schema(self, schema_file: str) -> Dict[str, Any]:
        """
        Load analyzer schema from JSON file.
        
        Args:
            schema_file: Path to the JSON schema file
            
        Returns:
            Dictionary containing the schema
        """
        with open(schema_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def create_analyzer_request_body(
        self,
        description: str,
        base_analyzer_id: str,
        field_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create the request body for analyzer creation.
        
        Args:
            description: Description of the analyzer
            base_analyzer_id: Base analyzer to extend
            field_schema: Field schema definition
            
        Returns:
            Dictionary containing the request body
        """
        return {
            "description": description,
            "baseAnalyzerId": base_analyzer_id,
            "config": {
                "returnDetails": True,
                "enableFormula": False,
                "disableContentFiltering": False,
                "estimateFieldSourceAndConfidence": True,
                "tableFormat": "html"
            },
            "fieldSchema": field_schema
        }
    
    def create_analyzer(
        self,
        analyzer_id: str,
        request_body: Dict[str, Any]
    ) -> Optional[str]:
        """
        Create a custom analyzer via PUT request.
        
        Args:
            analyzer_id: Unique identifier for the analyzer
            request_body: Request body containing analyzer definition
            
        Returns:
            Operation ID if successful, None otherwise
        """
        url = f"{self.endpoint}/contentunderstanding/analyzers/{analyzer_id}?api-version={API_VERSION}"
        
        print(f"\n{'='*60}")
        print(f"Creating analyzer: {analyzer_id}")
        print(f"{'='*60}")
        
        try:
            response = requests.put(url, headers=self.headers, json=request_body)
            
            if response.status_code == 201:
                operation_location = response.headers.get('Operation-Location')
                if operation_location:
                    # Extract operation ID from the operation location URL
                    operation_id = operation_location.split('/')[-1].split('?')[0]
                    print(f"✓ Analyzer creation initiated successfully")
                    print(f"  Operation ID: {operation_id}")
                    return operation_id
                else:
                    print(f"✓ Analyzer created (no operation tracking available)")
                    return None
            else:
                print(f"✗ Failed to create analyzer")
                print(f"  Status Code: {response.status_code}")
                print(f"  Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"✗ Error creating analyzer: {str(e)}")
            return None
    
    def check_operation_status(
        self,
        analyzer_id: str,
        operation_id: str,
        max_wait_seconds: int = 900
    ) -> bool:
        """
        Check the status of an analyzer creation operation.
        
        Args:
            analyzer_id: The analyzer ID
            operation_id: The operation ID to check
            max_wait_seconds: Maximum time to wait for completion (default: 900 seconds / 15 minutes)
            
        Returns:
            True if operation succeeded, False otherwise
        """
        url = f"{self.endpoint}/contentunderstanding/analyzers/{analyzer_id}/operations/{operation_id}?api-version={API_VERSION}"
        
        print(f"\nChecking operation status...")
        start_time = time.time()
        
        while time.time() - start_time < max_wait_seconds:
            try:
                response = requests.get(url, headers=self.headers)
                
                if response.status_code == 200:
                    result = response.json()
                    status = result.get('status', 'Unknown')
                    
                    print(f"  Status: {status}")
                    
                    if status == "succeeded" or status == "Succeeded":
                        print(f"✓ Analyzer creation completed successfully!")
                        return True
                    elif status in ["failed", "canceled"]:
                        print(f"✗ Analyzer creation {status}")
                        print(f"  Response: {json.dumps(result, indent=2)}")
                        return False
                    
                    # Still running, wait before next check
                    time.sleep(2)
                else:
                    print(f"✗ Failed to check operation status")
                    print(f"  Status Code: {response.status_code}")
                    return False
                    
            except Exception as e:
                print(f"✗ Error checking operation status: {str(e)}")
                return False
        
        print(f"✗ Operation timed out after {max_wait_seconds} seconds")
        return False


def main():
    """Main function to create all analyzers."""
    
    # Validate configuration
    if not ENDPOINT or not API_KEY:
        print("✗ Error: Missing required environment variables")
        print("  Please set AZURE_CU_ENDPOINT and AZURE_CU_API_KEY in your .env file")
        return
    
    print("=" * 60)
    print("Content Understanding Analyzer Creator")
    print("=" * 60)
    print(f"Endpoint: {ENDPOINT}")
    print(f"API Version: {API_VERSION}")
    
    creator = AnalyzerCreator(ENDPOINT, API_KEY)
    
    results = {}
    
    # Create each analyzer
    for name, config in ANALYZERS.items():
        try:
            # Load schema
            print(f"\nLoading schema from: {config['schema_file']}")
            schema_data = creator.load_schema(config['schema_file'])
            field_schema = schema_data.get('fieldSchema', schema_data)
            
            # Create request body
            request_body = creator.create_analyzer_request_body(
                description=config['description'],
                base_analyzer_id=config['base_analyzer'],
                field_schema=field_schema
            )
            
            # Create analyzer
            operation_id = creator.create_analyzer(
                analyzer_id=config['analyzer_id'],
                request_body=request_body
            )
            
            # Check operation status if operation ID is available
            if operation_id:
                success = creator.check_operation_status(
                    analyzer_id=config['analyzer_id'],
                    operation_id=operation_id
                )
                results[name] = success
            else:
                results[name] = operation_id is not None
                
        except FileNotFoundError:
            print(f"✗ Error: Schema file not found: {config['schema_file']}")
            results[name] = False
        except Exception as e:
            print(f"✗ Error processing {name}: {str(e)}")
            results[name] = False
    
    # Print summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    for name, success in results.items():
        status = "✓ Success" if success else "✗ Failed"
        analyzer_id = ANALYZERS[name]['analyzer_id']
        print(f"{status}: {name} ({analyzer_id})")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()

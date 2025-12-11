"""
Process PDF files using Azure Content Understanding custom analyzers.
This script scans the /inputs directory for PDF files and processes them
using the configured custom analyzers (K-1 Main Form and/or Supplement).
When both analyzers are enabled, the first page is sent to mainform analyzer
and remaining pages to supplement analyzer.
"""

import os
import json
import requests
import time
import fitz  # PyMuPDF
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
ENDPOINT = os.getenv("AZURE_CU_ENDPOINT")
API_KEY = os.getenv("AZURE_CU_API_KEY")
API_VERSION = "2025-05-01-preview"
INPUTS_DIR = os.getenv("INPUTS_DIR", "./inputs")
OUTPUTS_DIR = os.getenv("OUTPUTS_DIR", "./outputs")

# Analyzer configuration - Set to True to enable, False to disable
USE_MAINFORM_ANALYZER = os.getenv("USE_MAINFORM_ANALYZER", "false").lower() == "true"
USE_MAINFORM_STRUCTURED_ANALYZER = os.getenv("USE_MAINFORM_STRUCTURED_ANALYZER", "true").lower() == "true"
USE_MAINFORM_OWEN_ANALYZER = os.getenv("USE_MAINFORM_OWEN_ANALYZER", "false").lower() == "true"
USE_MAINFORM_OWEN_STRUCTURED_ANALYZER = os.getenv("USE_MAINFORM_OWEN_STRUCTURED_ANALYZER", "false").lower() == "true"
USE_SUPPLEMENT_ANALYZER = os.getenv("USE_SUPPLEMENT_ANALYZER", "false").lower() == "true"
USE_SUPPLEMENT_STRUCTURED_ANALYZER = os.getenv("USE_SUPPLEMENT_STRUCTURED_ANALYZER", "true").lower() == "true"

# Analyzer IDs (must match those created by create_analyzers.py)
MAINFORM_ANALYZER_ID = "k1-mainform-analyzer-v1"
MAINFORM_STRUCTURED_ANALYZER_ID = "k1-mainform-structured-analyzer-v1"
MAINFORM_OWEN_ANALYZER_ID = "k1-mainform-owen-analyzer-v1"
MAINFORM_OWEN_STRUCTURED_ANALYZER_ID = "k1-mainform-owen-structured-analyzer-v1"
SUPPLEMENT_ANALYZER_ID = "k1-supplement-analyzer-v1"
SUPPLEMENT_STRUCTURED_ANALYZER_ID = "k1-supplement-structured-analyzer-v1"


class ContentUnderstandingProcessor:
    """Handles PDF processing with Content Understanding analyzers."""
    
    def __init__(self, endpoint: str, api_key: str):
        """
        Initialize the processor.
        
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
    
    def split_pdf(
        self,
        pdf_path: str,
        temp_dir: str
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Split PDF into first page and remaining pages.
        
        Args:
            pdf_path: Path to the source PDF
            temp_dir: Directory to save temporary split PDFs
            
        Returns:
            Tuple of (first_page_path, remaining_pages_path)
        """
        try:
            doc = fitz.open(pdf_path)
            page_count = len(doc)
            
            if page_count == 0:
                print(f"  ✗ PDF has no pages")
                doc.close()
                return None, None
            
            pdf_name = Path(pdf_path).stem
            os.makedirs(temp_dir, exist_ok=True)
            
            first_page_path = None
            remaining_pages_path = None
            
            # Extract first page
            if page_count >= 1:
                first_page_doc = fitz.open()
                first_page_doc.insert_pdf(doc, from_page=0, to_page=0)
                first_page_path = os.path.join(temp_dir, f"{pdf_name}_page1.pdf")
                first_page_doc.save(first_page_path)
                first_page_doc.close()
            
            # Extract remaining pages
            if page_count > 1:
                remaining_doc = fitz.open()
                remaining_doc.insert_pdf(doc, from_page=1, to_page=page_count-1)
                remaining_pages_path = os.path.join(temp_dir, f"{pdf_name}_pages2-{page_count}.pdf")
                remaining_doc.save(remaining_pages_path)
                remaining_doc.close()
            
            doc.close()
            print(f"  ✓ Split PDF: {page_count} pages -> page 1 + {page_count-1} remaining pages")
            return first_page_path, remaining_pages_path
            
        except Exception as e:
            print(f"  ✗ Error splitting PDF: {str(e)}")
            return None, None
    
    def analyze_file_from_path(
        self,
        analyzer_id: str,
        file_path: str
    ) -> Optional[str]:
        """
        Send a local file for analysis by uploading it.
        
        Args:
            analyzer_id: The custom analyzer ID to use
            file_path: Local path to the file
            
        Returns:
            Result ID if successful, None otherwise
        """
        url = f"{self.endpoint}/contentunderstanding/analyzers/{analyzer_id}:analyze?api-version={API_VERSION}"
        
        try:
            # Read file as binary
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # Send as binary content
            headers = {
                "Ocp-Apim-Subscription-Key": self.api_key,
                "Content-Type": "application/pdf"
            }
            
            response = requests.post(url, headers=headers, data=file_content)
            
            if response.status_code == 202:
                result = response.json()
                result_id = result.get('id')
                print(f"  ✓ Analysis initiated (Result ID: {result_id})")
                return result_id
            else:
                print(f"  ✗ Failed to initiate analysis")
                print(f"    Status Code: {response.status_code}")
                print(f"    Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"  ✗ Error analyzing file: {str(e)}")
            return None
    
    def analyze_file_from_url(
        self,
        analyzer_id: str,
        file_url: str
    ) -> Optional[str]:
        """
        Send a file URL for analysis.
        
        Args:
            analyzer_id: The custom analyzer ID to use
            file_url: Publicly accessible URL of the file
            
        Returns:
            Result ID if successful, None otherwise
        """
        url = f"{self.endpoint}/contentunderstanding/analyzers/{analyzer_id}:analyze?api-version={API_VERSION}"
        
        try:
            payload = {"url": file_url}
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 202:
                result = response.json()
                result_id = result.get('id')
                print(f"  ✓ Analysis initiated (Result ID: {result_id})")
                return result_id
            else:
                print(f"  ✗ Failed to initiate analysis")
                print(f"    Status Code: {response.status_code}")
                print(f"    Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"  ✗ Error analyzing file: {str(e)}")
            return None
    
    def get_analysis_result(
        self,
        result_id: str,
        max_wait_seconds: int = 900
    ) -> Optional[Dict[str, Any]]:
        """
        Poll for analysis results.
        
        Args:
            result_id: The result ID to check
            max_wait_seconds: Maximum time to wait for completion (default: 900 seconds / 15 minutes)
            
        Returns:
            Analysis result if successful, None otherwise
        """
        url = f"{self.endpoint}/contentunderstanding/analyzerResults/{result_id}?api-version={API_VERSION}"
        
        print(f"  Waiting for results...", end='', flush=True)
        start_time = time.time()
        dot_count = 0
        
        while time.time() - start_time < max_wait_seconds:
            try:
                response = requests.get(url, headers=self.headers)
                
                if response.status_code == 200:
                    result = response.json()
                    status = result.get('status', 'Unknown')
                    
                    if status == "succeeded" or status == "Succeeded":
                        print(f" Done!")
                        return result
                    elif status in ["failed", "canceled"]:
                        print(f" {status.upper()}!")
                        print(f"    Error: {result.get('error', 'Unknown error')}")
                        return None
                    
                    # Still running, show progress
                    if dot_count < 30:
                        print('.', end='', flush=True)
                        dot_count += 1
                    
                    time.sleep(2)
                else:
                    print(f" ERROR!")
                    print(f"    Status Code: {response.status_code}")
                    return None
                    
            except Exception as e:
                print(f" ERROR!")
                print(f"    Exception: {str(e)}")
                return None
        
        print(f" TIMEOUT!")
        print(f"    Exceeded {max_wait_seconds} seconds")
        return None
    
    def save_result(
        self,
        result: Dict[str, Any],
        output_file: str
    ):
        """
        Save analysis result to JSON file.
        
        Args:
            result: Analysis result
            output_file: Path to save the result
        """
        try:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"  [OK] Results saved to: {output_file}")

            # Also write a Markdown summary alongside the JSON result.
            try:
                md_file = os.path.splitext(output_file)[0] + '.md'

                md_lines: List[str] = []
                md_lines.append(f"# Analysis Results: {Path(output_file).name}")
                md_lines.append("")
                md_lines.append(f"- **Saved JSON**: `{Path(output_file).name}`")
                md_lines.append(f"- **Generated**: {datetime.now().isoformat()}")

                # Helpful top-level metadata if present
                analyzer_id = result.get('analyzerId') or result.get('analyzerId')
                if analyzer_id:
                    md_lines.append(f"- **Analyzer ID**: `{analyzer_id}`")
                status = result.get('status')
                if status:
                    md_lines.append(f"- **Status**: `{status}`")

                md_lines.append("")
                md_lines.append("## Top-level keys")
                md_lines.append("")
                try:
                    keys = sorted(result.keys())
                    md_lines.append(', '.join(f"`{k}`" for k in keys))
                except Exception:
                    md_lines.append('_Unable to enumerate keys_')

                md_lines.append("")
                md_lines.append("## JSON Result")
                md_lines.append("")
                # Embed the full JSON as a fenced code block for easy viewing
                md_lines.append("```json")
                md_lines.append(json.dumps(result, indent=2, ensure_ascii=False))
                md_lines.append("```")

                with open(md_file, 'w', encoding='utf-8') as mf:
                    mf.write("\n".join(md_lines))

                print(f"  [OK] Markdown summary saved to: {md_file}")
            except Exception as e:
                print(f"  [WARN] Could not write markdown file: {str(e)}")

        except Exception as e:
            print(f"  [ERROR] Error saving results: {str(e)}")
    
    def process_pdf(
        self,
        pdf_path: str,
        use_mainform: bool,
        use_mainform_structured: bool,
        use_mainform_owen: bool,
        use_mainform_owen_structured: bool,
        use_supplement: bool,
        use_supplement_structured: bool,
        output_dir: str
    ):
        """
        Process a single PDF file with specified analyzers.
        When any mainform analyzer + any supplement analyzer are enabled, splits PDF: first page -> mainform, rest -> supplement.
        When only supplement analyzer(s) or only mainform analyzer(s) enabled, processes entire PDF with those analyzers.
        
        Args:
            pdf_path: Path to the PDF file
            use_mainform: Whether to use mainform analyzer (original)
            use_mainform_structured: Whether to use mainform structured analyzer
            use_mainform_owen: Whether to use Owen's custom mainform analyzer
            use_mainform_owen_structured: Whether to use Owen's structured mainform analyzer
            use_supplement: Whether to use supplement analyzer (original)
            use_supplement_structured: Whether to use supplement structured analyzer
            output_dir: Directory to save results
        """
        pdf_name = Path(pdf_path).stem
        print(f"\n{'='*60}")
        print(f"Processing: {pdf_name}.pdf")
        print(f"{'='*60}")
        
        # Determine processing mode - split only if any mainform + at least one supplement
        any_mainform = use_mainform or use_mainform_structured or use_mainform_owen or use_mainform_owen_structured
        any_supplement = use_supplement or use_supplement_structured
        both_enabled = any_mainform and any_supplement
        temp_dir = os.path.join(output_dir, pdf_name, "temp")
        
        if both_enabled:
            print(f"\nMode: Split processing (page 1 -> mainform, remaining -> supplement)")
            
            # Split the PDF
            first_page_path, remaining_pages_path = self.split_pdf(pdf_path, temp_dir)
            
            # Process first page with mainform analyzer (original)
            if first_page_path and use_mainform:
                print(f"\nAnalyzer: mainform (page 1)")
                result_id = self.analyze_file_from_path(MAINFORM_ANALYZER_ID, first_page_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_page1_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform")
            
            # Process first page with mainform structured analyzer
            if first_page_path and use_mainform_structured:
                print(f"\nAnalyzer: mainform-structured (page 1)")
                result_id = self.analyze_file_from_path(MAINFORM_STRUCTURED_ANALYZER_ID, first_page_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_structured_page1_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform-structured")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform-structured")
            
            # Process first page with Owen's custom mainform analyzer
            if first_page_path and use_mainform_owen:
                print(f"\nAnalyzer: mainform-owen (page 1)")
                result_id = self.analyze_file_from_path(MAINFORM_OWEN_ANALYZER_ID, first_page_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_owen_page1_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform-owen")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform-owen")
            
            # Process first page with Owen's structured mainform analyzer
            if first_page_path and use_mainform_owen_structured:
                print(f"\nAnalyzer: mainform-owen-structured (page 1)")
                result_id = self.analyze_file_from_path(MAINFORM_OWEN_STRUCTURED_ANALYZER_ID, first_page_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_owen_structured_page1_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform-owen-structured")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform-owen-structured")
            
            # Process remaining pages with supplement analyzer
            if remaining_pages_path and use_supplement:
                print(f"\nAnalyzer: supplement (remaining pages)")
                result_id = self.analyze_file_from_path(SUPPLEMENT_ANALYZER_ID, remaining_pages_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_supplement_remaining_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for supplement")
                else:
                    print(f"  ✗ Failed to initiate analysis with supplement")
            
            # Process remaining pages with supplement structured analyzer
            if remaining_pages_path and use_supplement_structured:
                print(f"\nAnalyzer: supplement-structured (remaining pages)")
                result_id = self.analyze_file_from_path(SUPPLEMENT_STRUCTURED_ANALYZER_ID, remaining_pages_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_supplement_structured_remaining_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for supplement-structured")
                else:
                    print(f"  ✗ Failed to initiate analysis with supplement-structured")
            
            # Clean up temporary files
            try:
                if first_page_path and os.path.exists(first_page_path):
                    os.remove(first_page_path)
                if remaining_pages_path and os.path.exists(remaining_pages_path):
                    os.remove(remaining_pages_path)
                if os.path.exists(temp_dir):
                    os.rmdir(temp_dir)
            except Exception as e:
                print(f"  ⚠ Warning: Could not clean up temp files: {str(e)}")
        
        else:
            # Single analyzer mode - process entire PDF
            print(f"\nMode: Full document processing")
            
            if use_mainform:
                print(f"\nAnalyzer: mainform (all pages)")
                result_id = self.analyze_file_from_path(MAINFORM_ANALYZER_ID, pdf_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform")
            
            if use_mainform_structured:
                print(f"\nAnalyzer: mainform-structured (all pages)")
                result_id = self.analyze_file_from_path(MAINFORM_STRUCTURED_ANALYZER_ID, pdf_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_structured_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform-structured")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform-structured")
            
            if use_mainform_owen:
                print(f"\nAnalyzer: mainform-owen (all pages)")
                result_id = self.analyze_file_from_path(MAINFORM_OWEN_ANALYZER_ID, pdf_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_owen_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform-owen")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform-owen")
            
            if use_mainform_owen_structured:
                print(f"\nAnalyzer: mainform-owen-structured (all pages)")
                result_id = self.analyze_file_from_path(MAINFORM_OWEN_STRUCTURED_ANALYZER_ID, pdf_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_mainform_owen_structured_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for mainform-owen-structured")
                else:
                    print(f"  ✗ Failed to initiate analysis with mainform-owen-structured")
            
            if use_supplement:
                print(f"\nAnalyzer: supplement (all pages)")
                result_id = self.analyze_file_from_path(SUPPLEMENT_ANALYZER_ID, pdf_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_supplement_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for supplement")
                else:
                    print(f"  ✗ Failed to initiate analysis with supplement")
            
            if use_supplement_structured:
                print(f"\nAnalyzer: supplement-structured (all pages)")
                result_id = self.analyze_file_from_path(SUPPLEMENT_STRUCTURED_ANALYZER_ID, pdf_path)
                
                if result_id:
                    result = self.get_analysis_result(result_id)
                    if result:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        output_file = os.path.join(
                            output_dir,
                            pdf_name,
                            f"{pdf_name}_supplement_structured_{timestamp}.json"
                        )
                        self.save_result(result, output_file)
                    else:
                        print(f"  ✗ Failed to get results for supplement-structured")
                else:
                    print(f"  ✗ Failed to initiate analysis with supplement-structured")


def find_pdf_files(directory: str) -> List[str]:
    """
    Find all PDF files in the specified directory.
    
    Args:
        directory: Directory to search
        
    Returns:
        List of PDF file paths
    """
    pdf_files = []
    if os.path.exists(directory):
        for file in os.listdir(directory):
            if file.lower().endswith('.pdf'):
                pdf_files.append(os.path.join(directory, file))
    return sorted(pdf_files)


def main():
    """Main function to process all PDFs."""
    
    # Validate configuration
    if not ENDPOINT or not API_KEY:
        print("✗ Error: Missing required environment variables")
        print("  Please set AZURE_CU_ENDPOINT and AZURE_CU_API_KEY in your .env file")
        return
    
    # Check if at least one analyzer is enabled
    if not (USE_MAINFORM_ANALYZER or USE_MAINFORM_STRUCTURED_ANALYZER or USE_MAINFORM_OWEN_ANALYZER or USE_MAINFORM_OWEN_STRUCTURED_ANALYZER or USE_SUPPLEMENT_ANALYZER or USE_SUPPLEMENT_STRUCTURED_ANALYZER):
        print("✗ Error: No analyzers enabled")
        print("  Enable at least one analyzer in your .env file")
        return
    
    # Determine processing mode
    any_mainform = USE_MAINFORM_ANALYZER or USE_MAINFORM_STRUCTURED_ANALYZER or USE_MAINFORM_OWEN_ANALYZER or USE_MAINFORM_OWEN_STRUCTURED_ANALYZER
    any_supplement = USE_SUPPLEMENT_ANALYZER or USE_SUPPLEMENT_STRUCTURED_ANALYZER
    both_enabled = any_mainform and any_supplement
    
    print("=" * 60)
    print("Content Understanding PDF Processor")
    print("=" * 60)
    print(f"Endpoint: {ENDPOINT}")
    print(f"API Version: {API_VERSION}")
    print(f"Inputs Directory: {INPUTS_DIR}")
    print(f"Outputs Directory: {OUTPUTS_DIR}")
    
    if both_enabled:
        mainform_types = []
        if USE_MAINFORM_ANALYZER:
            mainform_types.append("mainform")
        if USE_MAINFORM_STRUCTURED_ANALYZER:
            mainform_types.append("mainform-structured")
        if USE_MAINFORM_OWEN_ANALYZER:
            mainform_types.append("mainform-owen")
        if USE_MAINFORM_OWEN_STRUCTURED_ANALYZER:
            mainform_types.append("mainform-owen-structured")
        supplement_types = []
        if USE_SUPPLEMENT_ANALYZER:
            supplement_types.append("supplement")
        if USE_SUPPLEMENT_STRUCTURED_ANALYZER:
            supplement_types.append("supplement-structured")
        print(f"Mode: Split processing")
        print(f"  Page 1 → {', '.join(mainform_types)}")
        print(f"  Remaining → {', '.join(supplement_types)}")
    else:
        enabled = []
        if USE_MAINFORM_ANALYZER:
            enabled.append("mainform")
        if USE_MAINFORM_STRUCTURED_ANALYZER:
            enabled.append("mainform-structured")
        if USE_MAINFORM_OWEN_ANALYZER:
            enabled.append("mainform-owen")
        if USE_MAINFORM_OWEN_STRUCTURED_ANALYZER:
            enabled.append("mainform-owen-structured")
        if USE_SUPPLEMENT_ANALYZER:
            enabled.append("supplement")
        if USE_SUPPLEMENT_STRUCTURED_ANALYZER:
            enabled.append("supplement-structured")
        print(f"Mode: Full document processing with {', '.join(enabled)}")
    print("=" * 60)
    print(f"Endpoint: {ENDPOINT}")
    print(f"API Version: {API_VERSION}")
    print(f"Inputs Directory: {INPUTS_DIR}")
    print(f"Outputs Directory: {OUTPUTS_DIR}")
    
    if both_enabled:
        supplement_types = []
        if USE_SUPPLEMENT_ANALYZER:
            supplement_types.append("supplement")
        if USE_SUPPLEMENT_STRUCTURED_ANALYZER:
            supplement_types.append("supplement-structured")
        print(f"Mode: Split processing (page 1 -> mainform, remaining -> {', '.join(supplement_types)})")
    else:
        enabled = []
        if USE_MAINFORM_ANALYZER:
            enabled.append("mainform")
        if USE_SUPPLEMENT_ANALYZER:
            enabled.append("supplement")
        if USE_SUPPLEMENT_STRUCTURED_ANALYZER:
            enabled.append("supplement-structured")
        print(f"Mode: Full document processing with {', '.join(enabled)}")
    
    # Find PDF files
    pdf_files = find_pdf_files(INPUTS_DIR)
    
    if not pdf_files:
        print(f"\n✗ No PDF files found in '{INPUTS_DIR}'")
        print(f"  Please add PDF files to the inputs directory")
        return
    
    print(f"\nFound {len(pdf_files)} PDF file(s) to process:")
    for pdf in pdf_files:
        print(f"  - {Path(pdf).name}")
    
    # Process each PDF
    processor = ContentUnderstandingProcessor(ENDPOINT, API_KEY)
    
    for pdf_path in pdf_files:
        processor.process_pdf(
            pdf_path, 
            USE_MAINFORM_ANALYZER, 
            USE_MAINFORM_STRUCTURED_ANALYZER, 
            USE_MAINFORM_OWEN_ANALYZER,
            USE_MAINFORM_OWEN_STRUCTURED_ANALYZER,
            USE_SUPPLEMENT_ANALYZER, 
            USE_SUPPLEMENT_STRUCTURED_ANALYZER, 
            OUTPUTS_DIR
        )
    
    # Print summary
    print("\n" + "=" * 60)
    print("Processing Complete!")
    print("=" * 60)
    print(f"Results saved to: {OUTPUTS_DIR}")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()

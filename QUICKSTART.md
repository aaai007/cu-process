# Quick Start Guide

## Installation

```powershell
# Install dependencies
pip install -r requirements.txt

# Configure environment
Copy-Item .env.example .env
# Edit .env with your Azure credentials

# Create inputs directory
New-Item -ItemType Directory -Path ./inputs -Force
```

## Usage

### 1. Create Analyzers (One-time setup)
```powershell
python create_analyzers.py
```

### 2. Process PDFs
```powershell
# Add your PDF files to ./inputs/
python content_understanding.py
```

## Processing Modes

| Mainform | Supplement | Supplement-Structured | Behavior |
|----------|------------|-----------------------|----------|
| ✓ True   | Any        | Any                   | **Split Mode**: Page 1 → mainform, rest → supplement analyzers |
| ✗ False  | ✓ True     | ✗ False               | **Full Mode**: All pages → supplement (original) |
| ✗ False  | ✗ False    | ✓ True                | **Full Mode**: All pages → supplement-structured (recommended) |
| ✗ False  | ✓ True     | ✓ True                | **Full Mode**: All pages → both supplement analyzers |

**Recommended for supplements:** Use `USE_SUPPLEMENT_STRUCTURED_ANALYZER=true` for better extraction results.

## Output Files

Results saved to: `./outputs/<pdf-name>/<pdf-name>_<analyzer>_<timestamp>.json`

### Split Mode Example:
```
./outputs/
  └── my-k1-document/
      ├── my-k1-document_mainform_page1_20251031_120000.json
      └── my-k1-document_supplement_remaining_20251031_120030.json
```

### Full Mode Example:
```
./outputs/
  └── my-k1-document/
      └── my-k1-document_mainform_20251031_120000.json
```

## Key Features

✅ **Smart PDF Splitting**: Automatically splits PDFs when both analyzers are enabled  
✅ **Flexible Configuration**: Enable/disable analyzers via `.env`  
✅ **Batch Processing**: Processes all PDFs in `/inputs` directory  
✅ **Clean Outputs**: Organized by PDF name with timestamps  
✅ **Error Handling**: Detailed error messages and status tracking  
✅ **Temp File Cleanup**: Automatically cleans up split PDF files

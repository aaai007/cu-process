# Content Understanding PDF Processor

This project uses Azure Content Understanding to process PDF files.

## Files

- **`create_analyzers.py`** - Creates custom analyzers from JSON schema files
- **`content_understanding.py`** - Processes PDF files using the custom analyzers
- **`CU_WorkShop_Schema_MainForm.json`** - Schema for K-1 main form analyzer
- **`CU_WorkShop_Schema_Supplement_Owen.json`** - Schema for K-1 supplement analyzer (original string-based)
- **`CU_WorkShop_Schema_Supplement_Structured.json`** - Schema for K-1 supplement analyzer (improved array-based)

## Setup

### 1. Install Dependencies

```powershell
pip install -r requirements.txt
```

Or install individually:
```powershell
pip install requests python-dotenv PyMuPDF
```

**Note:** PyMuPDF (fitz) is used for splitting PDFs when both analyzers are enabled.

### 2. Configure Environment Variables

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```

2. Edit `.env` and add your Azure credentials:
   - `AZURE_CU_ENDPOINT`: Your Azure Content Understanding endpoint
   - `AZURE_CU_API_KEY`: Your Azure subscription key

### 3. Create Input Directory

```powershell
New-Item -ItemType Directory -Path ./inputs -Force
```

Place your PDF files in the `./inputs` directory.

## Usage

### Step 1: Create Custom Analyzers

Run this once to create the custom analyzers in Azure:

```powershell
python create_analyzers.py
```

This will:
- Read the JSON schema files
- Create three custom analyzers:
  - `k1-mainform-analyzer` (for main K-1 forms)
  - `k1-supplement-analyzer` (for supplement pages - original string-based)
  - `k1-supplement-structured-analyzer` (for supplement pages - improved array-based)

### Step 2: Process PDF Files

Process all PDFs in the `./inputs` directory:

```powershell
python content_understanding.py
```

This will:
- Scan the `./inputs` directory for PDF files
- Process each PDF based on the enabled analyzers (see Processing Modes below)
- Save results to `./outputs/<pdf-name>/`

## Processing Modes

The script operates in different modes depending on which analyzers are enabled:

### Split Mode (Both Analyzers Enabled)
When **both** `USE_MAINFORM_ANALYZER` and `USE_SUPPLEMENT_ANALYZER` are `true`:
- **First page** of each PDF → processed with **mainform analyzer**
- **Remaining pages** → processed with **supplement analyzer**
- Perfect for K-1 packages where page 1 is the main form and subsequent pages are supplemental

### Full Document Mode (Single Analyzer)
When **only one** analyzer is enabled:
- **All pages** of each PDF → processed with the enabled analyzer
- Use this when you have separate files for forms vs supplements, or want to test a single analyzer

**Examples:**
```env
# Split mode: Page 1 → mainform, rest → supplement
USE_MAINFORM_ANALYZER=true
USE_SUPPLEMENT_ANALYZER=true

# Full mode: All pages → mainform only
USE_MAINFORM_ANALYZER=true
USE_SUPPLEMENT_ANALYZER=false

# Full mode: All pages → supplement only
USE_MAINFORM_ANALYZER=false
USE_SUPPLEMENT_ANALYZER=true
```

## Configuration

Edit the `.env` file to configure:

### Analyzer Selection

Enable or disable specific analyzers:

```env
USE_MAINFORM_ANALYZER=true                      # Process with main form analyzer
USE_SUPPLEMENT_ANALYZER=false                   # Process with supplement analyzer (original)
USE_SUPPLEMENT_STRUCTURED_ANALYZER=true         # Process with supplement structured analyzer (recommended)
```

**Recommendation:** Use `USE_SUPPLEMENT_STRUCTURED_ANALYZER=true` for better extraction of supplemental statements. The structured analyzer uses an array-based schema that properly extracts headers, content, and box references as separate fields.

### Directory Configuration

```env
INPUTS_DIR=./inputs     # Where to find PDF files
OUTPUTS_DIR=./outputs   # Where to save results
```

## Output Format

Results are saved as JSON files with the following structure:

```json
{
  "id": "result-id",
  "status": "succeeded",
  "result": {
    "analyzerId": "k1-mainform-analyzer",
    "apiVersion": "2025-05-01-preview",
    "createdAt": "2025-10-31T12:00:00Z",
    "contents": [
      {
        "markdown": "...",
        "fields": {
          "Part1": { ... },
          "Part2": { ... },
          "Part3": { ... }
        }
      }
    ]
  }
}
```

## Troubleshooting

### "No PDF files found in './inputs'"

Make sure:
1. The `./inputs` directory exists
2. There are `.pdf` files in the directory

### "Missing required environment variables"

Make sure:
1. You copied `.env.example` to `.env`
2. You filled in `AZURE_CU_ENDPOINT` and `AZURE_CU_API_KEY`

### "Failed to create analyzer"

Check:
1. Your Azure credentials are correct
2. Your endpoint URL is correct (should include `https://`)
3. Your subscription has Content Understanding enabled

## Notes

- The analyzers only need to be created once (run `create_analyzers.py` once)
- You can process PDFs multiple times (run `content_understanding.py` as needed)
- Each run creates timestamped output files so previous results aren't overwritten
- Processing time depends on file size and complexity (usually 5-30 seconds per file)

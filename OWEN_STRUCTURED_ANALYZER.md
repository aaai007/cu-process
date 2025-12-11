# Owen's Structured MainForm Analyzer - Summary

## Overview
Created a new analyzer **`Owen-MainForm-Structured.json`** that combines:
- **Owen's Part 1/2/3 organizational structure** from `Owen-MainForm.json`
- **Supplement's array-based extraction approach** from `CU_WorkShop_Schema_Supplement_Structured.json`
- **Extract method** with structured fields (BoxLabel, FieldName, Content, etc.)

## Key Differences from Other Analyzers

| Analyzer | Method | Structure | Best For |
|----------|--------|-----------|----------|
| mainform (original) | extract | Flat strings | Legacy |
| mainform-structured | extract | 39 typed fields | Structured import |
| mainform-owen | **generate** | 3 JSON strings | AI-driven flexibility |
| **mainform-owen-structured** | **extract** | **3 arrays (Part1/2/3)** | **Structured + Organized** |

## Schema Structure

### Part 1: Partnership Information (Array)
Each item in array has:
- `BoxLabel` - Letter identifier (A, B, C, D)
- `FieldName` - Description of the field
- `Content` - Actual value

### Part 2: Partner Information (Array)
Each item in array has:
- `BoxLabel` - Letter identifier (E through N)
- `FieldName` - Description of the field
- `Content` - Full content including tables
- `HasTable` - Boolean flag for complex fields

### Part 3: Partner Share Items (Array)
Each item in array has:
- `BoxNumber` - Number 1-23
- `Code` - Letter code if applicable (A, B, C...)
- `FieldName` - Description
- `Amount` - Dollar value
- `HasStatement` - Boolean if references attachment
- `StatementReference` - Statement text if present

## Benefits

1. **Organized by Form Structure**: Maintains the K-1's Part 1/2/3 organization
2. **Array-Based**: Easy to iterate through fields programmatically
3. **Structured Extraction**: Uses `extract` method for reliable field identification
4. **Rich Metadata**: Includes box labels, field names, and flags (HasTable, HasStatement)
5. **Handles Complexity**: Captures table structures and attachments references
6. **Type Safety**: Boolean flags for table/statement detection

## Files Modified

1. **`Owen-MainForm-Structured.json`** - NEW schema file
2. **`create_analyzers.py`** - Added "mainform_owen_structured" configuration
3. **`content_understanding.py`** - Added full processing support
4. **`.env`** - Added `USE_MAINFORM_OWEN_STRUCTURED_ANALYZER` configuration

## Configuration

**Analyzer ID**: `k1-mainform-owen-structured-analyzer-v1`

**In `.env`**:
```properties
# Enable Owen's Structured analyzer (array-based Part1/2/3)
USE_MAINFORM_OWEN_STRUCTURED_ANALYZER=true
```

## Usage

### 1. Create the Analyzer:
```bash
python create_analyzers.py
```

### 2. Enable in `.env`:
```properties
USE_MAINFORM_OWEN_STRUCTURED_ANALYZER=true
```

### 3. Run Processing:
```bash
python content_understanding.py
```

### 4. View Results:
```bash
streamlit run viewer.py
```

## Output Structure Example

```json
{
  "Part1_PartnershipInformation": [
    {
      "BoxLabel": "A",
      "FieldName": "Partnership's employer identification number",
      "Content": "82-9875874"
    },
    {
      "BoxLabel": "B",
      "FieldName": "Partnership's name, address, city, state, and ZIP code",
      "Content": "Windy Place Properties, LLC\n987 Bankloft Street\nWichita KS 67207"
    }
  ],
  "Part2_PartnerInformation": [
    {
      "BoxLabel": "E",
      "FieldName": "Partner's SSN or TIN",
      "Content": "987-65-4321",
      "HasTable": false
    },
    {
      "BoxLabel": "J",
      "FieldName": "Partner's share of profit, loss, and capital",
      "Content": "Beginning: Profit 50%, Loss 50%, Capital 50%\nEnding: Profit 50%, Loss 50%, Capital 50%",
      "HasTable": true
    }
  ],
  "Part3_PartnerShareItems": [
    {
      "BoxNumber": "1",
      "Code": "",
      "FieldName": "Ordinary business income (loss)",
      "Amount": "0",
      "HasStatement": false,
      "StatementReference": ""
    },
    {
      "BoxNumber": "20",
      "Code": "Z",
      "FieldName": "Other information",
      "Amount": "",
      "HasStatement": true,
      "StatementReference": "* STMT"
    }
  ]
}
```

## Comparison Mode

You can enable multiple analyzers simultaneously to compare approaches:

```properties
# Compare generate vs extract methods
USE_MAINFORM_OWEN_ANALYZER=true
USE_MAINFORM_OWEN_STRUCTURED_ANALYZER=true

# With supplements
USE_SUPPLEMENT_STRUCTURED_ANALYZER=true
```

## Output Files

**Split mode**: `{pdf}_mainform_owen_structured_page1_{timestamp}.json`  
**Full mode**: `{pdf}_mainform_owen_structured_{timestamp}.json`

## Next Steps

1. Create analyzer: `python create_analyzers.py`
2. Enable in `.env` 
3. Process PDFs
4. Compare results between `mainform-owen` (generate) vs `mainform-owen-structured` (extract)
5. Use Streamlit viewer to see which approach works best for your use case

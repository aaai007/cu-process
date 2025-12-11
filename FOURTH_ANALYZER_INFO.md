# Fourth Analyzer - Main Form Structured

## What's New?

Added a fourth analyzer specifically designed for properly structured extraction of K-1 main form data.

## Key Improvement

**Problem with original mainform analyzer:**
- Defined `Part1`, `Part2`, and `Part3` as `type: "string"` 
- Asked AI to extract JSON objects in the description
- AI model got confused trying to put structured data into string fields
- Results were inconsistent or poorly formatted

**Solution with new mainform-structured analyzer:**
- Properly defined structured types for each part:
  - `Part1_PartnershipInfo`: Object with specific fields (EIN, Name, Address, etc.)
  - `Part2_PartnerInfo`: Nested object structure for partner details, shares, liabilities, capital analysis
  - `Part3_PartnerShareItems`: Array of objects for each K-1 line item

## Schema Comparison

### Original (String-based)
```json
{
  "Part1": {
    "type": "string",  // ❌ Wrong type for structured data
    "description": "a json object containing all of the information..."
  },
  "Part2": {
    "type": "string",  // ❌ Wrong type for structured data
    "description": "a json object containing all of the information..."
  },
  "Part3": {
    "type": "string",  // ❌ Wrong type for structured data
    "description": "a json object containing all of the information..."
  }
}
```

### New Structured (Object/Array-based)
```json
{
  "Part1_PartnershipInfo": {
    "type": "object",  // ✅ Correct type
    "properties": {
      "A_PartnershipEIN": { "type": "string" },
      "B_PartnershipName": { "type": "string" },
      "B_PartnershipAddress": { "type": "string" },
      "C_IRSCenter": { "type": "string" },
      "D_PubliclyTradedPartnership": { "type": "boolean" }
    }
  },
  "Part2_PartnerInfo": {
    "type": "object",  // ✅ Correct type with nested structures
    "properties": {
      "E_PartnerSSNorTIN": { "type": "string" },
      "F_PartnerName": { "type": "string" },
      "J_SharesOfProfitLossCapital": {
        "type": "object",
        "properties": {
          "Profit_Beginning": { "type": "number" },
          "Profit_Ending": { "type": "number" },
          // ... more nested fields
        }
      },
      "L_CapitalAccountAnalysis": {
        "type": "object",
        "properties": {
          "BeginningCapitalAccount": { "type": "number" },
          "EndingCapitalAccount": { "type": "number" }
          // ... more fields
        }
      }
      // ... more top-level fields
    }
  },
  "Part3_PartnerShareItems": {
    "type": "array",  // ✅ Correct type for repeating items
    "items": {
      "type": "object",
      "properties": {
        "BoxNumber": { "type": "string" },
        "Code": { "type": "string" },
        "Description": { "type": "string" },
        "Amount": { "type": "number" },
        "HasStatement": { "type": "boolean" }
      }
    }
  }
}
```

## Structure Benefits

### Part 1 - Partnership Info
Clean extraction of:
- Partnership EIN (Box A)
- Partnership name and address (Box B)
- IRS center (Box C)
- Publicly traded partnership checkbox (Box D)

### Part 2 - Partner Info
Properly nested structure for:
- Basic partner identification (SSN/TIN, name, address)
- Partner type and entity classification
- Shares of profit, loss, and capital (beginning & ending percentages)
- Liabilities (nonrecourse, qualified nonrecourse, recourse)
- Capital account analysis with all transactions
- Section 704(c) gain/loss tracking

### Part 3 - Partner Share Items
Array of all K-1 line items (boxes 1-20) with:
- Box number
- Code (A, B, C, etc.)
- Description
- Amount
- Flag indicating if statement is attached

## Files Created/Modified

### New Files:
1. **`CU_WorkShop_Schema_MainForm_Structured.json`** - New schema with proper object/array structure

### Modified Files:
1. **`create_analyzers.py`** - Added "mainform_structured" analyzer configuration
2. **`content_understanding.py`** - Added support for fourth analyzer
3. **`.env`** - Added `USE_MAINFORM_STRUCTURED_ANALYZER=true`
4. **`.env.example`** - Updated with fourth analyzer option

## Configuration

In your `.env` file:

```env
# Original mainform analyzer (string-based, less accurate)
USE_MAINFORM_ANALYZER=false

# New mainform structured analyzer (object-based, more accurate - RECOMMENDED)
USE_MAINFORM_STRUCTURED_ANALYZER=true

# Original supplement analyzer (string-based)
USE_SUPPLEMENT_ANALYZER=false

# New supplement structured analyzer (array-based - RECOMMENDED)
USE_SUPPLEMENT_STRUCTURED_ANALYZER=true
```

## Usage

### Step 1: Create the new analyzer
```powershell
python create_analyzers.py
```
This will create all 4 analyzers including `k1-mainform-structured-analyzer-v1`.

### Step 2: Process PDFs
```powershell
python content_understanding.py
```

## Split Mode Example

With both structured analyzers enabled:

```env
USE_MAINFORM_STRUCTURED_ANALYZER=true
USE_SUPPLEMENT_STRUCTURED_ANALYZER=true
```

**Processing behavior:**
- **Page 1** → `mainform-structured-analyzer` extracts:
  - Partnership info (Part 1)
  - Partner info (Part 2) with nested shares, liabilities, capital
  - All K-1 line items (Part 3) as structured array
  
- **Pages 2+** → `supplement-structured-analyzer` extracts:
  - All supplemental statements as array of objects with Header, Content, BoxReference

## Expected Output Structure

```json
{
  "fields": {
    "Part1_PartnershipInfo": {
      "type": "object",
      "valueObject": {
        "A_PartnershipEIN": { "valueString": "12-3456789" },
        "B_PartnershipName": { "valueString": "Example LLC" },
        "D_PubliclyTradedPartnership": { "valueBoolean": false }
      }
    },
    "Part2_PartnerInfo": {
      "type": "object",
      "valueObject": {
        "E_PartnerSSNorTIN": { "valueString": "987-65-4321" },
        "J_SharesOfProfitLossCapital": {
          "type": "object",
          "valueObject": {
            "Profit_Beginning": { "valueNumber": 11.32 },
            "Profit_Ending": { "valueNumber": 11.32 }
          }
        },
        "L_CapitalAccountAnalysis": {
          "type": "object",
          "valueObject": {
            "BeginningCapitalAccount": { "valueNumber": 137069 },
            "EndingCapitalAccount": { "valueNumber": 134704 }
          }
        }
      }
    },
    "Part3_PartnerShareItems": {
      "type": "array",
      "valueArray": [
        {
          "type": "object",
          "valueObject": {
            "BoxNumber": { "valueString": "1" },
            "Code": { "valueString": "" },
            "Description": { "valueString": "Ordinary business income (loss)" },
            "Amount": { "valueNumber": 12345.67 },
            "HasStatement": { "valueBoolean": false }
          }
        }
        // ... more line items
      ]
    }
  }
}
```

## Recommendations

✅ **Use structured analyzers (RECOMMENDED):**
```env
USE_MAINFORM_STRUCTURED_ANALYZER=true
USE_SUPPLEMENT_STRUCTURED_ANALYZER=true
```

❌ **Avoid original analyzers unless you need the old format:**
```env
USE_MAINFORM_ANALYZER=false
USE_SUPPLEMENT_ANALYZER=false
```

## Summary of All 4 Analyzers

| Analyzer | Type | Best For | Status |
|----------|------|----------|--------|
| `mainform` | Original (string) | Legacy/testing | ⚠️ Deprecated |
| `mainform-structured` | Object-based | Main K-1 forms | ✅ **Recommended** |
| `supplement` | Original (string) | Legacy/testing | ⚠️ Deprecated |
| `supplement-structured` | Array-based | Supplement pages | ✅ **Recommended** |

Use the **structured versions** for best results! 🎯

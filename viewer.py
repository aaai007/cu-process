import streamlit as st
import json
import os
from pathlib import Path
from datetime import datetime

st.set_page_config(page_title="K-1 Content Understanding Viewer", layout="wide")

def clean_fields(fields_dict):
    """Remove verbose fields like spans, pages, paragraphs while keeping extracted values"""
    cleaned = {}
    for key, value in fields_dict.items():
        if isinstance(value, dict):
            # Keep only the essential fields
            cleaned_value = {}
            if 'type' in value:
                cleaned_value['type'] = value['type']
            if 'valueString' in value:
                cleaned_value['value'] = value['valueString']
            elif 'valueNumber' in value:
                cleaned_value['value'] = value['valueNumber']
            elif 'valueBoolean' in value:
                cleaned_value['value'] = value['valueBoolean']
            elif 'valueArray' in value:
                # For arrays, recursively clean each item
                cleaned_array = []
                for item in value['valueArray']:
                    if isinstance(item, dict) and 'valueObject' in item:
                        cleaned_obj = {}
                        for obj_key, obj_value in item['valueObject'].items():
                            if isinstance(obj_value, dict):
                                if 'valueString' in obj_value:
                                    cleaned_obj[obj_key] = obj_value['valueString']
                                elif 'valueNumber' in obj_value:
                                    cleaned_obj[obj_key] = obj_value['valueNumber']
                                elif 'valueBoolean' in obj_value:
                                    cleaned_obj[obj_key] = obj_value['valueBoolean']
                        cleaned_array.append(cleaned_obj)
                cleaned_value['value'] = cleaned_array
            if 'confidence' in value:
                cleaned_value['confidence'] = round(value['confidence'], 3)
            cleaned[key] = cleaned_value
        elif isinstance(value, list):
            cleaned[key] = [clean_fields(item) if isinstance(item, dict) else item for item in value]
    return cleaned

def load_file_data(filepath):
    """Load and extract relevant data from JSON file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    result = data.get('result', {})
    
    # Extract metadata
    metadata = {
        'analyzer_id': result.get('analyzerId', 'Unknown'),
        'status': data.get('status', 'Unknown'),
        'created_at': result.get('createdAt', 'Unknown'),
        'warnings': result.get('warnings', [])
    }
    
    # Extract and clean fields
    contents = result.get('contents', [])
    if contents:
        fields = contents[0].get('fields', {})
        cleaned_fields = clean_fields(fields)
    else:
        cleaned_fields = {}
    
    return metadata, cleaned_fields

def get_all_pdf_folders():
    """Get all PDF output folders including subfolders"""
    outputs_dir = Path('outputs')
    if not outputs_dir.exists():
        return []
    
    pdf_folders = []
    
    # Walk through all directories
    for root, dirs, files in os.walk(outputs_dir):
        root_path = Path(root)
        # Check if this directory contains JSON files
        json_files = list(root_path.glob('*.json'))
        if json_files:
            # Get relative path from outputs directory
            relative_path = root_path.relative_to(outputs_dir)
            pdf_folders.append(str(relative_path))
    
    return sorted(pdf_folders)

def get_file_pairs(relative_folder_path):
    """Get mainform and supplement file pairs for a folder"""
    folder_path = Path('outputs') / relative_folder_path
    files = list(folder_path.glob('*.json'))
    
    mainform = None
    supplement = None
    
    for file in files:
        if 'mainform' in file.name.lower():
            mainform = file
        elif 'supplement' in file.name.lower():
            supplement = file
    
    return mainform, supplement

# Streamlit UI
st.title("📄 K-1 Content Understanding Results Viewer")
st.markdown("---")

# Sidebar for file selection
with st.sidebar:
    st.header("📁 Select Document")
    
    pdf_folders = get_all_pdf_folders()
    
    if not pdf_folders:
        st.error("No output folders found in ./outputs")
        st.stop()
    
    # Group folders by run/subfolder
    grouped_folders = {}
    for folder in pdf_folders:
        if '\\' in folder or '/' in folder:
            # This is in a subfolder
            parts = folder.replace('\\', '/').split('/')
            group = parts[0]
            name = '/'.join(parts[1:])
        else:
            # This is in root
            group = "📁 Root"
            name = folder
        
        if group not in grouped_folders:
            grouped_folders[group] = []
        grouped_folders[group].append((folder, name))
    
    # Let user select group first
    selected_group = st.selectbox(
        "Choose a run/folder:",
        sorted(grouped_folders.keys())
    )
    
    # Then select specific document within that group
    available_docs = grouped_folders[selected_group]
    selected_folder = st.selectbox(
        "Choose a document:",
        [folder for folder, name in available_docs],
        format_func=lambda x: x.replace('\\', '/').split('/')[-1].replace('_', ' ')
    )
    
    st.markdown("---")
    
    # Add comparison mode toggle
    comparison_mode = st.checkbox("🔄 Comparison Mode", help="Compare the same document from different runs")
    
    if comparison_mode:
        st.subheader("Select Second Document")
        
        selected_group_2 = st.selectbox(
            "Choose second run/folder:",
            sorted(grouped_folders.keys()),
            key="group2"
        )
        
        available_docs_2 = grouped_folders[selected_group_2]
        selected_folder_2 = st.selectbox(
            "Choose second document:",
            [folder for folder, name in available_docs_2],
            format_func=lambda x: x.replace('\\', '/').split('/')[-1].replace('_', ' '),
            key="folder2"
        )
    else:
        selected_folder_2 = None
    
    st.markdown("---")
    st.info("💡 **Tip**: This viewer shows cleaned extraction results without verbose fields like spans, pages, and paragraphs.")

if selected_folder:
    # Display title with current selection
    st.subheader(f"📍 Viewing: `{selected_folder}`")
    
    if selected_folder_2:
        st.subheader(f"📍 Comparing with: `{selected_folder_2}`")
        st.markdown("---")
        
        # Comparison mode - show two sets side by side
        main_tab, supp_tab = st.tabs(["📋 Main Form Comparison", "📑 Supplement Comparison"])
        
        with main_tab:
            col1, col2 = st.columns(2)
            
            with col1:
                folder_name = selected_folder.replace('\\', '/').split('/')[-1]
                st.header(f"First: {folder_name}")
                mainform_file, _ = get_file_pairs(selected_folder)
                if mainform_file:
                    try:
                        metadata, fields = load_file_data(mainform_file)
                        with st.expander("ℹ️ Metadata", expanded=False):
                            st.json(metadata)
                        fields_with_values = sum(1 for v in fields.values() if isinstance(v, dict) and 'value' in v and v['value'])
                        st.metric("Fields Extracted", f"{fields_with_values} / {len(fields)}")
                        st.json(fields)
                    except Exception as e:
                        st.error(f"Error: {e}")
                else:
                    st.warning("No mainform found")
            
            with col2:
                folder_name_2 = selected_folder_2.replace('\\', '/').split('/')[-1]
                st.header(f"Second: {folder_name_2}")
                mainform_file_2, _ = get_file_pairs(selected_folder_2)
                if mainform_file_2:
                    try:
                        metadata, fields = load_file_data(mainform_file_2)
                        with st.expander("ℹ️ Metadata", expanded=False):
                            st.json(metadata)
                        fields_with_values = sum(1 for v in fields.values() if isinstance(v, dict) and 'value' in v and v['value'])
                        st.metric("Fields Extracted", f"{fields_with_values} / {len(fields)}")
                        st.json(fields)
                    except Exception as e:
                        st.error(f"Error: {e}")
                else:
                    st.warning("No mainform found")
        
        with supp_tab:
            col1, col2 = st.columns(2)
            
            with col1:
                folder_name = selected_folder.replace('\\', '/').split('/')[-1]
                st.header(f"First: {folder_name}")
                _, supplement_file = get_file_pairs(selected_folder)
                if supplement_file:
                    try:
                        metadata, fields = load_file_data(supplement_file)
                        with st.expander("ℹ️ Metadata", expanded=False):
                            st.json(metadata)
                        if 'Statements' in fields and 'value' in fields['Statements']:
                            statements = fields['Statements']['value']
                            st.metric("Statements Found", len(statements))
                            for i, stmt in enumerate(statements, 1):
                                with st.expander(f"Statement {i}: {stmt.get('Header', 'No Header')}", expanded=False):
                                    st.json(stmt)
                        else:
                            st.info("No statements extracted")
                    except Exception as e:
                        st.error(f"Error: {e}")
                else:
                    st.warning("No supplement found")
            
            with col2:
                folder_name_2 = selected_folder_2.replace('\\', '/').split('/')[-1]
                st.header(f"Second: {folder_name_2}")
                _, supplement_file_2 = get_file_pairs(selected_folder_2)
                if supplement_file_2:
                    try:
                        metadata, fields = load_file_data(supplement_file_2)
                        with st.expander("ℹ️ Metadata", expanded=False):
                            st.json(metadata)
                        if 'Statements' in fields and 'value' in fields['Statements']:
                            statements = fields['Statements']['value']
                            st.metric("Statements Found", len(statements))
                            for i, stmt in enumerate(statements, 1):
                                with st.expander(f"Statement {i}: {stmt.get('Header', 'No Header')}", expanded=False):
                                    st.json(stmt)
                        else:
                            st.info("No statements extracted")
                    except Exception as e:
                        st.error(f"Error: {e}")
                else:
                    st.warning("No supplement found")
    
    else:
        # Single view mode
        mainform_file, supplement_file = get_file_pairs(selected_folder)
        
        # Display both files side by side
        col1, col2 = st.columns(2)
        
        with col1:
            st.header("📋 Main Form (Page 1)")
            if mainform_file:
                try:
                    metadata, fields = load_file_data(mainform_file)
                    
                    with st.expander("ℹ️ Metadata", expanded=False):
                        st.json(metadata)
                    
                    st.subheader("Extracted Fields")
                    
                    # Count fields with values
                    fields_with_values = sum(1 for v in fields.values() if isinstance(v, dict) and 'value' in v and v['value'])
                    total_fields = len(fields)
                    st.metric("Fields Extracted", f"{fields_with_values} / {total_fields}")
                    
                    # Display fields in an organized way
                    st.json(fields)
                    
                    # Download button
                    clean_folder_name = selected_folder.replace('/', '_').replace('\\', '_')
                    st.download_button(
                        label="⬇️ Download Clean JSON",
                        data=json.dumps(fields, indent=2),
                        file_name=f"{clean_folder_name}_mainform_clean.json",
                        mime="application/json"
                    )
                    
                except Exception as e:
                    st.error(f"Error loading mainform: {e}")
            else:
                st.warning("No mainform file found")
        
        with col2:
            st.header("📑 Supplement (Remaining Pages)")
            if supplement_file:
                try:
                    metadata, fields = load_file_data(supplement_file)
                    
                    with st.expander("ℹ️ Metadata", expanded=False):
                        st.json(metadata)
                    
                    st.subheader("Extracted Statements")
                    
                    # Count statements
                    if 'Statements' in fields and 'value' in fields['Statements']:
                        statements = fields['Statements']['value']
                        st.metric("Statements Found", len(statements))
                        
                        # Display each statement in a nice format
                        for i, stmt in enumerate(statements, 1):
                            with st.expander(f"Statement {i}: {stmt.get('Header', 'No Header')}", expanded=False):
                                st.json(stmt)
                    else:
                        st.info("No statements extracted")
                    
                    # Full JSON view
                    with st.expander("📊 Full JSON", expanded=False):
                        st.json(fields)
                    
                    # Download button
                    clean_folder_name = selected_folder.replace('/', '_').replace('\\', '_')
                    st.download_button(
                        label="⬇️ Download Clean JSON",
                        data=json.dumps(fields, indent=2),
                        file_name=f"{clean_folder_name}_supplement_clean.json",
                        mime="application/json"
                    )
                    
                except Exception as e:
                    st.error(f"Error loading supplement: {e}")
            else:
                st.warning("No supplement file found")
        
        st.markdown("---")
        
        # Side-by-side comparison section
        st.header("🔍 Quick Comparison")
        comp_col1, comp_col2 = st.columns(2)
        
        with comp_col1:
            if mainform_file:
                metadata_m, fields_m = load_file_data(mainform_file)
                fields_with_values_m = sum(1 for v in fields_m.values() if isinstance(v, dict) and 'value' in v and v['value'])
                avg_confidence_m = sum(v.get('confidence', 0) for v in fields_m.values() if isinstance(v, dict) and 'confidence' in v) / max(len(fields_m), 1)
                
                st.metric("Main Form Fields", fields_with_values_m)
                st.metric("Avg Confidence", f"{avg_confidence_m:.1%}")
        
        with comp_col2:
            if supplement_file:
                metadata_s, fields_s = load_file_data(supplement_file)
                if 'Statements' in fields_s and 'value' in fields_s['Statements']:
                    statements_count = len(fields_s['Statements']['value'])
                else:
                    statements_count = 0
                st.metric("Supplement Statements", statements_count)
                if 'Statements' in fields_s and 'confidence' in fields_s['Statements']:
                    st.metric("Confidence", f"{fields_s['Statements']['confidence']:.1%}")

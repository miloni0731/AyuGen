import os
import pandas as pd
import numpy as np
import statistics
import re

# Delimiters and patterns from your logic
DELIMITERS = ['/', ';', ':', '|']
SPECIAL_SYMBOLS_PATTERN = r'[<>+=/]'
EXP_PATTERN = r'[+-]?\d+(\.\d+)?[eE][+-]?\d+'  # exponent pattern


# -------------------------------------------------------------------
# 1) Detect target column (your logic)
# -------------------------------------------------------------------
def detect_target_column(df: pd.DataFrame) -> str | None:
    """
    Detects target column using frequency of keyword occurrence
    and returns best matched column name or None.
    """
    keyword_patterns = ['pathogenic', 'benign', 'likely pathogenic', 'likely benign']
    best_match, max_count = None, 0

    for col in df.columns:
        col_values = df[col].astype(str).str.lower().str.replace('_', ' ')
        match_count = sum(col_values.str.contains('|'.join(keyword_patterns), na=False))
        if match_count > max_count:
            max_count = match_count
            best_match = col

    return best_match


# -------------------------------------------------------------------
# 2) Delimiter detection (your logic)
# -------------------------------------------------------------------
def detect_delimiter_issues(df: pd.DataFrame):
    delimiter_issues = {}
    for col in df.columns:
        if df[col].dtype == object:
            series = df[col].dropna().astype(str)
            if len(series) == 0:
                continue
            sample = series.sample(min(100, len(series)))
            for delim in DELIMITERS:
                if sample.str.contains(delim).any():
                    delimiter_issues.setdefault(col, []).append(delim)
    return delimiter_issues


# -------------------------------------------------------------------
# 3) Clean single cell value (your mean/mode logic)
# -------------------------------------------------------------------
def clean_cell_value_strict(value, delimiter):
    if pd.isna(value) or not isinstance(value, str) or delimiter not in value:
        return value

    parts = [p.strip() for p in value.split(delimiter) if p.strip() not in ['', '.']]
    if not parts:
        return np.nan

    # numeric → mean
    try:
        nums = list(map(float, parts))
        return round(sum(nums) / len(nums), 4)
    except ValueError:
        # categorical → mode
        try:
            return statistics.mode(parts)
        except statistics.StatisticsError:
            return parts[0]  # fallback


# -------------------------------------------------------------------
# 4) Apply delimiter cleaning to dataframe (your logic)
# -------------------------------------------------------------------
def clean_dataframe_delimiters_strict(df: pd.DataFrame, delimiter_issues: dict) -> pd.DataFrame:
    cleaned_df = df.copy()
    for col, delimiters in delimiter_issues.items():
        for delim in delimiters:
            cleaned_df[col] = cleaned_df[col].apply(lambda val: clean_cell_value_strict(val, delim))
    return cleaned_df


# -------------------------------------------------------------------
# 5) Remove commas from all string cells (your logic)
# -------------------------------------------------------------------
def remove_commas_from_cells(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].astype(str).str.replace(',', '', regex=False)
    return df


# -------------------------------------------------------------------
# 6) Drop columns with special symbols (your logic)
# -------------------------------------------------------------------
def drop_special_symbol_columns(df: pd.DataFrame):
    drop_cols = []
    for col in df.columns:
        try:
            series = df[col].dropna().astype(str)
            if len(series) == 0:
                continue
            sample = series.sample(min(100, len(series)))
            if sample.str.contains(SPECIAL_SYMBOLS_PATTERN).any():
                drop_cols.append(col)
        except Exception:
            continue

    df = df.drop(columns=drop_cols, errors='ignore')
    return df, drop_cols


# -------------------------------------------------------------------
# 7) Handle missing values + semicolon multi-values + exponent/symbol drops
#    (your handle_missing_values logic, adapted for optional target_col)
# -------------------------------------------------------------------
def handle_missing_values(df: pd.DataFrame, target_col: str | None):
    """
    Your original handle_missing_values logic, with:
    - dtype-based categorization
    - target_col excluded from dropping
    - semicolon multi-values -> mean/mode
    - exponent & special symbol columns dropped (except target)
    """

    # Replace '.' with NA
    df.replace('.', pd.NA, inplace=True)

    # classify columns
    categorical_cols = df.select_dtypes(include=['object', 'bool', 'category']).columns.tolist()
    numerical_cols = df.select_dtypes(include=['int64']).columns.tolist()
    float_cols = df.select_dtypes(include=['float64']).columns.tolist()

    # remove target from lists if provided
    if target_col is not None:
        categorical_cols = [col for col in categorical_cols if col != target_col]
        numerical_cols = [col for col in numerical_cols if col != target_col]
        float_cols = [col for col in float_cols if col != target_col]

    # fill missing values
    if categorical_cols:
        df[categorical_cols] = df[categorical_cols].fillna('Unknown')
    if numerical_cols:
        df[numerical_cols] = df[numerical_cols].apply(lambda x: x.fillna(x.median()))
    if float_cols:
        df[float_cols] = df[float_cols].apply(lambda x: x.fillna(x.median()))

    # semicolon multi-value handling (your logic)
    for col in df.columns:
        if df[col].astype(str).str.contains(';', na=False).any():
            if col in numerical_cols + float_cols:
                df[col] = df[col].astype(str).apply(
                    lambda x: sum(map(float, x.split(';'))) / len(x.split(';')) if ';' in x else x
                )
            elif col in categorical_cols:
                df[col] = df[col].astype(str).apply(
                    lambda x: max(set(x.split(';')), key=x.split(';').count) if ';' in x else x
                )

    # exponent + special symbols → drop columns (your logic)
    exp_pattern = EXP_PATTERN
    special_symbols = r'[>=]'  # from your code

    cols_to_drop = []
    for col in df.columns:
        if target_col is not None and col == target_col:
            continue

        col_str = df[col].astype(str)

        if col_str.str.contains(exp_pattern, na=False, regex=True).any():
            cols_to_drop.append(col)
        elif col_str.str.contains(special_symbols, na=False, regex=True).any():
            cols_to_drop.append(col)

    df.drop(columns=list(set(cols_to_drop)), inplace=True)
    print(f"After removing complex columns (exponentiation & special symbols), shape: {df.shape}")

    return df, categorical_cols, numerical_cols, float_cols


# -------------------------------------------------------------------
# 8) MAIN ENTRY: preprocess_tsv_to_csv (your function, now extended)
# -------------------------------------------------------------------
def preprocess_tsv_to_csv(tsv_path: str, output_csv_path: str, target_col: str | None = None):
    """
    End-to-end preprocessing:
    - Load TSV
    - Delimiter detection & cleaning
    - Remove commas
    - Drop special symbol columns
    - Handle missing values + semicolon logic + exponent/special drops
    - Save CSV
    """

    df = pd.read_csv(tsv_path, sep='\t', dtype=str)
    print(f"✅ Loaded TSV: {tsv_path} → shape: {df.shape}")

    # 1) Delimiter issues
    delimiter_issues = detect_delimiter_issues(df)
    df = clean_dataframe_delimiters_strict(df, delimiter_issues)
    print(f"✅ Cleaned delimiter columns: {list(delimiter_issues.keys())}")

    # 2) Remove commas
    df = remove_commas_from_cells(df)
    print("✅ Commas removed from string fields")

    # 3) Drop columns with special symbols (FIRST pass, your original logic)
    df, dropped = drop_special_symbol_columns(df)
    print(f"🧹 Dropped columns with special symbols (pattern {SPECIAL_SYMBOLS_PATTERN}): {dropped}")

    # 4) Handle missing values + semicolon mean/mode + exponent/symbol drop (your big logic)
    df, categorical_cols, numerical_cols, float_cols = handle_missing_values(df, target_col)
    print(f"✅ Missing values handled. cat={len(categorical_cols)}, num={len(numerical_cols)}, float={len(float_cols)}")

    # 5) Save final CSV
    df.to_csv(output_csv_path, index=False)
    print(f"✅ Final CSV saved: {output_csv_path}")

    return output_csv_path

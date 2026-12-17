"""Fonte biológica única; IDs da planilha são preservados, nunca renumerados."""
from pathlib import Path
import os
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BIO_FILE = Path(os.environ.get('SOCIOBIO_BIO', ROOT / 'docs/especies de interesse - rev 1.xlsx'))

def read_sheet(path, name):
    with pd.ExcelFile(path) as book:
        matches = [s for s in book.sheet_names if s.strip() == name.strip()]
        if len(matches) != 1:
            raise ValueError(f'Aba ausente ou ambígua: {name}')
        df = pd.read_excel(book, sheet_name=matches[0])
    df.columns = df.columns.astype(str).str.strip()
    if df.columns.duplicated().any():
        raise ValueError('Cabeçalhos duplicados após remoção de espaços')
    return df

def validate_ids(df, column):
    values = pd.to_numeric(df[column], errors='coerce')
    invalid = values.isna() | (values <= 0) | (values % 1 != 0)
    if invalid.any() or values.duplicated().any():
        raise ValueError(f'{column}: IDs ausentes, inválidos ou duplicados; geração interrompida')
    df = df.copy()
    df[column] = values.astype('int64')
    return df

def load_species():
    return validate_ids(read_sheet(BIO_FILE, 'Informações sobre as espécies'), 'speciesID')

def load_connections():
    return read_sheet(BIO_FILE, 'Conexão com Políticas Públicas')

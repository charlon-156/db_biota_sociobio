###############################################################
# Dev.: Charlon F. Monteiro
# project: Banco de Dados Sociobiodiversidade
# file: insert_pp-species.py
# description: Generates SQL commands linking public policies to species
#              using biological criteria defined in Excel spreadsheets.
# Last update: 2026-10-23
###############################################################

import pandas as pd
from utils.data import load_species, load_connections, validate_ids, ROOT
from utils.base import SQLGenerator
from utils.helpers import normalize_key


file_pp = "docs/public_policies.xlsx"
sheet_conn = "Conexão com Políticas Públicas"
sheet_species = "Informações sobre as espécies "
output_sql = "inserts_public_policies_species.sql"

# Carrega os dados de origem para a geração dos comandos SQL.
df_conn = load_connections()
df_pp = validate_ids(pd.read_excel(ROOT / file_pp), "resourceID")

df_sp = load_species()

db = SQLGenerator(df_conn)

# mapa de dados das políticas públicas do Excel
map_pp = {}
for _, policy in df_pp.iterrows():
    title_key = normalize_key(policy["title"])
    if title_key:
        map_pp.setdefault(title_key, []).append(int(policy["resourceID"]))

# Controla os vínculos já gerados para evitar duplicidades nesta execução.
seen = set()

for i, row in df_conn.iterrows():
    title = normalize_key(row["title"])
    species_col = str(row["speciesInformationColumn"]).strip()
    link_value = row["biologicalLink"]

    if title not in map_pp:
        db.add_error({
            "linha_excel": i + 2,
            "erro": "Título não encontrado",
            "title": row["title"]
        })
        continue

    candidates = map_pp[title]
    if len(candidates) != 1:
        db.add_error({
            "linha_excel": i + 2,
            "erro": "Título ambíguo: definir resourceID na aba de conexões",
            "title": row["title"],
            "candidatos": "//".join(map(str, candidates))
        })
        # Se a planilha passar a trazer resourceID, aceita somente um candidato válido.
        explicit = pd.to_numeric(row.get("resourceID"), errors="coerce")
        if pd.isna(explicit) or explicit not in candidates:
            continue
        db.erros.pop()
        resource_id = int(explicit)
    else:
        resource_id = candidates[0]

    # caso ALL
    if str(species_col).strip().lower() == "all":

        all_species = df_sp["speciesID"].dropna().astype(int)

        for sid in all_species:
            key = (resource_id, sid)

            if key not in seen:
                db.add_insert(
                    f"INSERT INTO public_policies_species (resourceID, speciesID) VALUES ({resource_id}, {sid});"
                )
                seen.add(key)

        continue

    if normalize_key(species_col) == "threatenedstatusiucn":

        IUCN_TARGET = {"ew", "cr", "en", "vu"}

        matches = []

        for _, sp_row in df_sp.iterrows():

            cell = sp_row["threatenedStatusIUCN"]

            if pd.isna(cell):
                continue

            values = [normalize_key(v) for v in str(cell).split("//")]

            # se QUALQUER categoria bater
            if any(v in IUCN_TARGET for v in values):
                matches.append(int(sp_row["speciesID"]))

        if not matches:
            db.add_error({
                "linha_excel": i + 2,
                "erro": "Nenhuma espécie ameaçada encontrada",
                "column": "threatenedStatusIUCN"
            })
            continue

        for sid in matches:
            key = (resource_id, sid)

            if key not in seen:
                db.add_insert(
                    f"INSERT INTO public_policies_species (resourceID, speciesID) VALUES ({resource_id}, {sid});"
                )
                seen.add(key)

        continue

    # valida coluna
    if species_col not in df_sp.columns:
        db.add_error({
            "linha_excel": i + 2,
            "erro": "Coluna inexistente",
            "column": species_col
        })
        continue

    target = normalize_key(link_value)

    matches = []

    for _, sp_row in df_sp.iterrows():

        cell = sp_row[species_col]

        if pd.isna(cell):
            continue

        values = [normalize_key(v) for v in str(cell).split("//")]

        if target in values:
            matches.append(int(sp_row["speciesID"]))

    if not matches:
        db.add_error({
            "linha_excel": i + 2,
            "erro": "Nenhuma espécie correspondeu",
            "column": species_col,
            "value": link_value
        })
        continue

    for sid in matches:
        key = (resource_id, sid)

        if key not in seen:
            db.add_insert(
                f"INSERT INTO public_policies_species (resourceID, speciesID) VALUES ({resource_id}, {sid});"
            )
            seen.add(key)

# CSV usado pelo R: gerado da mesma coleção de vínculos do SQL.
pd.DataFrame(sorted(seen), columns=["resourceID", "speciesID"]).to_csv(
    ROOT / "docs/public_policies_species.csv", index=False, encoding="utf-8"
)

# Output
db.save_sql(output_sql)
db.report()
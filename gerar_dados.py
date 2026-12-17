"""Execute da pasta do projeto: python gerar_dados.py. Não conecta ao banco."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SCRIPTS = ['insert_species.py', 'insert_species-fk.py', 'insert_pp.py',
           'insert_pp-fk.py', 'insert_pp-species.py', 'insert_municipality.py',
           'insert_climate-mun.py', 'insert_mun-ugrhi.py', 'insert_pp-municipality.py']

def main():
    os.chdir(ROOT)
    # SQLGenerator remove o relatório antigo quando a geração não tem erros.
    for script in SCRIPTS:
        subprocess.run([sys.executable, script], check=True)
    errors = sorted((ROOT / 'sql/error').glob('errors-*.csv'))
    if errors:
        print('\nGERAÇÃO COM PENDÊNCIAS: revise sql/error antes de importar ou analisar.')
        return 2
    print('\nGeração concluída. Confira o esquema e os IDs das tabelas de domínio antes da carga.')
    return 0

if __name__ == '__main__':
    sys.exit(main())

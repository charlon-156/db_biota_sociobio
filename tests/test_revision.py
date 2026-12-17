import re
import sqlite3
import unittest
import pandas as pd
from utils.data import ROOT, load_species, validate_ids

class RevisionTests(unittest.TestCase):
    def test_retained_data_and_ids(self):
        old = pd.read_excel(ROOT / 'docs/dados_biologicos_anterior.xlsx', sheet_name='Informações sobre as espécies ').set_index('speciesID')
        new = load_species().set_index('speciesID')
        self.assertEqual(set(old.index) - set(new.index), {2, 10, 13, 24, 25, 27})
        pd.testing.assert_frame_equal(old.loc[new.index], new, check_dtype=False)

    def test_reject_bad_ids(self):
        for ids in ([1, 1], [1, None], [1, 1.5], [0, 2]):
            with self.assertRaises(ValueError):
                validate_ids(pd.DataFrame({'speciesID': ids}), 'speciesID')

    def test_sql_and_csv_have_same_valid_links(self):
        ids = set(load_species().speciesID)
        pp = pd.read_excel(ROOT / 'docs/public_policies.xlsx')
        text = (ROOT / 'sql/inserts_public_policies_species.sql').read_text()
        pairs = [(int(a), int(b)) for a, b in re.findall(r'VALUES \((\d+), (\d+)\)', text)]
        csv = pd.read_csv(ROOT / 'docs/public_policies_species.csv')
        self.assertEqual(set(pairs), set(csv.itertuples(index=False, name=None)))
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertTrue({b for a,b in pairs} <= ids)
        self.assertTrue({a for a,b in pairs} <= set(pp.resourceID))
        self.assertFalse({a for a,b in pairs} & {2, 80, 24, 79})

    def test_species_sql_preserves_gaps(self):
        text = (ROOT / 'sql/inserts_species.sql').read_text()
        columns = re.search(r'INSERT INTO species \((.*?)\)', text).group(1).split(', ')
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE species (' + ', '.join(c + (' INTEGER PRIMARY KEY' if c == 'speciesID' else ' TEXT') for c in columns) + ')')
        db.executescript(text)
        self.assertEqual({r[0] for r in db.execute('SELECT speciesID FROM species')}, set(load_species().speciesID))

if __name__ == '__main__':
    unittest.main()

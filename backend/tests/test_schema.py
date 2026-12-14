"""Schema-only tests; no credentials, no network, no live database."""
import sqlite3
import unittest
from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / 'migrations' / '001_initial.sql'

class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript(SQL.read_text(encoding='utf-8'))
        self.db.executemany('INSERT INTO accounts VALUES (?,?,?,?,?,?)', [('o','Owner','OWNER','test-hash-o','ACTIVE',1),('a','Admin','ADMIN','test-hash-a','ACTIVE',1)])
        self.db.executemany('INSERT INTO devices VALUES (?,?,?,?,?,?)', [('d1','o','Phone','test-d1',1,None),('d2','o','Tablet','test-d2',1,None),('d3','a','Phone','test-d3',1,None)])
        self.session('s1','o','d1')
        self.session('s2','a','d3')
    def tearDown(self): self.db.close()
    def session(self, sid, account, device, guest=None):
        self.db.execute('INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?)',(sid,account,device,guest,'test-token-'+sid,'ACTIVE',2,100,None,None))
    def gathering(self): self.db.execute("INSERT INTO gatherings VALUES ('g','Dinner','o',2,NULL,0)")
    def guest(self):
        self.gathering()
        self.db.execute("INSERT INTO access_requests VALUES ('r','g','Visitor','test-handle','REDEEMED',2,100,'o')")
        self.db.execute("INSERT INTO guest_access VALUES ('g1','r','g','Visitor','o',3,NULL,NULL)")
    def lease(self, lid, sid): self.db.execute('INSERT INTO control_leases(id,session_id,granted_at,deadline) VALUES (?,?,?,?)',(lid,sid,3,33))
    def test_foreign_keys(self): self.assertEqual(self.db.execute('PRAGMA foreign_keys').fetchone()[0],1)
    def test_one_account_session(self):
        with self.assertRaises(sqlite3.IntegrityError): self.session('s3','o','d2')
    def test_device_account_match(self):
        with self.assertRaises(sqlite3.IntegrityError): self.session('s3','o','d3')
    def test_identity_exclusive(self):
        self.guest()
        with self.assertRaises(sqlite3.IntegrityError): self.session('s3','o','d2','g1')
    def test_one_guest_session(self):
        self.guest(); self.session('s3',None,None,'g1')
        with self.assertRaises(sqlite3.IntegrityError): self.session('s4',None,None,'g1')
    def test_one_lease(self):
        self.lease('l1','s1')
        with self.assertRaises(sqlite3.IntegrityError): self.lease('l2','s2')
    def test_switch_and_generation(self):
        self.lease('l1','s1')
        self.db.execute("UPDATE control_leases SET ended_at=4,end_reason='SWITCH' WHERE id='l1'")
        self.db.execute("UPDATE sessions SET status='REVOKED',ended_at=4 WHERE id='s1'")
        self.session('s3','o','d2'); self.lease('l2','s3')
        self.assertEqual(self.db.execute('SELECT generation FROM control_leases ORDER BY generation').fetchall(),[(1,),(2,)])
    def test_inactive_session_lease(self):
        self.db.execute("UPDATE sessions SET status='REVOKED',ended_at=4 WHERE id='s1'")
        with self.assertRaises(sqlite3.IntegrityError): self.lease('l1','s1')
    def test_owner_protected(self):
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("UPDATE accounts SET role='ADMIN' WHERE id='o'")
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("INSERT INTO accounts VALUES ('o2','Another','OWNER','test','ACTIVE',1)")
    def test_one_gathering(self):
        self.gathering()
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("INSERT INTO gatherings VALUES ('g2','Dinner','a',2,NULL,0)")
    def test_closed_party(self):
        self.gathering()
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("UPDATE gatherings SET ended_at=4,party_mode_enabled=1 WHERE id='g'")
    def test_guest_permission_allowlist(self):
        self.guest()
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("INSERT INTO guest_permissions VALUES ('g1','MOUSE')")
    def test_duplicate_vote(self):
        self.gathering(); self.db.execute("INSERT INTO music_requests VALUES ('m','g','s1','Song',NULL,NULL,'PENDING',3)")
        self.db.execute("INSERT INTO votes VALUES ('v1','m','o',NULL,4)")
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("INSERT INTO votes VALUES ('v2','m','o',NULL,4)")
    def test_integrity(self):
        self.assertEqual(self.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(),[])

if __name__ == '__main__': unittest.main(verbosity=2)

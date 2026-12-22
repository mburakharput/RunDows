import tempfile, unittest, zipfile
from pathlib import Path
from rundows.services import inspect_backup, restore_backup, list_backups
class BackupPreviewTests(unittest.TestCase):
    def test_preview_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);archive=base/'backup.zip';dest=base/'restored'
            with zipfile.ZipFile(archive,'w') as z:z.writestr('a/b.txt','hello')
            info=inspect_backup(archive,dest)
            self.assertEqual(info['count'],1)
            self.assertEqual(len(info['sha256']),64)
            self.assertEqual(restore_backup(archive,dest),1)
            self.assertEqual((dest/'a'/'b.txt').read_text(),'hello')
            with self.assertRaises(ValueError):inspect_backup(archive,dest)
            self.assertIn(archive,list_backups(base))
    def test_reject_traversal_and_windows_special(self):
        for name in ('../evil.txt','CON.txt','x\\y.txt','a/../b.txt'):
            with self.subTest(name=name),tempfile.TemporaryDirectory() as tmp:
                z=Path(tmp)/'x.zip'
                with zipfile.ZipFile(z,'w') as f:f.writestr(name,'no')
                if '\\' in name:
                    # Python on Windows may normalize backslashes while creating ZIPs.
                    # Force a literal backslash into the archive's local + central headers.
                    raw=z.read_bytes()
                    normalized=name.replace('\\', '/')
                    assert len(normalized.encode()) == len(name.encode())
                    raw=raw.replace(normalized.encode(),name.encode())
                    z.write_bytes(raw)
                assert z.read_bytes().count(name.encode('utf-8')) >= 2, 'Ham ZIP başlıkları beklenen adı içermeli'
                with self.assertRaises(ValueError):inspect_backup(z)
if __name__=='__main__':unittest.main()

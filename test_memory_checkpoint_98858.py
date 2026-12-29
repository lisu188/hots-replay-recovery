from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from package_checkpoint_98858 import write_verified


class InMemoryPackage(TestCase):
    def test_exact_archive_and_no_overwrite(self):
        items={"b.txt":b"two","a.bin":bytes(range(256))*3}
        buf=BytesIO()
        receipt=write_verified(items,buf)
        self.assertEqual(buf.tell(),0)
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"archive.zip"
            self.assertEqual(write_verified(items,out),receipt)
            self.assertEqual(buf.getvalue(),out.read_bytes())
            with self.assertRaises(FileExistsError):
                write_verified(items,out)
        with ZipFile(buf) as archive:
            self.assertEqual(items,{k:archive.read(k) for k in archive.namelist()})
        buf.seek(0)
        with self.assertRaises(ValueError):
            write_verified(items,buf)
        buf=BytesIO()
        buf.seek(5)
        with self.assertRaises(ValueError):
            write_verified(items,buf)

import pathlib, shutil, subprocess, tempfile, unittest, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
@unittest.skipUnless(shutil.which('java'),'Java absent')
class PluginInventoryTests(unittest.TestCase):
 def test_actual_inventory_and_lock(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp);plugins=root/'plugins';plugins.mkdir()
   for name,version in [('sample','1.2'),('dependency','2.3')]:
    with zipfile.ZipFile(plugins/(name+'.jpi'),'w') as archive:
     archive.writestr('META-INF/MANIFEST.MF',f'Manifest-Version: 1.0\r\nShort-Name: {name}\r\nPlugin-Version: {version}\r\n\r\n')
   requested=root/'requested.txt';requested.write_text('sample\n');lock=root/'lock.txt';lock.write_text('dependency:2.3\nsample:1.2\n')
   base=['java',str(ROOT/'jenkins/PluginInventory.java'),str(plugins),str(requested)]
   result=subprocess.run(base+[str(lock)],capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(result.stdout,lock.read_text())
   lock.write_text('dependency:2.4\nsample:1.2\n');self.assertNotEqual(subprocess.run(base+[str(lock)],capture_output=True).returncode,0)
   requested.write_text('missing\n');self.assertNotEqual(subprocess.run(base,capture_output=True).returncode,0)

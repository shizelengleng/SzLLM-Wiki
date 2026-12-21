from pathlib import Path
import sys, tempfile, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import practice, records, source_changes


class Progress(unittest.TestCase):
    def test_assess(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            book={'topics':[dict(id='abc',title='树')]}
            records.write(root/'course.json',book)
            practice.self_assess(root,'abc','初步理解','')
            self.assertIn('自评：初步理解',practice.progress(root,book,{},[],'token'))
            with self.assertRaises(ValueError):
                practice.self_assess(root,'abc','正在巩固','')
            practice.self_assess(root,'abc','','初步理解')
            self.assertIn('尚未接触',practice.progress(root,book,{},[],'token'))
            self.assertEqual(records.load(root/'course.json'),book)

    def test_changes(self):
        manifest=[dict(source='a',sha256='x'),dict(source='b',sha256='y')]
        result=source_changes.compare(manifest,{'c':'x','b':'z'},[dict(id='t',source='b')])
        self.assertEqual([r['status'] for r in result],['moved','changed'])
        self.assertEqual(result[1]['topics'],['t'])
        self.assertEqual(source_changes.compare(manifest,{'c':'x','d':'x'})[0]['status'],'ambiguous')

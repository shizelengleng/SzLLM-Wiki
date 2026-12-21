import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import course_revision as rev
import records as db
import study
import knowledge as kb
import test_knowledge


class Revision(unittest.TestCase):
    setUp = test_knowledge.WikiTest.setUp

    def plan(self, question=False):
        draft = copy.deepcopy(self.book)
        for t in draft['topics'][:2]:
            t['body'] += ' x²'
        if question:
            draft['topics'][0]['questions'][0]['explain'] += '!'
        db.write(self.root/'draft.json', draft)
        return rev.run(self.root,'propose',self.root/'draft.json',reason='公式',evidence='p.1')['id']

    def test_partial(self):
        key = self.plan()
        self.assertEqual(rev.run(self.root,'apply',key,['stack'])['changed'],['stack'])
        self.assertFalse(rev.run(self.root,'apply',key,['stack'])['changed'])
        self.book['topics'][1]['body'] += '另改'
        self.book['topics'][0]['body'] += ' x²'
        study.publish(self.root,self.book)
        self.assertEqual(rev.run(self.root,'undo',key,['stack'])['changed'],['stack'])
        current = db.load(self.root/'course.json')['topics']
        self.assertTrue(current[1]['body'].endswith('另改'))
        self.assertFalse(current[0]['body'].endswith(' x²'))

    def test_page_conflict(self):
        key = self.plan()
        db.save(kb.topicfile(self.root,self.t),'手写')
        self.assertEqual(rev.run(self.root,'apply',key,['stack','queue']),
                         dict(changed=['queue'],conflicts=['stack']))
        self.assertEqual(kb.read(self.root,self.t),'手写')

    def test_restart(self):
        key = self.plan()
        write = db.write
        def crash(path, value):
            if path.name == 'course.json':
                raise SystemExit()
            write(path,value)
        with patch.object(db,'write',crash), self.assertRaises(SystemExit):
            rev.run(self.root,'apply',key,['stack'])
        rev.run(self.root,'recover')
        self.assertEqual(kb.read(self.root,self.t),self.t['body'].strip())
        self.assertEqual(rev.run(self.root,'apply',key,['stack'])['changed'],['stack'])

    def test_attempt(self):
        qkey,_,q = next(study.items(self.book))
        token = 'a'*32
        study.submit(self.root,qkey,token,q['answer'],'','',False)
        key = self.plan(True)
        self.assertEqual(rev.run(self.root,'apply',key,['stack','queue'])['conflicts'],['stack'])
        rev.run(self.root,'regrade',token,['wrong'],reason='复核')
        grades = rev.run(self.root,'grades',token)
        self.assertEqual(grades['original'],'correct')
        self.assertEqual(grades['history'][0]['result'],'wrong')
        self.assertEqual(db.rows(self.root,'attempts')[0][0]['payload']['result'],'correct')

    def test_single_character_and_reject(self):
        draft = copy.deepcopy(self.book)
        draft['topics'][0]['body'] += '²'
        db.write(self.root/'draft.json', draft)
        key = rev.run(self.root,'propose',self.root/'draft.json',reason='公式',evidence='p.1')['id']
        rev.run(self.root,'reject',key,['stack'])
        self.assertFalse(rev.run(self.root,'apply',key,['stack'])['changed'])
        self.assertEqual(db.load(self.root/'course.json'),self.book)

    def test_changed_source_location(self):
        key = self.plan()
        self.refs[0]['folder'] = 'moved'
        db.write(self.root/'manifest.json',self.refs)
        self.assertEqual(rev.run(self.root,'apply',key,['stack'])['conflicts'],['stack'])

    def test_restart_after_commit(self):
        key = self.plan()
        write = db.write
        def crash(path, value):
            if path.name == key+'.json':
                raise SystemExit()
            write(path,value)
        with patch.object(db,'write',crash), self.assertRaises(SystemExit):
            rev.run(self.root,'apply',key,['stack'])
        self.assertFalse(rev.run(self.root,'apply',key,['stack'])['changed'])
        self.assertEqual(rev.run(self.root,'undo',key,['stack'])['changed'],['stack'])
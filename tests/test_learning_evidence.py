import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import adaptive


def row(key, result='correct', **attrs):
    return dict(question=key, payload=dict(result=result, assisted=False, confidence='sure'), **attrs)


def state(*rows):
    bank={k:({'id':'topic'}, {}) for k in range(20)}
    return adaptive.profiles(bank,rows)['topic']


class Evidence(unittest.TestCase):
    def test_pending_is_not_a_verdict(self):
        self.assertEqual(state(row(0,'review'))['level'],'待评估')
        pending=row(0,'review')
        report=state(row(0,'wrong'),pending)
        self.assertEqual(report['confident_errors'],0)
        self.assertEqual(report['evidence']['pending'],1)
        pending['verdict']='correct'
        report=state(row(0,'wrong'),pending)
        self.assertEqual(report['recovered'],1)
        self.assertEqual(report['evidence']['pending'],0)
        self.assertEqual(pending['payload']['result'],'review')

    def test_same_window(self):
        rows=[row(0,'wrong'),row(0)]+[row(i) for i in range(1,8)]
        rows.extend(row(i,'review') for i in range(9,18))
        self.assertEqual(state(*rows)['recovered'],1)
        self.assertEqual(state(*rows,row(8))['recovered'],0)

    def test_delayed_evidence(self):
        base=[row(0,created=1),row(1)]
        self.assertEqual(state(*base)['strategy'],'迁移')
        self.assertEqual(state(*base)['level'],'正在巩固')
        self.assertEqual(state(*base,row(0,created=86400))['evidence']['delayed_independent'],0)
        self.assertEqual(state(*base,row(0,created=86401))['level'],'独立掌握')
        self.assertNotEqual(state(*base,row(0,'wrong'),row(0,created=86401))['level'],'独立掌握')
        self.assertEqual(state(*base,row(0))['evidence']['delayed_independent'],0)

    def test_support_and_confidence(self):
        assisted=row(0)
        assisted['payload']['assisted']=True
        unsure=row(1)
        unsure['payload']['confidence']='unsure'
        evidence=state(assisted,unsure)['evidence']
        self.assertEqual((evidence['assisted'],evidence['unsure_correct']),(1,1))

    def test_agent_sources_use_exact_profile_window(self):
        sources={'previous':[]}
        rows=[row(i) for i in range(9)]+[row(8,'review'),row(9,'review')]
        bank={k:({'id':'topic'}, {}) for k in range(10)}
        report=adaptive.profiles(bank,rows,sources=sources)['topic']
        self.assertEqual(sources,{'topic':rows[:8]})
        self.assertEqual(report['recent'],[adaptive.outcome(r['payload']) for r in sources['topic']])
        self.assertEqual(report['evidence']['pending'],2)

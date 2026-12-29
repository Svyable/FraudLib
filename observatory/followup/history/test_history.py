"""Run with Python 3.10 or newer. Fixtures are synthetic."""
import json
import unittest

import history


class Checks(unittest.TestCase):
    def test_dates_require_both_matches(self):
        status = dict(resultsFirstPostDateStruct={'date':'2024-03-08'},
                      resultsFirstSubmitDate='2023-12-08', resultsFirstSubmitQcDate='2024-03-01',
                      lastUpdatePostDateStruct={'date':'2024-03-08'}, lastUpdateSubmitDate='2024-03-01')
        self.assertEqual(history.chronology(status)['status'], 'same_dates')
        status['lastUpdateSubmitDate'] = '2026-11-28'
        self.assertEqual(history.chronology(status)['status'], 'ambiguous')
        status['lastUpdatePostDateStruct'] = {'date':'2026-12-09'}
        self.assertEqual(history.chronology(status)['status'], 'later_update')
        self.assertTrue(history.chronology(status)['update_after_snapshot'])

    def test_flow_context(self):
        start = dict(type='STARTED', achievements=[dict(numSubjects='30'),dict(numSubjects='20')])
        trial = dict(protocolSection=dict(designModule=dict(designInfo=dict(interventionModel='PARALLEL'),
                    enrollmentInfo=dict(type='ACTUAL', count=60))),
                    resultsSection=dict(baselineCharacteristicsModule=dict(groups=[
                        dict(title='Adults'), dict(title='Children'), dict(title='Caregivers')]),
                        participantFlowModule=dict(periods=[dict(milestones=[start])])))
        flags = history.signs(trial)
        self.assertTrue(flags['role_label'] and flags['age_strata'])
        self.assertEqual(flags['first_period_started'], 50)
        start['achievements'][0]['numSubjects'] = 'NA'
        self.assertIsNone(history.signs(trial)['first_period_started'])

    def test_aggregate_and_mutation(self):
        ledger = json.loads((history.HERE / 'histogram.json').read_text())
        result = history.summary(ledger)
        self.assertEqual(result, json.loads((history.HERE / 'summary.json').read_text()))
        self.assertEqual(result['studies'], result['same_dates']+result['later_update']+result['ambiguous'])
        ledger['histogram'][0].update(same_dates=True, later_update=True)
        with self.assertRaises(ValueError):
            history.summary(ledger)


if __name__ == '__main__':
    unittest.main()

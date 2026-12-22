import unittest
from .gemini_review import _private_reference_receipt
from .broker_study_rules import project_broker_study,DataError

class GenericBrokerReceiptTest(unittest.TestCase):
    def test_receipt_requires_every_exact_deterministic_check(self):
        p={'company':{'slug':'example-0000'},'dashboard':{'brokerStudy':{'validBrokerReports':7,'allCandidateDocuments':9,'independentlyReviewedDocuments':8,'latestFinancialRelease':'2026-11-01'}}}
        ctx={'_privateReferenceReviewBound':True}
        checks=[{'id':'broker.generic.evidence','status':'PASS','jsonPointer':'/dashboard/brokerStudy'}]+[{'id':f'broker.generic.matrix.{i}.{j}','status':'PASS','jsonPointer':'/dashboard/brokerEpsSensitivity'} for i in range(1,4) for j in range(1,4)]
        receipt=_private_reference_receipt(ctx,p,{'status':'PASS','checks':checks})
        self.assertEqual(receipt['epsOriginalCount'],7)
        self.assertIsNone(_private_reference_receipt(ctx,p,{'status':'PASS','checks':checks[:-1]}))
        self.assertIsNone(_private_reference_receipt({},p,{'status':'PASS','checks':checks}))
        checks[0]['status']='BLOCKED';self.assertIsNone(_private_reference_receipt(ctx,p,{'status':'PASS','checks':checks}))
    def test_aggregate_minimum_is_document_count_not_per_metric(self):
        base={'schema':'private-broker-aggregate-v1','releaseEligible':False,'allCandidateDocuments':7,'independentlyReviewedDocuments':7,'validBrokerReports':5,'latestFinancialRelease':'2026-11-01','historicLatestPerPublisher':[{'fiscalYear':2027,'sampleCount':1,'sampleDateFrom':'2026-10-01','sampleDateTo':'2026-10-01','median':None,'singleHistoricalIllustration':'10.00','min':None,'max':None}],'latestComparable':[]}
        study,axis=project_broker_study(base,'2026-12-23');self.assertEqual(study['validBrokerReports'],5);self.assertEqual(axis['eps'],[9,10,11]);self.assertIsNone(study['historicalReference'][0]['median'])
        base['validBrokerReports']=4
        with self.assertRaises(DataError):project_broker_study(base,'2026-12-23')

"""SEC fetch and extraction tests with network/model mocked (NO live claim)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from app_services.store import DATA, read_json
from app_services.sec_cases import download_reference_files
from app_services.sec import local_ollama_extract, select_relevant_text
from app_services.sec_local import scan_local_filings


class SECIngestionTests(unittest.TestCase):
    @patch('app_services.sec_cases.time.sleep')
    @patch('app_services.sec_cases.requests.get')
    def test_downloading_official_sources_writes_original_html_and_manifest(self, get, sleep):
        get.return_value = Mock(content=b'<html><body>General Electric Company completed a spin-off.</body></html>')
        get.return_value.raise_for_status.return_value=None
        with tempfile.TemporaryDirectory() as temp:
            logs=download_reference_files(DATA,Path(temp),'example@university.edu')
            self.assertEqual(len(logs),3)
            self.assertTrue(all(x['status']=='downloaded' for x in logs))
            self.assertTrue((Path(temp)/'OFFICIAL_ge_2024.html').exists())
            self.assertIn('official_sec_download',(Path(temp)/'manifest.csv').read_text())
            self.assertEqual(get.call_count,3)

    def test_download_does_not_accept_fake_contact(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                download_reference_files(DATA,temp,'fake-email')

    def test_long_filing_event_passage_is_retrieved(self):
        doc='random section. '*7000 + 'Company Alpha completed a spin-off of its energy business.'
        selected=select_relevant_text(doc)
        self.assertIn('completed a spin-off',selected)
        self.assertTrue(len(selected)<len(doc))

    @patch('app_services.sec.requests.post')
    def test_llm_accepts_only_evidence_in_original_filing(self, post):
        text='General Electric Company completed a spin-off of its power business.'
        response={'events':[
           {'type':'spin_off','companies':['General Electric Company'],
            'announced_or_completed':'completed','effective_date':None,
            'evidence_quote':'General Electric Company completed a spin-off of its power business.'},
           {'type':'merger','companies':['General Electric Company'],
            'announced_or_completed':'completed','effective_date':None,
            'evidence_quote':'Acquired one hundred other businesses yesterday.'}
        ]}
        post.return_value=Mock()
        post.return_value.raise_for_status.return_value=None
        post.return_value.json.return_value={'message':{'content':json.dumps(response)}}
        out=local_ollama_extract(text,{'url':'https://www.sec.gov/Archives/example'})
        self.assertTrue(out['events'][0]['evidence_verified'])
        self.assertFalse(out['events'][1]['evidence_verified'])

    @patch('app_services.sec_cases.time.sleep')
    @patch('app_services.sec_cases.requests.get')
    def test_actual_html_parser_path_produces_provisional_alert(self,get,sleep):
        html=b'<html><body>General Electric Company completed a spin-off of its power division.</body></html>'
        get.return_value=Mock(content=html)
        get.return_value.raise_for_status.return_value=None
        with tempfile.TemporaryDirectory() as temp:
            download_reference_files(DATA,temp,'example@university.edu')
            state=read_json(DATA/'app_seed.json')
            logs=scan_local_filings(state,folder=Path(temp))
            self.assertTrue(any(log['status']=='POSSIBLE_EVENT_REVIEW' for log in logs))
            self.assertTrue(any(a['source_kind']=='local_file' for a in state['alerts']))
            self.assertTrue(all(a['review_status']=='PENDING' for a in state['alerts']))

if __name__=='__main__':unittest.main()

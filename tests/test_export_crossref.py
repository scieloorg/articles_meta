# coding: utf-8
import io
import json
import os

import unittest
from unittest.mock import Mock, PropertyMock, patch
from lxml import etree as ET
import mongomock
import xmlschema

from articlemeta import controller, export, export_crossref
from articlemeta.export import CustomArticle as Article


SCHEMA_DIR = os.path.join(
    os.path.dirname(__file__), 'xsd', 'scielo_crossref')
CROSSREF_SCHEMA_PATH = os.path.join(SCHEMA_DIR, 'crossref5.5.0.xsd')
CROSSREF_SCHEMA_LOCATIONS = [
    (
        'http://www.ncbi.nlm.nih.gov/JATS1',
        'https://data.crossref.org/schemas/'
        'JATS-journalpublishing1-3d2-mathml3.xsd'
    ),
]
_CROSSREF_SCHEMA = None


def get_crossref_schema():
    global _CROSSREF_SCHEMA
    if _CROSSREF_SCHEMA is None:
        _CROSSREF_SCHEMA = xmlschema.XMLSchema11(
            CROSSREF_SCHEMA_PATH,
            locations=CROSSREF_SCHEMA_LOCATIONS,
        )
    return _CROSSREF_SCHEMA


def _get_article(data=None):
    article_json = {
        "fulltexts": {
            "pdf": {
                "es": "http://www.scielo.br/pdf/rsp/v44n4/es_07.pdf",
                "en": "http://www.scielo.br/pdf/rsp/v44n4/en_07.pdf",
                "pt": "http://www.scielo.br/pdf/rsp/v44n4/07.pdf"
            },
            "html": {
                "es": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=es",
                "en": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=en",
                "pt": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=pt"
            }
        },
        "collection": "scl",
        "code": "S0034-89102010000400007",
        "doi": "10.1590/S0034-89102010000400007",
        "body": {
            "pt": "Body PT",
            "es": "Body ES",
            "en": "Body EN"
        },
        "article": {
            "v880": [
                {
                    "_": "S0034-89102010000400007"
                }
            ],
            "v237": [
                {
                    "_": "10.1590/S0034-89102010000400007"
                }
            ],


            "v40": [
                {
                    "_": "pt"
                }
            ],

            "v12": [
                {
                    "l": "pt",
                    "_": "Perfil epidemiológico dos pacientes em terapia"
                    " renal substitutiva no Brasil, 2000-2004"
                },
                {
                    "l": "en",
                    "_": "Epidemiological profile of patients on"
                    " renal replacement therapy in Brazil, 2000-2004"
                },
                {
                    "l": "es",
                    "_": "Perfil epidemiológico de los pacientes en terapia"
                    " renal substitutiva en Brasil, 2000-2004"
                }
            ],
            "v337": [
                {
                    "l": "pt",
                    "d": "10.1590/S0034-89102010000400007",
                },
                {
                    "l": "es",
                    "d": "10.1590/ID.es"
                }

            ],
            "v83": [
                {
                    "a": "OBJETIVO: Descrever o perfil epidemiol\u00f3gico e cl\u00ednico de pacientes em terapia renal substitutiva, identificando fatores associados ao risco de morte. M\u00c9TODOS: Estudo observacional, prospectivo n\u00e3o concorrente, a partir de dados de 90.356 pacientes da Base Nacional em Terapias Renais Substitutivas, no Brasil. Foi realizado relacionamento determin\u00edstico-probabil\u00edstico do Sistema de Autoriza\u00e7\u00e3o de Procedimentos de Alta Complexidade/Custo e do Sistema de Informa\u00e7\u00e3o de Mortalidade. Foram inclu\u00eddos todos os pacientes incidentes que iniciaram di\u00e1lise entre 1/1/2000 e 31/12/2004, acompanhados at\u00e9 a morte ou final de 2004. Idade, sexo, regi\u00e3o de resid\u00eancia, doen\u00e7a renal prim\u00e1ria, causa do \u00f3bito foram analisados. Ajustou-se um modelo de riscos proporcionais para identificar fatores associados ao risco de morte. RESULTADOS: Ocorreu um aumento m\u00e9dio de 5,5% na preval\u00eancia de pacientes em terapia enquanto a incid\u00eancia manteve-se est\u00e1vel no per\u00edodo. Hemodi\u00e1lise foi a modalidade inicial predominante (89%). A maioria dos pacientes era do sexo masculino, com idade m\u00e9dia de 53 anos, residente na regi\u00e3o Sudeste, e apresentava causa indeterminada como principal causa b\u00e1sica da doen\u00e7a renal cr\u00f4nica, seguida da hipertens\u00e3o, diabetes e glomerulonefrites. Desses pacientes, 7% realizou transplante renal e 42% evoluiu para o \u00f3bito. Os pacientes em di\u00e1lise peritoneal eram mais idosos e apresentavam maior preval\u00eancia de diabetes. Entre os n\u00e3o transplantados, 45% foi a \u00f3bito e, entre os transplantados, 7%. No modelo final de riscos proporcionais de Cox, o risco de mortalidade foi associado com o aumento da idade, sexo feminino, ter diabetes, residir nas regi\u00f5es Norte e Nordeste, di\u00e1lise peritoneal como modalidade de entrada e n\u00e3o ter realizado transplante renal. CONCLUS\u00d5ES: Houve aumento da preval\u00eancia de pacientes em terapia renal no Brasil. Pacientes com idade avan\u00e7ada, diabetes, do sexo feminino, residentes nas regi\u00f5es Norte e Nordeste e sem transplante renal apresentam maior risco de morte.",
                    "l": "pt",
                    "_": ""
                },
                {
                    "a": "OBJECTIVE: To describe the clinical and epidemiological profile of patients under renal replacement therapies, identifying risk factors for death. METHODS: This is a non-concurrent cohort study of data for 90,356 patients in the National Renal Replacement Therapies Database. A deterministic-probabilistic linkage was performed using the Authorization System for High Complexity/Cost Procedures and the Mortality Information System databases. All patients who started dialysis between 1/1/2000 and 12/31/2004 were included and followed until death or the end of 2004. Age, sex, region of residence, primary renal disease and causes of death were analyzed. A proportional hazards model was used to identify factors associated with risk of death. RESULTS: The prevalence of patients under renal replacement therapies increased an average of 5.5%, while incidence remained stable during the period. Hemodialysis was the predominant initial modality (89%). The patients were majority male with mean age 53 years, residents of the Southeast region and presented unknown causes as the main cause of chronic renal disease, followed by hypertension, diabetes and glomerulonephritis. Of these patients, 42% progressed to death and 7% underwent kidney transplantation. The patients on peritoneal dialysis were older and had higher prevalence of diabetes. The death rate varied from 7% among transplanted patients to 45% among non-transplanted patients. In the final Cox proportional hazards model, the risk of mortality was associated with increasing age, female sex, having diabetes, living in the North and Northeast region, peritoneal dialysis as a first modality and not having renal transplantation. CONCLUSIONS: There was an increased prevalence of patients on renal therapy in Brazil. Increased risk of death was associated with advanced age, diabetes, the female sex, residents of the North and Northeast region and lack of renal transplant.",
                    "l": "en",
                    "_": ""
                },
                {
                    "a": "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico de pacientes en terapia renal substitutiva, identificando factores asociados al riesgo de muerte. M\u00c9TODOS: Estudio de observaci\u00f3n, prospectivo no concurrente, a partir de datos de 90.356 pacientes de la Base Nacional en Terapias Renales Substitutivas, en Brasil. Fue realizado reracionamiento determin\u00edstico-probabil\u00edstico del Sistema de Informaci\u00f3n de Mortalidad. Fueron incluidos todos los pacientes incidentes que iniciaron di\u00e1lisis entre 1/1/2000 y 31/12/2004, acompa\u00f1ados hasta la muerte o final de 2004. Edad, sexo, regi\u00f3n de residencia, enfermedad renal primaria, causa del \u00f3bito fueron analizados. Se ajust\u00f3 un modelo de riesgos proporcionales para identificar factores asociados al riesgo de muerte. RESULTADOS: Ocurri\u00f3 un aumento promedio de 5,5% en la prevalencia de pacientes en terapia, con relaci\u00f3n a la incidencia se mantuvo estable en el per\u00edodo. Hemodi\u00e1lisis fue la modalidad inicial predominante (89%). La mayor\u00eda de los pacientes era del sexo masculino, con edad promedio de 53 a\u00f1os, residente en la regi\u00f3n Sureste y presentaba causa indeterminada como principal causa b\u00e1sica de la enfermedad renal cr\u00f3nica, seguida de la hipertensi\u00f3n, diabetes y glomerulonefritis. De esos pacientes, 7% realizaron transplante renal y 42% evolucionaron a \u00f3bito. Los pacientes en di\u00e1lisis peritoneal eran m\u00e1s ancianos y presentaban mayor prevalencia de diabetes. Entre los no transplantados, 45% fueron a \u00f3bito y, entre los transplantadas 7%. En el modelo final de riesgos proporcionales de Cox, el riesgo de mortalidad estuvo asociado con el aumento de la edad, sexo femenino, tener diabetes, residir en la regi\u00f3n Norte y Noreste, di\u00e1lisis peritoneal como modalidad de entrada y no haber realizado transplante renal. CONCLUSIONES: Hubo aumento de la prevalencia de pacientes en terapia renal en Brasil. Pacientes con edad avanzada, diabetes, del sexo femenino, residentes en la regi\u00f3n Norte y Noreste y sin transplante renal presentan mayor riesgo de muerte.",
                    "l": "es",
                    "_": ""
                }
            ]
        },

        "issue": {
            "issue": {},
        },
    }
    data = data or {}
    article_json["article"].update(data)
    return Article(article_json)


def create_xmlcrossref_with_journal_element(journal_child_name=None):
    xmlcrossref = ET.Element('doi_batch')
    journal = ET.Element('journal')
    if journal_child_name:
        journal_child = ET.Element(journal_child_name)
        journal.append(journal_child)
    body = ET.Element('body')
    body.append(journal)

    xmlcrossref.append(body)
    return xmlcrossref


def create_xmlcrossref_with_n_journal_article_element(
        languages, journal_article_child_name=None):

    journal_article_child = (
        journal_article_child_name and f"<{journal_article_child_name}/>" or ''
    )
    items = []
    for lang in languages:
        items.append(
            f'<journal_article language="{lang}" publication_type="full_text">'
            f'{journal_article_child}'
            '</journal_article>'
        )
    journal_articles = "\n".join(items)
    xml = (
        '<doi_batch>'
        '<body>'
        '<journal>'
        f'{journal_articles}'
        '</journal>'
        '</body>'
        '</doi_batch>'
    )
    return ET.fromstring(xml)


class ExportCrossRefTitleDoiLangTests(unittest.TestCase):

    def setUp(self):
        self._article = _get_article()

    def test_title_doi_lang_for_article_which_has_one_doi_and_one_title(self):
        data = {"v337": [], "v12": []}
        data["v12"] = [
            {
                "l": "pt",
                "_": (
                    "Perfil epidemiológico dos pacientes em terapia"
                    " renal substitutiva no Brasil, 2000-2004"
                )
            }
        ]
        article = _get_article(data)
        expected = {
            "pt": {
                "article_title": (
                    "Perfil epidemiológico dos pacientes em terapia"
                    " renal substitutiva no Brasil, 2000-2004"
                ),
                "doi": "10.1590/S0034-89102010000400007",
                "original": True,
            }
        }
        result = export_crossref.title_doi_lang(article)
        self.assertEqual(expected, result)

    def test_title_doi_lang_for_article_which_has_one_doi_and_titles(self):
        data = {"v337": []}
        article = _get_article(data)
        expected = {
            "pt": {
                "article_title": (
                    "Perfil epidemiológico dos pacientes em terapia"
                    " renal substitutiva no Brasil, 2000-2004"
                ),
                "doi": "10.1590/S0034-89102010000400007",
                "original": True,
            },
            "en": {
                "article_title": (
                    "Epidemiological profile of patients on"
                    " renal replacement therapy in Brazil, 2000-2004"
                )
            },
            "es": {
                "article_title": (
                    "Perfil epidemiológico de los pacientes en terapia"
                    " renal substitutiva en Brasil, 2000-2004"
                )
            }
        }
        result = export_crossref.title_doi_lang(article)
        self.assertEqual(expected, result)

    def test_title_doi_lang_for_article_which_has_multiple_dois_and_titles(self):
        article = _get_article()
        expected = {
            "pt": {
                "article_title": (
                    "Perfil epidemiológico dos pacientes em terapia"
                    " renal substitutiva no Brasil, 2000-2004"
                ),
                "doi": "10.1590/S0034-89102010000400007",
                "original": True,
            },
            "en": {
                "article_title": (
                    "Epidemiological profile of patients on"
                    " renal replacement therapy in Brazil, 2000-2004"
                )
            },
            "es": {
                "article_title": (
                    "Perfil epidemiológico de los pacientes en terapia"
                    " renal substitutiva en Brasil, 2000-2004"
                ),
                "doi": "10.1590/ID.es",
            }
        }
        result = export_crossref.title_doi_lang(article)
        self.assertEqual(expected, result)


class ExportCrossRef_one_DOI_only_Tests(unittest.TestCase):

    def setUp(self):
        with open(
                os.path.dirname(__file__)+'/fixtures/article_meta.json') as fp:
            self._raw_json = json.loads(fp.read())
        self._article_meta = Article(self._raw_json)

    def test_doi_batch_element(self):

        data = [None, None]

        xmlcrossref = export_crossref.SetupDoiBatchPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual('doi_batch', xml.tag)
        self.assertEqual('5.5.0', xml.get('version'))
        self.assertEqual(
            'http://www.crossref.org/schema/5.5.0',
            xml.get('xmlns')
        )
        self.assertEqual(
            'http://www.crossref.org/schema/5.5.0 '
            'https://data.crossref.org/schemas/crossref5.5.0.xsd',
            xml.get(
                '{http://www.w3.org/2001/XMLSchema-instance}'
                'schemaLocation'
            )
        )

    def test_doi_batch_id_element(self):

        xmlcrossref = ET.Element('doi_batch')

        xmlcrossref.append(ET.Element('head'))

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLDoiBatchIDPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual('doi_batch_id', xml.find('head/doi_batch_id').tag)

    def test_depositor_element(self):

        xmlcrossref = ET.Element('doi_batch')

        xmlcrossref.append(ET.Element('head'))

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLDepositorPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><head><depositor><depositor_name>depositor</depositor_name><email_address>name@domain.com</email_address></depositor></head></doi_batch>', ET.tostring(xml))

    def test_registrant_element(self):

        xmlcrossref = ET.Element('doi_batch')

        xmlcrossref.append(ET.Element('head'))

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLRegistrantPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><head><registrant>registrant</registrant></head></doi_batch>', ET.tostring(xml))

    def test_time_stamp_element(self):

        xmlcrossref = ET.Element('doi_batch')

        xmlcrossref.append(ET.Element('head'))

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLTimeStampPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual('timestamp', xml.find('head/timestamp').tag)

    def test_time_stamp_17_digits(self):

        xmlcrossref = ET.Element('doi_batch')

        xmlcrossref.append(ET.Element('head'))

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLTimeStampPipe()
        raw, xml = xmlcrossref.transform(data)

        timestamp = xml.find('head/timestamp').text
        self.assertEqual(17, len(timestamp))
        self.assertTrue(timestamp.isdigit())

    def test_head_element(self):

        xmlcrossref = ET.Element('doi_batch')

        data = [None, xmlcrossref]

        xmlcrossref = export_crossref.XMLHeadPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual('head', xml.find('head').tag)

    def test_body_element(self):

        xmlcrossref = ET.Element('doi_batch')

        data = [None, xmlcrossref]

        xmlcrossref = export_crossref.XMLBodyPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual('body', xml.find('body').tag)

    def test_journal_element(self):

        xmlcrossref = ET.Element('doi_batch')

        xmlcrossref.append(ET.Element('body'))

        data = [None, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal/></body></doi_batch>', ET.tostring(xml))

    def test_journal_metadata_element(self):

        xmlcrossref = ET.Element('doi_batch')

        body = ET.Element('body')
        body.append(ET.Element('journal'))

        xmlcrossref.append(body)

        data = [None, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalMetadataPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_metadata/></journal></body></doi_batch>', ET.tostring(xml))

    def test_journal_title_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal = ET.Element('journal')
        journal.append(ET.Element('journal_metadata'))

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalTitlePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_metadata><full_title>Revista de Sa&#250;de P&#250;blica</full_title></journal_metadata></journal></body></doi_batch>', ET.tostring(xml))

    def test_abbreviated_journal_title_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal = ET.Element('journal')
        journal.append(ET.Element('journal_metadata'))

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLAbbreviatedJournalTitlePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_metadata><abbrev_title>Rev. Sa&#250;de P&#250;blica</abbrev_title></journal_metadata></journal></body></doi_batch>', ET.tostring(xml))

    def test_journal_issn_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal = ET.Element('journal')
        journal.append(ET.Element('journal_metadata'))

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLISSNPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_metadata><issn media_type="print">0034-8910</issn></journal_metadata></journal></body></doi_batch>', ET.tostring(xml))

    def test_journal_issue_element(self):

        xmlcrossref = ET.Element('doi_batch')

        body = ET.Element('body')
        body.append(ET.Element('journal'))

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalIssuePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_issue/></journal></body></doi_batch>', ET.tostring(xml))

    def test_publication_date_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal = ET.Element('journal')
        journal.append(ET.Element('journal_issue'))

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLPubDatePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_issue><publication_date media_type="online"><month>08</month><year>2010</year></publication_date></journal_issue></journal></body></doi_batch>', ET.tostring(xml))

    def test_volume_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal = ET.Element('journal')
        journal.append(ET.Element('journal_issue'))

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLVolumePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_issue><journal_volume><volume>44</volume></journal_volume></journal_issue></journal></body></doi_batch>', ET.tostring(xml))

    def test_number_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal = ET.Element('journal')
        journal.append(ET.Element('journal_issue'))

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLIssuePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_issue><issue>4</issue></journal_issue></journal></body></doi_batch>', ET.tostring(xml))

    def test_journal_article_element(self):

        xmlcrossref = ET.Element('doi_batch')

        body = ET.Element('body')
        body.append(ET.Element('journal'))

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalArticlePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_article language="pt" publication_type="full_text"/></journal></body></doi_batch>', ET.tostring(xml))

    def test_journal_article_element_without_doi_and_lang(self):
        xmlcrossref = ET.Element('doi_batch')

        body = ET.Element('body')
        body.append(ET.Element('journal'))

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        pipe = export_crossref.XMLJournalArticlePipe()
        with patch.object(
                Article, 'doi_and_lang', new_callable=PropertyMock, return_value=[]):
            raw, xml = pipe.transform(data)

        journal_articles = xml.findall('.//journal_article')
        self.assertEqual(1, len(journal_articles))
        self.assertEqual('pt', journal_articles[0].get('language'))
        self.assertEqual('full_text', journal_articles[0].get('publication_type'))

    def test_article_titles_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlesPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_article publication_type="full_text"><titles/></journal_article></journal></body></doi_batch>', ET.tostring(xml))

    def test_article_title_element(self):

        xml = (
            '<doi_batch>'
            '<body>'
            '<journal>'
            '<journal_article language="pt" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '<journal_article language="en" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '<journal_article language="es" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '</journal>'
            '</body>'
            '</doi_batch>'
        )
        xmlcrossref = ET.fromstring(xml)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlePipe()
        raw, xml = xmlcrossref.transform(data)

        expected_titles = [
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
            'Epidemiological profile of patients on renal replacement therapy in Brazil, 2000-2004',
            'Perfil epidemiológico de los pacientes en terapia renal substitutiva en Brasil, 2000-2004',
        ]
        expected_alt_titles = [
            'Epidemiological profile of patients on renal replacement therapy in Brazil, 2000-2004',
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
            'Epidemiological profile of patients on renal replacement therapy in Brazil, 2000-2004',
        ]
        
        titles = [node.text for node in xml.findall(".//journal_article//title")]
        alt_titles = [node.text for node in xml.findall(".//journal_article//original_language_title")]

        self.assertEqual(expected_titles, titles)
        self.assertEqual(expected_alt_titles, alt_titles)

    def test_article_title_falls_back_when_missing_in_journal_language(self):
        title = (
            'Methodological parameters for the identification and '
            'taxonomic classification of isolated theropodomorph teeth'
        )
        raw = Mock()
        raw.original_language.return_value = 'en'
        raw.original_title.return_value = None
        raw.translated_titles.return_value = {'pt': title}

        xml = ET.fromstring(
            '<doi_batch><body><journal>'
            '<journal_article language="en" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '</journal></body></doi_batch>'
        )
        _, xml = export_crossref.XMLArticleTitlePipe().transform([raw, xml])

        self.assertEqual(title, xml.findtext('.//title'))
        self.assertEqual('en', xml.find('.//journal_article').get('language'))
        self.assertIsNone(xml.find('.//original_language_title'))

    def test_article_title_uses_langdetect_when_v12_language_mismatches_v40(self):
        title = 'Transtornos intestinais'
        raw = Mock()
        raw.original_language.return_value = 'pt'
        raw.original_title.return_value = None
        raw.translated_titles.return_value = {'en': title}

        xml = ET.fromstring(
            '<doi_batch><body><journal>'
            '<journal_article language="pt" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '</journal></body></doi_batch>'
        )
        _, xml = export_crossref.XMLArticleTitlePipe().transform([raw, xml])

        self.assertEqual(title, xml.findtext('.//title'))
        self.assertEqual('pt', xml.find('.//journal_article').get('language'))
        self.assertIsNone(xml.find('.//original_language_title'))
        self.assertEqual('pt', export_crossref._detect_title_language(title))

    def test_article_title_keeps_journal_language_when_detected_differs_from_v40(self):
        title = (
            'Methodological parameters for the identification and '
            'taxonomic classification of isolated theropodomorph teeth'
        )
        raw = Mock()
        raw.publisher_id = 'S0000-00002000000000001'
        raw.original_language.return_value = 'pt'
        raw.original_title.return_value = None
        raw.translated_titles.return_value = {'en': title}

        xml = ET.fromstring(
            '<doi_batch><body><journal>'
            '<journal_article language="pt" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '</journal></body></doi_batch>'
        )
        with self.assertLogs(export_crossref.logger, 'WARNING') as logs:
            _, xml = export_crossref.XMLArticleTitlePipe().transform(
                [raw, xml])

        self.assertEqual(title, xml.findtext('.//title'))
        self.assertEqual('pt', xml.find('.//journal_article').get('language'))
        self.assertIsNone(xml.find('.//original_language_title'))
        self.assertIn('S0000-00002000000000001', logs.output[0])

    def test_article_title_falls_back_to_first_v12_title_when_several(self):
        raw = Mock()
        raw.publisher_id = 'S0000-00002000000000001'
        raw.original_language.return_value = 'pt'
        raw.original_title.return_value = None
        raw.translated_titles.return_value = {
            'es': 'La psicología en la atención a las personas con discapacidad',
            'en': 'Psychological attention to persons with disability',
        }

        xml = ET.fromstring(
            '<doi_batch><body><journal>'
            '<journal_article language="pt" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '</journal></body></doi_batch>'
        )
        with self.assertLogs(export_crossref.logger, 'WARNING'):
            _, xml = export_crossref.XMLArticleTitlePipe().transform(
                [raw, xml])

        self.assertEqual(
            ['La psicología en la atención a las personas con discapacidad'],
            [node.text for node in xml.findall('.//title')])

    def test_article_title_placeholder_when_no_titles_exist(self):
        raw = Mock()
        raw.original_language.return_value = 'en'
        raw.original_title.return_value = None
        raw.translated_titles.return_value = {}

        xml = ET.fromstring(
            '<doi_batch><body><journal>'
            '<journal_article language="en" publication_type="full_text">'
            '<titles/>'
            '</journal_article>'
            '</journal></body></doi_batch>'
        )
        _, xml = export_crossref.XMLArticleTitlePipe().transform([raw, xml])

        self.assertEqual('[NO TITLE AVAILABLE]', xml.findtext('.//title'))
        self.assertIsNone(xml.find('.//original_language_title'))

    def test_article_contributors_element(self):

        raw_json = self._raw_json.copy()

        raw_json['article']['v10'][0]['r'] = 'ed'
        raw_json['article']['v10'][1]['r'] = 'org'
        raw_json['article']['v10'][2]['r'] = 'tr'
        raw_json['article']['v10'][3]['r'] = 'coord'
        raw_json['article']['v10'][-1]['r'] = 'inventor'

        self._article_meta = Article(raw_json)

        xmlcrossref = ET.Element('doi_batch')

        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleContributorsPipe()
        raw, xml = xmlcrossref.transform(data)

        persons = xml.findall('.//contributors/person_name')
        self.assertEqual(10, len(persons))
        self.assertEqual(
            ['editor', 'author', 'translator'] + ['author'] * 7,
            [person.get('contributor_role') for person in persons]
        )
        self.assertEqual([], xml.findall('.//affiliation'))

        first_institution = persons[0].find(
            './affiliations/institution')
        self.assertEqual(
            'Universidade Federal de Minas Gerais',
            first_institution.findtext('institution_name')
        )
        self.assertEqual(
            'Belo Horizonte, MG, BRAZIL',
            first_institution.findtext('institution_place')
        )

        multiple_institutions = persons[7].findall(
            './affiliations/institution')
        self.assertEqual(2, len(multiple_institutions))
        self.assertEqual(
            [
                'Universidade Federal de Minas Gerais',
                'Universidade Federal de São Paulo',
            ],
            [
                institution.findtext('institution_name')
                for institution in multiple_institutions
            ]
        )

    def test_article_affiliations_skip_invalid_entries_and_precede_orcid(self):
        raw = Mock()
        raw.authors = [
            {
                'given_names': 'Jane',
                'surname': 'Doe',
                'xref': ['A1', 'A2', 'A3'],
                'orcid': '0000-0002-1825-0097',
            }
        ]
        raw.affiliations = [
            {
                'index': 'A1',
                'institution': 'Example University',
                'city': 'Example City',
                'state': 'EX',
                'country': 'Example Country',
            },
            {
                'index': 'A2',
                'institution': '   ',
                'city': 'Ignored City',
            },
            {
                'index': 'A3',
                'institution': 'Name Only Institute',
                'city': ' ',
                'country': '',
            },
        ]

        xml = ET.fromstring(
            '<doi_batch><body><journal><journal_article/>'
            '</journal></body></doi_batch>'
        )
        pipe = export_crossref.XMLArticleContributorsPipe()
        _, xml = pipe.transform([raw, xml])

        person = xml.find('.//person_name')
        self.assertEqual(
            ['given_name', 'surname', 'affiliations', 'ORCID'],
            [child.tag for child in person]
        )
        institutions = person.findall('./affiliations/institution')
        self.assertEqual(2, len(institutions))
        self.assertEqual(
            'Example City, EX, Example Country',
            institutions[0].findtext('institution_place')
        )
        self.assertIsNone(institutions[1].find('institution_place'))

    def test_article_publication_date_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticlePubDatePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_article publication_type="full_text"><publication_date media_type="online"><month>08</month><year>2010</year></publication_date></journal_article></journal></body></doi_batch>', ET.tostring(xml))

    def test_article_pages_element(self):
        self._article_meta.data['article']['v14'].pop()
        xmlcrossref = ET.Element('doi_batch')

        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLPagesPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_article publication_type="full_text"><pages><first_page>639</first_page><last_page>649</last_page></pages></journal_article></journal></body></doi_batch>', ET.tostring(xml))

    def test_article_pid_element(self):

        xmlcrossref = ET.Element('doi_batch')

        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLPIDPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(b'<doi_batch><body><journal><journal_article publication_type="full_text"><publisher_item><identifier id_type="pii">S0034-89102010000400007</identifier></publisher_item></journal_article></journal></body></doi_batch>', ET.tostring(xml))

    def test_doi_element_uses_pid_fallback_without_doi_and_lang(self):
        xmlcrossref = ET.Element('doi_batch')

        doi_data = ET.Element('doi_data')
        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')
        journal_article.append(doi_data)

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]
        self._article_meta.data['code'] = 'S0103-50531998000400002'

        pipe = export_crossref.XMLDOIPipe()
        with patch.object(
                Article, 'doi_and_lang', new_callable=PropertyMock, return_value=[]):
            raw, xml = pipe.transform(data)

        doi_node = xml.find('.//journal_article/doi_data/doi')
        self.assertIsNotNone(doi_node)
        self.assertEqual(
            '10.1590/S0103-50531998000400002', doi_node.text)

    def test_doi_element_with_single_doi_and_lang(self):
        xmlcrossref = ET.Element('doi_batch')

        doi_data = ET.Element('doi_data')
        journal_article = ET.Element('journal_article')
        journal_article.set('language', 'en')
        journal_article.set('publication_type', 'full_text')
        journal_article.append(doi_data)

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        pipe = export_crossref.XMLDOIPipe()
        with patch.object(
                Article,
                'doi_and_lang',
                new_callable=PropertyMock,
                return_value=[('en', '10.1590/S0103-50531998000400002')]):
            raw, xml = pipe.transform(data)

        doi_nodes = xml.findall('.//journal_article/doi_data/doi')
        self.assertEqual(1, len(doi_nodes))
        self.assertEqual(
            '10.1590/S0103-50531998000400002', doi_nodes[0].text)

    def test_resource_element_uses_pid_fallback_without_doi_and_lang(self):
        xmlcrossref = ET.Element('doi_batch')

        doi_data = ET.Element('doi_data')
        journal_article = ET.Element('journal_article')
        journal_article.set('language', 'pt')
        journal_article.set('publication_type', 'full_text')
        journal_article.append(doi_data)

        journal = ET.Element('journal')
        journal.append(journal_article)

        body = ET.Element('body')
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]
        self._article_meta.data['code'] = 'S0103-50531998000600002'

        pipe = export_crossref.XMLResourcePipe()
        with patch.object(
                Article, 'doi_and_lang', new_callable=PropertyMock, return_value=[]), \
             patch.object(
                Article, 'scielo_domain', new_callable=PropertyMock,
                return_value='www.scielo.br'):
            raw, xml = pipe.transform(data)

        resource = xml.find('.//journal_article/doi_data/resource')
        self.assertIsNotNone(resource)
        self.assertEqual(
            'http://www.scielo.br/scielo.php?script=sci_arttext'
            '&pid=S0103-50531998000600002&tlng=pt',
            resource.text)

    def test_xmlclose_pipe(self):

        pxml = ET.Element('doi_batch')
        pxml.append(ET.Element('head'))

        data = [None, pxml]

        xmlarticle = export_crossref.XMLClosePipe()
        xml = xmlarticle.transform(data)

        self.assertEqual("<?xml version='1.0' encoding='utf-8'?>\n<doi_batch><head/></doi_batch>".encode('utf-8'), xml)

    def test_validating_against_schema(self):

        xml = export.Export(self._raw_json).pipeline_crossref()
        schema = get_crossref_schema()

        self.assertTrue(schema.is_valid(xml))
        self.assertEqual(None, schema.validate(xml))

    def test_related_articles_validating_against_schema(self):
        related_documents = [
            {
                'id': '10.1590/S2237-96222025v34e20240180.a',
                'related_article_type': 'reviewed-article',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/S2237-96222025v34e20240180.b',
                'related_article_type': 'commentary-article',
                'ext_link_type': 'doi',
            },
        ]
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            xml = export.Export(self._raw_json).pipeline_crossref()

        schema = get_crossref_schema()
        schema.validate(xml)
        xmlroot = ET.fromstring(xml)
        relations = xmlroot.findall(
            './/{http://www.crossref.org/relations.xsd}'
            'inter_work_relation'
        )
        self.assertEqual(2, len(relations))
        self.assertEqual(
            ['isReviewOf', 'isCommentOn'],
            [
                relation.attrib.get('relationship-type')
                for relation in relations
            ]
        )

    def test_crossmark_updates_validating_against_schema(self):
        self._raw_json['article']['v241'] = [{
            'i': '10.1590/S2237-96222025v34e20240180',
            't': 'corrected-article',
            'n': 'doi',
        }]
        self._raw_json['article']['v223'] = [{'_': '20260922'}]
        related_article = Mock(publication_date='2026-09-22')
        with patch.object(
                export_crossref.XMLCrossmarkUpdatesPipe,
                '_get_policy_doi',
                return_value='10.1590/crossmark-policy'):
            with patch.object(
                    export_crossref.XMLCrossmarkUpdatesPipe,
                    '_get_related_article',
                    return_value=related_article):
                xml = export.Export(self._raw_json).pipeline_crossref()

        schema = get_crossref_schema()
        schema.validate(xml)
        xmlroot = ET.fromstring(xml)
        update = xmlroot.find(
            './/{http://www.crossref.org/schema/5.5.0}update')
        self.assertEqual('correction', update.get('type'))
        self.assertEqual('2026-09-22', update.get('date'))
        self.assertEqual(
            '10.1590/S2237-96222025v34e20240180', update.text)

    def test_journal_article_should_contain_item_number_with_elocation_id(self):
        xmlcrossref = ET.Element("doi_batch")
        publisher_item = ET.Element("publisher_item")
        journal_article = ET.Element("journal_article")
        journal_article.set("publication_type", "full_text")
        journal_article.append(publisher_item)

        journal = ET.Element("journal")
        journal.append(journal_article)

        body = ET.Element("body")
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]
        xmlcrossref = export_crossref.XMLElocationPipe()
        _, xml = xmlcrossref.transform(data)

        self.assertEqual(
            b'<doi_batch><body><journal><journal_article publication_type="full_text"><publisher_item><item_number item_number_type="article_number">53</item_number></publisher_item></journal_article></journal></body></doi_batch>',
            ET.tostring(xml)
        )

    def test_elocation_id_pipeline_should_create_publisher_item(self):
        self._article_meta.data['article']['v14'].pop(0)
        xmlcrossref = ET.Element("doi_batch")
        journal_article = ET.Element("journal_article")
        journal_article.set("publication_type", "full_text")
        journal = ET.Element("journal")
        journal.append(journal_article)

        body = ET.Element("body")
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]
        xmlcrossref = export_crossref.XMLElocationPipe()
        _, xml = xmlcrossref.transform(data)

        self.assertEqual(
            b'<doi_batch><body><journal><journal_article publication_type="full_text"><publisher_item><item_number item_number_type="article_number">53</item_number></publisher_item></journal_article></journal></body></doi_batch>',
            ET.tostring(xml)
        )

    def test_journal_article_should_not_contains_publisher_item_and_item_number(self):
        self._article_meta.data['article']['v14'].pop()
        xmlcrossref = ET.Element("doi_batch")

        journal_article = ET.Element("journal_article")
        journal_article.set("publication_type", "full_text")

        journal = ET.Element("journal")
        journal.append(journal_article)

        body = ET.Element("body")
        body.append(journal)

        xmlcrossref.append(body)

        data = [self._article_meta, xmlcrossref]

        xmlcrossref = export_crossref.XMLElocationPipe()
        _, xml = xmlcrossref.transform(data)

        self.assertEqual(
            b'<doi_batch><body><journal><journal_article publication_type="full_text"/></journal></body></doi_batch>',
            ET.tostring(xml),
        )


    def test_every_journal_article_must_contain_own_license(self):
            self._article_meta.data["license"] = "by/4.0"

            xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                ["pt", "en", "es"]
            )

            data = [self._article_meta, xmlcrossref]
            xmlcrossref = export_crossref.XMLPermissionsPipe()
            _, xml = xmlcrossref.transform(data)

            programs = xml.findall(
                ".//{http://www.crossref.org/AccessIndicators.xsd}program"
            )
            self.assertEqual(3, len(programs))

            for journal_article in xml.findall(".//journal_article"):
                with self.subTest(journal_article=journal_article):
                    program = journal_article.findall(
                        ".//{http://www.crossref.org/AccessIndicators.xsd}program"
                    )
                    self.assertIsNotNone(program)
                    self.assertEqual(1, len(program))
                    self.assertEqual(
                        3,
                        len(
                            program[0].findall(
                                "{http://www.crossref.org/AccessIndicators.xsd}license_ref"
                            )
                        ),
                    )
                    self.assertIsNotNone(
                        program[0].findall(
                            "{http://www.crossref.org/AccessIndicators.xsd}free_to_read"
                        )
                    )


    def test_journal_article_should_not_contain_licenses(self):
            xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                ["pt", "en", "es"]
            )

            data = [self._article_meta, xmlcrossref]
            xmlcrossref = export_crossref.XMLPermissionsPipe()
            _, xml = xmlcrossref.transform(data)

            programs = xml.findall(
                ".//{http://www.crossref.org/AccessIndicators.xsd}program"
            )

            self.assertIsNotNone(programs)


    def test_date_pipe_should_includes_year_when_it_is_valid(self):
        doi_batch = create_xmlcrossref_with_n_journal_article_element(["pt"])
        self._raw_json["citations"] = [{"v65": [{"_": "20060320"}]}]
        article_json = Article(self._raw_json)
        data = [article_json, doi_batch]

        xmlcrossref = export_crossref.XMLArticleCitationsPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertIsNotNone(xml.find(".//citation"))  # ensure citation

        expected_c_year = xml.find(".//cYear")

        self.assertIsNotNone(expected_c_year)
        self.assertEqual(u"2006", expected_c_year.text)

    def test_date_pipe_should_not_includes_year_when_it_is_zero(self):
        doi_batch = create_xmlcrossref_with_n_journal_article_element(["pt"])
        self._raw_json["citations"] = [{"v65": [{"_": "0000"}]}]
        article_json = Article(self._raw_json)
        data = [article_json, doi_batch]

        xmlcrossref = export_crossref.XMLArticleCitationsPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertIsNotNone(xml.find(".//citation"))  # ensure citation

        not_expected_c_year = xml.find(".//cYear")

        self.assertIsNone(not_expected_c_year)

class ExportCrossRef_MultiLingueDoc_with_MultipleDOI_Tests(unittest.TestCase):

    def setUp(self):
        article_json = {
            "fulltexts": {
                "pdf": {
                    "es": "http://www.scielo.br/pdf/rsp/v44n4/es_07.pdf",
                    "en": "http://www.scielo.br/pdf/rsp/v44n4/en_07.pdf",
                    "pt": "http://www.scielo.br/pdf/rsp/v44n4/07.pdf"
                },
                "html": {
                    "es": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=es",
                    "en": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=en",
                    "pt": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=pt"
                }
            },
            "collection": "scl",
            "code": "S0034-89102010000400007",
            "doi": "10.1590/S0034-89102010000400007",
            "body": {
                "pt": "Body PT",
                "es": "Body ES",
                "en": "Body EN"
            },
            "article": {
                "v880": [
                    {
                        "_": "S0034-89102010000400007"
                    }
                ],
                "v237": [
                    {
                        "_": "10.1590/S0034-89102010000400007"
                    }
                ],
                "v223": [
                    {
                        "_": "20100801"
                    }
                ],
                "v65": [
                    {
                        "_": "2010"
                    }
                ],
                "v601": [
                    {
                        "_": "en"
                    },
                    {
                        "_": "es"
                    },
                ],
                "v40": [
                    {
                        "_": "pt"
                    }
                ],
                "v10": [
                    {
                        "s": "Bamgboye",
                        "r": "ND",
                        "_": "",
                        "n": "EL"
                    }
                ],
                "v14": [
                    {
                        "f": "14",
                        "l": "20",
                    }
                ],
                "v12": [
                    {
                        "l": "pt",
                        "_": "Perfil epidemiológico dos pacientes em terapia"
                        " renal substitutiva no Brasil, 2000-2004"
                    },
                    {
                        "l": "en",
                        "_": "Epidemiological profile of patients on"
                        " renal replacement therapy in Brazil, 2000-2004"
                    },
                    {
                        "l": "es",
                        "_": "Perfil epidemiológico de los pacientes en terapia"
                        " renal substitutiva en Brasil, 2000-2004"
                    }
                ],
                "v337": [
                    {
                        "l": "pt",
                        "d": "10.1590/S0034-89102010000400007",
                    },
                    {
                        "l": "en",
                        "d": "10.1590/ID.en"
                    },
                    {
                        "l": "es",
                        "d": "10.1590/ID.es"
                    }

                ],
                "v83": [
                    {
                        "a": "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
                        "l": "pt",
                        "_": ""
                    },
                    {
                        "a": "OBJECTIVE: To describe the clinical and epidemiological profile...",
                        "l": "en",
                        "_": ""
                    },
                    {
                        "a": "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
                        "l": "es",
                        "_": ""
                    }
                ]
            },
            "citations": [
                {
                    "v30": [
                        {
                            "_": "Ethn Dis."
                        }
                    ],
                    "v31": [
                        {
                            "_": "16"
                        }
                    ],
                    "v32": [
                        {
                            "s": "2",
                            "_": "2"
                        }
                    ],
                    "v118": [
                        {
                            "_": "1"
                        }
                    ],
                    "v12": [
                        {
                            "l": "en",
                            "_": "End-stage renal disease in sub-Saharan Africa."
                        }
                    ],
                    "v65": [
                        {
                            "_": "20060000"
                        }
                    ],
                    "v64": [
                        {
                            "_": "2006"
                        }
                    ],
                    "v14": [
                        {
                            "_": "2,5,9"
                        }
                    ],
                    "v880": [
                        {
                            "_": "S0034-8910201000040000700001"
                        }
                    ],
                    "v701": [
                        {
                            "_": "1"
                        }
                    ],
                    "v865": [
                        {
                            "_": "20100800"
                        }
                    ],
                    "v702": [
                        {
                            "_": "V:\\Scielo\\serial\\rsp\\v44n4\\markup\\07.htm"
                        }
                    ],
                    "v10": [
                        {
                            "s": "Bamgboye",
                            "r": "ND",
                            "_": "",
                            "n": "EL"
                        }
                    ]
                },
            ],
            "issue": {
                "issue": {},
            },
        }
        self._article = Article(article_json)

    def test_journal_article_element(self):
        xmlcrossref = ET.Element('doi_batch')
        body = ET.Element('body')
        body.append(ET.Element('journal'))
        xmlcrossref.append(body)

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalArticlePipe()
        raw, xml = xmlcrossref.transform(data)

        langs = ['pt', 'en', 'es']
        self.assertEqual(len(xml.findall('.//journal_article')), 3)
        for ja, lang in zip(
                xml.findall('.//journal_article'), langs):
            with self.subTest(lang):
                self.assertEqual(ja.get('language'), lang)

    def test_article_titles_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlesPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(len(xml.findall('.//journal_article/titles')), 3)

    def test_article_title_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'titles')

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlePipe()
        raw, xml = xmlcrossref.transform(data)

        expected_titles = [
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
            'Epidemiological profile of patients on renal replacement therapy in Brazil, 2000-2004',
            'Perfil epidemiológico de los pacientes en terapia renal substitutiva en Brasil, 2000-2004',
        ]
        expected_alt_titles = [
            'Epidemiological profile of patients on renal replacement therapy in Brazil, 2000-2004',
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
            'Epidemiological profile of patients on renal replacement therapy in Brazil, 2000-2004',
        ]
        
        titles = [node.text for node in xml.findall(".//journal_article//title")]
        alt_titles = [node.text for node in xml.findall(".//journal_article//original_language_title")]

        self.assertEqual(expected_titles, titles)
        self.assertEqual(expected_alt_titles, alt_titles)

    def test_article_contributors_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleContributorsPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            3, len(xml.findall('.//journal_article')))
        self.assertEqual(
            3, len(xml.findall('.//journal_article/contributors')))

    def test_article_publication_date_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticlePubDatePipe()
        raw, xml = xmlcrossref.transform(data)

        expected = b"""<doi_batch><body><journal>
            <journal_article publication_type="full_text">
                <publication_date media_type="online">
                    <month>08</month>
                    <year>2010</year></publication_date></journal_article>
            <journal_article publication_type="full_text">
                <publication_date media_type="online">
                    <month>08</month>
                    <year>2010</year></publication_date></journal_article>
            <journal_article publication_type="full_text">
                <publication_date media_type="online">
                    <month>08</month>
                    <year>2010</year></publication_date></journal_article>
            </journal></body></doi_batch>"""

        for i, pubdate in enumerate(
                xml.findall('.//journal_article//publication_date')):
            with self.subTest(label=i):
                self.assertEqual(pubdate.findtext('year'), '2010')
                self.assertEqual(pubdate.findtext('month'), None)
                self.assertEqual(pubdate.findtext('data'), None)

    def test_article_pages_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLPagesPipe()
        raw, xml = xmlcrossref.transform(data)

        for i, node in enumerate(
                xml.findall('.//journal_article//pages')):
            with self.subTest(label=i):
                self.assertEqual(node.findtext('first_page'), '14')
                self.assertEqual(node.findtext('last_page'), '20')

    def test_article_pid_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLPIDPipe()
        raw, xml = xmlcrossref.transform(data)

        for i, node in enumerate(
                xml.findall('.//journal_article//publisher_item')):
            with self.subTest(label=i):
                self.assertEqual(
                    node.findtext('identifier'),
                    'S0034-89102010000400007')

    def test_doi_data_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLDOIDataPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            3, len(xml.findall('.//journal_article')))
        self.assertEqual(
            3, len(xml.findall('.//doi_data')))

    def test_doi_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLDOIPipe()
        raw, xml = xmlcrossref.transform(data)

        expected_content = [
            ('10.1590/S0034-89102010000400007', 0),
            ('10.1590/ID.en', 1),
            ('10.1590/ID.es', 2),
        ]
        self.assertEqual(
            3, len(xml.findall('.//journal_article')))
        self.assertEqual(
            3, len(xml.findall('.//doi_data/doi')))

        for doi, content in zip(
                xml.findall('.//doi_data/doi'), expected_content):
            with self.subTest(label=content[1]):
                self.assertEqual(content[0], doi.text)

    def test_resource_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLResourcePipe()
        raw, xml = xmlcrossref.transform(data)

        expected_content = [
            ("http://www.scielo.br/scielo.php?"
                "script=sci_arttext&pid="
             "S0034-89102010000400007&tlng=pt", 0),
            ("http://www.scielo.br/scielo.php?"
                "script=sci_arttext&pid="
             "S0034-89102010000400007&tlng=en", 1),
            ("http://www.scielo.br/scielo.php?"
                "script=sci_arttext&pid="
             "S0034-89102010000400007&tlng=es", 2),
        ]
        self.assertEqual(
            3, len(xml.findall('.//journal_article')))
        self.assertEqual(
            3, len(xml.findall('.//doi_data/resource')))

        for resource, content in zip(
                xml.findall('.//doi_data/resource'), expected_content):
            with self.subTest(label=content[1]):
                self.assertEqual(content[0], resource.text)

    def test_article_abstracts_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLArticleAbstractPipe()
        raw, xml = xmlcrossref.transform(data)

        expected_abstracts = [
            "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
            "OBJECTIVE: To describe the clinical and epidemiological profile...",
            "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
            "OBJECTIVE: To describe the clinical and epidemiological profile...",
            "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
            "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
            "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
            "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
            "OBJECTIVE: To describe the clinical and epidemiological profile...",
        ]

        abstract_nodes = xml.findall(
            './/{http://www.ncbi.nlm.nih.gov/JATS1}abstract/{http://www.ncbi.nlm.nih.gov/JATS1}p')
        self.assertEqual(3, len(xml.findall('.//journal_article')))
        self.assertEqual(9, len(abstract_nodes))

        xml_abstracts = [a.text for a in abstract_nodes]
        print(xml_abstracts)
        self.assertListEqual(expected_abstracts, xml_abstracts)

    def test_related_item_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()
        raw, xml = xmlcrossref.transform(data)

        expected_content = [
            ('10.1590/ID.en',
             "Epidemiological profile of patients on"
             " renal replacement therapy in Brazil, 2000-2004",
             0,
             "hasTranslation",
             ),
            ('10.1590/ID.es',
             "Perfil epidemiológico de los pacientes en terapia"
             " renal substitutiva en Brasil, 2000-2004",
             1,
             "hasTranslation",
             ),
            ('10.1590/S0034-89102010000400007',
             "Perfil epidemiológico dos pacientes em terapia"
             " renal substitutiva no Brasil, 2000-2004",
             2,
             "isTranslationOf",
             ),
            ('10.1590/S0034-89102010000400007',
             "Perfil epidemiológico dos pacientes em terapia"
             " renal substitutiva no Brasil, 2000-2004",
             3,
             "isTranslationOf",
             ),
        ]
        self.assertEqual(
            3, len(xml.findall('.//program')))
        self.assertEqual(
            4, len(xml.findall('.//program/related_item/intra_work_relation')))
        self.assertEqual(
            4, len(xml.findall('.//program/related_item/description')))

        for related_item, content in zip(
                xml.findall('.//program/related_item'), expected_content):
            with self.subTest(label=content[2]):
                self.assertEqual(
                    content[1], related_item.findtext('description'))
                intra_work_relation = related_item.find('intra_work_relation')
                self.assertEqual(
                    content[0], intra_work_relation.text)
                self.assertEqual(
                    'doi', intra_work_relation.attrib.get('identifier-type'))
                self.assertEqual(
                    content[3],
                    intra_work_relation.attrib.get('relationship-type'))


    def test_related_item_for_supported_related_articles(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])
        related_documents = [
            {
                'id': '10.1590/commentary',
                'related_article_type': 'commentary-article',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/reply',
                'related_article_type': 'reply',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/reviewed',
                'related_article_type': 'reviewed-article',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/peer-reviewed',
                'related_article_type': 'peer-reviewed-material',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/reviewer-report',
                'related_article_type': 'reviewer-report',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/preprint',
                'related_article_type': 'preprint',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/corrected',
                'related_article_type': 'corrected-article',
                'ext_link_type': 'doi',
            },
        ]

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = xmlcrossref.transform(data)

        journal_articles = xml.findall('.//journal_article')
        original_program = journal_articles[0].find('program')
        related_items = original_program.findall('./related_item')

        self.assertEqual(3, len(xml.findall('.//program')))
        self.assertEqual(
            8, len(related_items))

        expected_content = [
            (
                '10.1590/commentary',
                'inter_work_relation',
                'isCommentOn',
            ),
            (
                '10.1590/reply',
                'inter_work_relation',
                'isReplyTo',
            ),
            (
                '10.1590/reviewed',
                'inter_work_relation',
                'isReviewOf',
            ),
            (
                '10.1590/peer-reviewed',
                'inter_work_relation',
                'isReviewOf',
            ),
            (
                '10.1590/reviewer-report',
                'inter_work_relation',
                'hasReview',
            ),
            (
                '10.1590/preprint',
                'intra_work_relation',
                'hasPreprint',
            ),
        ]
        for related_item, content in zip(related_items[2:], expected_content):
            with self.subTest(identifier=content[0]):
                self.assertIsNone(related_item.find('description'))
                relation = related_item.find(content[1])
                self.assertEqual(content[0], relation.text)
                self.assertEqual(
                    'doi', relation.attrib.get('identifier-type'))
                self.assertEqual(
                    content[2],
                    relation.attrib.get('relationship-type'))

    def test_related_item_for_peer_reviewed_material_is_review_of(self):
        # peer-reviewed-material aponta para o material revisado → isReviewOf
        related_documents = [
            {
                'id': '10.1590/reviewed-material',
                'related_article_type': 'peer-reviewed-material',
                'ext_link_type': 'doi',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])
        article = _get_article({
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        relation = xml.find('.//program/related_item/inter_work_relation')
        self.assertIsNotNone(relation)
        self.assertEqual('10.1590/reviewed-material', relation.text)
        self.assertEqual('doi', relation.attrib.get('identifier-type'))
        self.assertEqual('isReviewOf', relation.attrib.get('relationship-type'))
        self.assertEqual(1, len(xml.findall('.//program/related_item')))

    def test_related_item_for_reviewer_report_has_review(self):
        # reviewer-report é o outro lado da relação de peer review → hasReview
        related_documents = [
            {
                'id': '10.1590/reviewer-report',
                'related_article_type': 'reviewer-report',
                'ext_link_type': 'doi',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])
        article = _get_article({
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        relation = xml.find('.//program/related_item/inter_work_relation')
        self.assertIsNotNone(relation)
        self.assertEqual('10.1590/reviewer-report', relation.text)
        self.assertEqual('doi', relation.attrib.get('identifier-type'))
        self.assertEqual('hasReview', relation.attrib.get('relationship-type'))
        self.assertEqual(1, len(xml.findall('.//program/related_item')))

    def test_related_item_disambiguates_repeated_related_article_types(self):
        # "letter" e "commentary" se repetem na especificação SciELO e são
        # desambiguados pelo document_type do documento corrente. Somente
        # combinações conhecidas são emitidas.
        cases = [
            # (código v71 do corrente, related_article_type, relationship-type)
            ('co', 'commentary', 'isCommentOn'),
            ('ct', 'commentary', 'hasComment'),
            ('co', 'letter', 'isCommentOn'),
        ]
        for type_code, related_article_type, expected in cases:
            with self.subTest(
                    type_code=type_code,
                    related_article_type=related_article_type):
                article = _get_article({'v71': [{'_': type_code}]})
                related_documents = [
                    {
                        'id': '10.1590/target',
                        'related_article_type': related_article_type,
                        'ext_link_type': 'doi',
                    },
                ]
                xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                    ['pt'])

                data = [article, xmlcrossref]
                pipe = export_crossref.XMLProgramRelatedItemPipe()
                with patch.object(
                        Article,
                        'related_documents',
                        new_callable=PropertyMock,
                        return_value=related_documents):
                    raw, xml = pipe.transform(data)

                relation = xml.find(
                    './/program/related_item/inter_work_relation')
                self.assertIsNotNone(relation)
                self.assertEqual('10.1590/target', relation.text)
                self.assertEqual(
                    expected, relation.attrib.get('relationship-type'))

    def test_related_item_when_main_document_is_reply(self):
        # Documento principal do tipo reply + related commentary/letter →
        # isReplyTo. xylose não mapeia v71 para "reply", então document_type
        # é mockado.
        cases = ['commentary', 'letter']
        for related_article_type in cases:
            with self.subTest(related_article_type=related_article_type):
                article = _get_article({
                    'v337': [{
                        'l': 'pt',
                        'd': '10.1590/S0034-89102010000400007',
                    }],
                })
                related_documents = [
                    {
                        'id': '10.1590/target',
                        'related_article_type': related_article_type,
                        'ext_link_type': 'doi',
                    },
                ]
                xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                    ['pt'])

                data = [article, xmlcrossref]
                pipe = export_crossref.XMLProgramRelatedItemPipe()
                with patch.object(
                        Article,
                        'document_type',
                        new_callable=PropertyMock,
                        return_value='reply'), \
                        patch.object(
                            Article,
                            'related_documents',
                            new_callable=PropertyMock,
                            return_value=related_documents):
                    raw, xml = pipe.transform(data)

                relation = xml.find(
                    './/program/related_item/inter_work_relation')
                self.assertIsNotNone(relation)
                self.assertEqual('10.1590/target', relation.text)
                self.assertEqual(
                    'isReplyTo', relation.attrib.get('relationship-type'))

    def test_related_item_undefined_document_with_related_letter_is_reply_to(self):
        # v71=reply (ou ausente) vira document_type=undefined no xylose.
        article = _get_article({
            'v71': [{'_': 'reply'}],
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })
        related_documents = [
            {
                'id': '10.1016/j.bjane.2015.04.004',
                'related_article_type': 'letter',
                'ext_link_type': 'doi',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        self.assertEqual('undefined', raw.document_type)
        relation = xml.find('.//program/related_item/inter_work_relation')
        self.assertIsNotNone(relation)
        self.assertEqual('10.1016/j.bjane.2015.04.004', relation.text)
        self.assertEqual('doi', relation.attrib.get('identifier-type'))
        self.assertEqual('isReplyTo', relation.attrib.get('relationship-type'))

    def test_related_item_letter_commenting_on_article_is_comment_on(self):
        article = _get_article({
            'v71': [{'_': 'le'}],
            'v337': [{
                'l': 'pt',
                'd': '10.1055/s-0044-1800943',
            }],
        })
        related_documents = [
            {
                'id': '10.1055/s-0043-1770976',
                'related_article_type': 'article',
                'ext_link_type': 'doi',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        relation = xml.find('.//program/related_item/inter_work_relation')
        self.assertIsNotNone(relation)
        self.assertEqual('10.1055/s-0043-1770976', relation.text)
        self.assertEqual('doi', relation.attrib.get('identifier-type'))
        self.assertEqual('isCommentOn', relation.attrib.get('relationship-type'))

    def test_related_item_book_review_of_book_is_review_of(self):
        article = _get_article({
            'v71': [{'_': 'rc'}],
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })
        related_documents = [
            {
                'id': '978-85-54821-00-0',
                'related_article_type': 'book',
                'ext_link_type': 'isbn',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        relation = xml.find('.//program/related_item/inter_work_relation')
        self.assertIsNotNone(relation)
        self.assertEqual('978-85-54821-00-0', relation.text)
        self.assertEqual('isbn', relation.attrib.get('identifier-type'))
        self.assertEqual('isReviewOf', relation.attrib.get('relationship-type'))

    def test_related_item_book_review_without_book_identifier_is_ignored(self):
        article = _get_article({
            'v71': [{'_': 'rc'}],
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })
        related_documents = [
            {
                'id': '',
                'related_article_type': 'book',
                'ext_link_type': 'doi',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        self.assertIsNone(xml.find('.//program/related_item/inter_work_relation'))
        self.assertIsNone(xml.find('.//program'))

    def test_related_item_ignores_unknown_commentary_letter_combinations(self):
        # Combinações de commentary/letter com document_type não documentado
        # não geram related_item até haver casos reais.
        cases = [
            ('le', 'commentary'),
            ('le', 'letter'),
            ('ct', 'letter'),
            ('ra', 'commentary'),
            ('ed', 'letter'),
        ]
        for type_code, related_article_type in cases:
            with self.subTest(
                    type_code=type_code,
                    related_article_type=related_article_type):
                article = _get_article({
                    'v71': [{'_': type_code}],
                    'v337': [{
                        'l': 'pt',
                        'd': '10.1590/S0034-89102010000400007',
                    }],
                })
                related_documents = [
                    {
                        'id': '10.1590/target',
                        'related_article_type': related_article_type,
                        'ext_link_type': 'doi',
                    },
                ]
                xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                    ['pt'])

                data = [article, xmlcrossref]
                pipe = export_crossref.XMLProgramRelatedItemPipe()
                with patch.object(
                        Article,
                        'related_documents',
                        new_callable=PropertyMock,
                        return_value=related_documents):
                    raw, xml = pipe.transform(data)

                self.assertIsNone(
                    xml.find('.//program/related_item/inter_work_relation'))
                self.assertIsNone(xml.find('.//program'))

    def test_related_item_ignores_unmapped_related_article_types(self):
        # Tipos ausentes de RELATED_ARTICLE_TYPE_RELATIONS não geram related_item
        # nem um <program/> vazio.
        related_documents = [
            {'id': '10.1590/a', 'related_article_type': 'corrected-article'},
            {'id': '10.1590/b', 'related_article_type': 'retracted-article'},
            {'id': '10.1590/c', 'related_article_type': 'partial-retraction'},
            {'id': '10.1590/d', 'related_article_type': 'addendum'},
            {'id': '10.1590/e', 'related_article_type': 'expression-of-concern'},
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])
        article = _get_article({
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        self.assertEqual(
            0,
            len(xml.findall('.//program/related_item/inter_work_relation')))
        self.assertIsNone(xml.find('.//program'))

    def test_related_item_ignores_missing_related_article_type(self):
        related_documents = [
            {
                'id': '10.1590/target',
                'ext_link_type': 'doi',
            },
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(['pt'])
        article = _get_article({
            'v337': [{
                'l': 'pt',
                'd': '10.1590/S0034-89102010000400007',
            }],
        })

        data = [article, xmlcrossref]
        pipe = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=related_documents):
            raw, xml = pipe.transform(data)

        self.assertEqual(
            0,
            len(xml.findall('.//program/related_item/inter_work_relation')))
        self.assertIsNone(xml.find('.//program'))

    def test_related_item_without_related_documents(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()
        with patch.object(
                Article,
                'related_documents',
                new_callable=PropertyMock,
                return_value=[]):
            raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            0,
            len(xml.findall(
                './/program/related_item/inter_work_relation'
            ))
        )
        self.assertEqual(
            4,
            len(xml.findall(
                './/program/related_item/intra_work_relation'
            ))
        )

    def test_related_item_includes_has_preprint_relation(self):
        self._article.data['article']['v241'] = [
            {
                'i': '10.1590/SciELOPreprints.9348',
                't': 'preprint',
                'n': 'doi',
            }
        ]
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()
        raw, xml = xmlcrossref.transform(data)

        # main journal_article keeps its translations and gains the preprint
        main_program = xml.findall('.//journal_article')[0].find('program')
        relations = main_program.findall('related_item/intra_work_relation')
        relation_types = [r.attrib.get('relationship-type') for r in relations]

        self.assertIn('hasPreprint', relation_types)
        preprint_node = next(
            r for r in relations
            if r.attrib.get('relationship-type') == 'hasPreprint'
        )
        self.assertEqual('doi', preprint_node.attrib.get('identifier-type'))
        self.assertEqual('10.1590/SciELOPreprints.9348', preprint_node.text)

        # translations should not get the hasPreprint relation
        for journal_article in xml.findall('.//journal_article')[1:]:
            translation_relations = journal_article.findall(
                'program/related_item/intra_work_relation')
            translation_types = [
                r.attrib.get('relationship-type')
                for r in translation_relations
            ]
            self.assertNotIn('hasPreprint', translation_types)

    def test_related_item_without_preprint_does_not_emit_has_preprint(self):
        # ensure no v241 entries -> no hasPreprint relation is emitted
        self._article.data['article'].pop('v241', None)
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()
        raw, xml = xmlcrossref.transform(data)

        relation_types = [
            r.attrib.get('relationship-type')
            for r in xml.findall(
                './/program/related_item/intra_work_relation')
        ]
        self.assertNotIn('hasPreprint', relation_types)

    def test_related_item_ignores_non_preprint_related_articles(self):
        self._article.data['article']['v241'] = [
            {
                'i': '10.1590/some-other.1234',
                't': 'commentary',
                'n': 'doi',
            }
        ]

        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()

        raw, xml = xmlcrossref.transform(data)

        relation_types = [
            r.attrib.get('relationship-type')
            for r in xml.findall(
                './/program/related_item/intra_work_relation')
        ]
        self.assertNotIn('hasPreprint', relation_types)


    def test_collection_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLCollectionPipe()
        raw, xml = xmlcrossref.transform(data)

        texts = [
            "http://www.scielo.br/scielo.php?script=sci_pdf&pid=S0034-89102010000400007&tlng=pt",
            "http://www.scielo.br/scielo.php?script=sci_pdf&pid=S0034-89102010000400007&tlng=en",
            "http://www.scielo.br/scielo.php?script=sci_pdf&pid=S0034-89102010000400007&tlng=es",
        ]
        self.assertEqual(
            3, len(xml.findall('.//doi_data//collection')))
        for res, text in zip(
                xml.findall('.//doi_data/collection/item/resource'), texts):
            with self.subTest(text):
                self.assertEqual(res.text, text)

    def test_text_mining_uses_collection_pdf_url(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        raw, xml = export_crossref.XMLTextMiningPipe().transform(data)

        texts = [
            "http://www.scielo.br/scielo.php?script=sci_pdf"
            "&pid=S0034-89102010000400007&tlng=pt",
            "http://www.scielo.br/scielo.php?script=sci_pdf"
            "&pid=S0034-89102010000400007&tlng=en",
            "http://www.scielo.br/scielo.php?script=sci_pdf"
            "&pid=S0034-89102010000400007&tlng=es",
        ]
        collections = xml.findall(
            './/doi_data/collection[@property="text-mining"]')
        self.assertEqual(3, len(collections))
        for collection, text in zip(collections, texts):
            with self.subTest(text):
                resource = collection.find('item/resource')
                self.assertEqual(text, resource.text)
                self.assertEqual('application/pdf', resource.get('mime_type'))
                self.assertEqual('vor', resource.get('content_version'))

    def test_text_mining_uses_same_url_as_similarity_check(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        export_crossref.XMLCollectionPipe().transform(data)
        raw, xml = export_crossref.XMLTextMiningPipe().transform(data)

        crawler = xml.findall(
            './/doi_data/collection[@property="crawler-based"]')
        mining = xml.findall(
            './/doi_data/collection[@property="text-mining"]')
        self.assertEqual(3, len(crawler))
        self.assertEqual(3, len(mining))
        for crawler_collection, mining_collection in zip(crawler, mining):
            crawler_url = crawler_collection.findtext('item/resource')
            mining_url = mining_collection.findtext('item/resource')
            self.assertNotIn('format=xml', mining_url)
            self.assertEqual(crawler_url, mining_url)

    def test_citations_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'en', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLArticleCitationsPipe()
        raw, xml = xmlcrossref.transform(data)
        self.assertEqual(
            3, len(xml.findall('.//journal_article//citation_list')))


    def test_every_journal_article_must_contain_own_license(self):
            self._article.data["license"] = "by/4.0"

            xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                ["pt", "en", "es"]
            )

            data = [self._article, xmlcrossref]
            xmlcrossref = export_crossref.XMLPermissionsPipe()
            _, xml = xmlcrossref.transform(data)

            programs = xml.findall(
                ".//{http://www.crossref.org/AccessIndicators.xsd}program"
            )
            self.assertEqual(3, len(programs))

            for journal_article in xml.findall(".//journal_article"):
                with self.subTest(journal_article=journal_article):
                    program = journal_article.findall(
                        ".//{http://www.crossref.org/AccessIndicators.xsd}program"
                    )
                    self.assertIsNotNone(program)
                    self.assertEqual(1, len(program))
                    self.assertEqual(
                        3,
                        len(
                            program[0].findall(
                                "{http://www.crossref.org/AccessIndicators.xsd}license_ref"
                            )
                        ),
                    )
                    self.assertIsNotNone(
                        program[0].findall(
                            "{http://www.crossref.org/AccessIndicators.xsd}free_to_read"
                        )
                    )


    def test_journal_article_should_not_contain_licenses(self):
            xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
                ["pt", "en", "es"]
            )

            data = [self._article, xmlcrossref]
            xmlcrossref = export_crossref.XMLPermissionsPipe()
            _, xml = xmlcrossref.transform(data)

            programs = xml.findall(
                ".//{http://www.crossref.org/AccessIndicators.xsd}program"
            )

            self.assertIsNotNone(programs)


class ExportCrossRef_MultiLingueDoc_with_DOI_pt_es_Tests(unittest.TestCase):

    def setUp(self):
        article_json = {
            "fulltexts": {
                "pdf": {
                    "es": "http://www.scielo.br/pdf/rsp/v44n4/es_07.pdf",
                    "en": "http://www.scielo.br/pdf/rsp/v44n4/en_07.pdf",
                    "pt": "http://www.scielo.br/pdf/rsp/v44n4/07.pdf"
                },
                "html": {
                    "es": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=es",
                    "en": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=en",
                    "pt": "http://www.scielo.br/scielo.php?script=sci_arttext&pid=S0034-89102010000400007&tlng=pt"
                }
            },
            "collection": "scl",
            "code": "S0034-89102010000400007",
            "doi": "10.1590/S0034-89102010000400007",
            "body": {
                "pt": "Body PT",
                "es": "Body ES",
                "en": "Body EN"
            },
            "article": {
                "v880": [
                    {
                        "_": "S0034-89102010000400007"
                    }
                ],
                "v237": [
                    {
                        "_": "10.1590/S0034-89102010000400007"
                    }
                ],
                "v223": [
                    {
                        "_": "20100801"
                    }
                ],
                "v65": [
                    {
                        "_": "2010"
                    }
                ],
                "v601": [
                    {
                        "_": "en"
                    },
                    {
                        "_": "es"
                    },
                ],
                "v40": [
                    {
                        "_": "pt"
                    }
                ],
                "v10": [
                    {
                        "s": "Bamgboye",
                        "r": "ND",
                        "_": "",
                        "n": "EL"
                    }
                ],
                "v14": [
                    {
                        "f": "14",
                        "l": "20",
                    }
                ],
                "v12": [
                    {
                        "l": "pt",
                        "_": "Perfil epidemiológico dos pacientes em terapia"
                        " renal substitutiva no Brasil, 2000-2004"
                    },
                    {
                        "l": "en",
                        "_": "Epidemiological profile of patients on"
                        " renal replacement therapy in Brazil, 2000-2004"
                    },
                    {
                        "l": "es",
                        "_": "Perfil epidemiológico de los pacientes en terapia"
                        " renal substitutiva en Brasil, 2000-2004"
                    }
                ],
                "v337": [
                    {
                        "l": "pt",
                        "d": "10.1590/S0034-89102010000400007",
                    },
                    {
                        "l": "es",
                        "d": "10.1590/ID.es"
                    }

                ],
                "v83": [
                    {
                        "a": "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
                        "l": "pt",
                        "_": ""
                    },
                    {
                        "a": "OBJECTIVE: To describe the clinical and epidemiological profile...",
                        "l": "en",
                        "_": ""
                    },
                    {
                        "a": "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
                        "l": "es",
                        "_": ""
                    }
                ]
            },
            "citations": [
                {
                    "v30": [
                        {
                            "_": "Ethn Dis."
                        }
                    ],
                    "v31": [
                        {
                            "_": "16"
                        }
                    ],
                    "v32": [
                        {
                            "s": "2",
                            "_": "2"
                        }
                    ],
                    "v118": [
                        {
                            "_": "1"
                        }
                    ],
                    "v12": [
                        {
                            "l": "en",
                            "_": "End-stage renal disease in sub-Saharan Africa."
                        }
                    ],
                    "v65": [
                        {
                            "_": "20060000"
                        }
                    ],
                    "v64": [
                        {
                            "_": "2006"
                        }
                    ],
                    "v14": [
                        {
                            "_": "2,5,9"
                        }
                    ],
                    "v880": [
                        {
                            "_": "S0034-8910201000040000700001"
                        }
                    ],
                    "v701": [
                        {
                            "_": "1"
                        }
                    ],
                    "v865": [
                        {
                            "_": "20100800"
                        }
                    ],
                    "v702": [
                        {
                            "_": "V:\\Scielo\\serial\\rsp\\v44n4\\markup\\07.htm"
                        }
                    ],
                    "v10": [
                        {
                            "s": "Bamgboye",
                            "r": "ND",
                            "_": "",
                            "n": "EL"
                        }
                    ]
                },
            ],
            "issue": {
                "issue": {},
            },
        }
        self._article = Article(article_json)

    def test_journal_article_element(self):
        xmlcrossref = ET.Element('doi_batch')
        body = ET.Element('body')
        body.append(ET.Element('journal'))
        xmlcrossref.append(body)

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLJournalArticlePipe()
        raw, xml = xmlcrossref.transform(data)

        langs = ['pt', 'es']
        self.assertEqual(len(xml.findall('.//journal_article')), 2)
        for ja, lang in zip(
                xml.findall('.//journal_article'), langs):
            with self.subTest(lang):
                self.assertEqual(ja.get('language'), lang)

    def test_article_titles_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlesPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(len(xml.findall('.//journal_article/titles')), 2)

    def test_article_title_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'], 'titles')

        self._article.data["article"]["v12"] = [
            {
                "l": "pt",
                "_": "Perfil epidemiológico dos pacientes em terapia"
                " renal substitutiva no Brasil, 2000-2004"
            },
            {
                "l": "es",
                "_": "Perfil epidemiológico de los pacientes en terapia"
                " renal substitutiva en Brasil, 2000-2004"
            }
        ]
        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlePipe()
        raw, xml = xmlcrossref.transform(data)

        expected_titles = [
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
            'Perfil epidemiológico de los pacientes en terapia renal substitutiva en Brasil, 2000-2004',
        ]
        expected_alt_titles = [
            'Perfil epidemiológico de los pacientes en terapia renal substitutiva en Brasil, 2000-2004',
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
        ]
        titles = [node.text for node in xml.findall(".//journal_article//title")]
        alt_titles = [node.text for node in xml.findall(".//journal_article//original_language_title")]

        self.assertEqual(expected_titles, titles)
        self.assertEqual(expected_alt_titles, alt_titles)

    def test_article_title_element_once(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt'], 'titles')

        self._article.data["article"]["v12"] = [
            {
                "l": "pt",
                "_": "Perfil epidemiológico dos pacientes em terapia"
                " renal substitutiva no Brasil, 2000-2004"
            },
        ]
        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleTitlePipe()
        raw, xml = xmlcrossref.transform(data)

        expected_titles = [
            'Perfil epidemiológico dos pacientes em terapia renal substitutiva no Brasil, 2000-2004',
        ]
        expected_alt_titles = []
        titles = [node.text for node in xml.findall(".//journal_article//title")]
        alt_titles = [node.text for node in xml.findall(".//journal_article//original_language_title")]

        self.assertEqual(expected_titles, titles)
        self.assertEqual(expected_alt_titles, alt_titles)

    def test_article_contributors_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticleContributorsPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            2, len(xml.findall('.//journal_article')))
        self.assertEqual(
            2, len(xml.findall('.//journal_article/contributors')))

    def test_article_publication_date_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLArticlePubDatePipe()
        raw, xml = xmlcrossref.transform(data)
        self.assertEqual(
            2, len(xml.findall('.//journal_article//publication_date')))
        for i, pubdate in enumerate(
                xml.findall('.//journal_article//publication_date')):
            with self.subTest(label=i):
                self.assertEqual(pubdate.findtext('year'), '2010')
                self.assertEqual(pubdate.findtext('month'), None)
                self.assertEqual(pubdate.findtext('data'), None)

    def test_article_pages_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLPagesPipe()
        raw, xml = xmlcrossref.transform(data)
        self.assertEqual(
            2, len(xml.findall('.//journal_article//pages')))
        for i, node in enumerate(
                xml.findall('.//journal_article//pages')):
            with self.subTest(label=i):
                self.assertEqual(node.findtext('first_page'), '14')
                self.assertEqual(node.findtext('last_page'), '20')

    def test_article_pid_element(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]

        xmlcrossref = export_crossref.XMLPIDPipe()
        raw, xml = xmlcrossref.transform(data)
        self.assertEqual(
            2, len(xml.findall('.//journal_article//publisher_item')))
        for i, node in enumerate(
                xml.findall('.//journal_article//publisher_item')):
            with self.subTest(label=i):
                self.assertEqual(
                    node.findtext('identifier'),
                    'S0034-89102010000400007')

    def test_doi_data_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLDOIDataPipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            2, len(xml.findall('.//journal_article')))
        self.assertEqual(
            2, len(xml.findall('.//doi_data')))

    def test_doi_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLDOIPipe()
        raw, xml = xmlcrossref.transform(data)

        expected_content = [
            ('10.1590/S0034-89102010000400007', 0),
            ('10.1590/ID.es', 2),
        ]
        self.assertEqual(
            2, len(xml.findall('.//journal_article')))
        self.assertEqual(
            2, len(xml.findall('.//doi_data/doi')))

        for doi, content in zip(
                xml.findall('.//doi_data/doi'), expected_content):
            with self.subTest(label=content[1]):
                self.assertEqual(content[0], doi.text)

    def test_resource_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLResourcePipe()
        raw, xml = xmlcrossref.transform(data)

        expected_content = [
            ("http://www.scielo.br/scielo.php?"
                "script=sci_arttext&pid="
             "S0034-89102010000400007&tlng=pt", 0),
            ("http://www.scielo.br/scielo.php?"
                "script=sci_arttext&pid="
             "S0034-89102010000400007&tlng=es", 2),
        ]
        self.assertEqual(
            2, len(xml.findall('.//journal_article')))
        self.assertEqual(
            2, len(xml.findall('.//doi_data/resource')))

        for resource, content in zip(
                xml.findall('.//doi_data/resource'), expected_content):
            with self.subTest(label=content[1]):
                self.assertEqual(content[0], resource.text)

    def test_article_abstracts_elem_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLArticleAbstractPipe()
        raw, xml = xmlcrossref.transform(data)

        expected_abstracts = [
            "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
            "OBJECTIVE: To describe the clinical and epidemiological profile...",
            "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
            "OBJETIVO: Describir el perfil epidemiol\u00f3gico y cl\u00ednico...",
            "OBJETIVO: Descrever o perfil epidemiol\u00f3gico...",
            "OBJECTIVE: To describe the clinical and epidemiological profile...",
        ]

        abstract_nodes = xml.findall(
            './/{http://www.ncbi.nlm.nih.gov/JATS1}abstract/{http://www.ncbi.nlm.nih.gov/JATS1}p')
        self.assertEqual(2, len(xml.findall('.//journal_article')))
        self.assertEqual(6, len(abstract_nodes))

        xml_abstracts = [a.text for a in abstract_nodes]
        self.assertEqual(expected_abstracts, xml_abstracts)

    def test_related_item_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLProgramRelatedItemPipe()
        raw, xml = xmlcrossref.transform(data)

        expected_content = [
            ('10.1590/ID.es',
             "Perfil epidemiológico de los pacientes en terapia"
             " renal substitutiva en Brasil, 2000-2004",
             0,
             "hasTranslation",
             ),
            ('10.1590/S0034-89102010000400007',
             "Perfil epidemiológico dos pacientes em terapia"
             " renal substitutiva no Brasil, 2000-2004",
             1,
             "isTranslationOf",
             ),
        ]
        self.assertEqual(
            2, len(xml.findall('.//program')))
        self.assertEqual(
            2, len(xml.findall('.//program/related_item/intra_work_relation')))
        self.assertEqual(
            2, len(xml.findall('.//program/related_item/description')))

        for related_item, content in zip(
                xml.findall('.//program/related_item'), expected_content):
            with self.subTest(label=content[2]):
                self.assertEqual(
                    content[1], related_item.findtext('description'))
                intra_work_relation = related_item.find('intra_work_relation')
                self.assertEqual(
                    content[0], intra_work_relation.text)
                self.assertEqual(
                    'doi', intra_work_relation.attrib.get('identifier-type'))
                self.assertEqual(
                    content[3],
                    intra_work_relation.attrib.get('relationship-type'))

    def test_collection_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'], 'doi_data')

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLCollectionPipe()
        raw, xml = xmlcrossref.transform(data)

        texts = [
            "http://www.scielo.br/scielo.php?script=sci_pdf&pid=S0034-89102010000400007&tlng=pt",
            "http://www.scielo.br/scielo.php?script=sci_pdf&pid=S0034-89102010000400007&tlng=es",
        ]

        self.assertEqual(
            2, len(xml.findall('.//doi_data//collection')))
        for res, text in zip(
                xml.findall('.//doi_data/collection/item/resource'), texts):
            with self.subTest(text):
                self.assertEqual(res.text, text)

    def test_citations_for_multilingue_document(self):
        xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'])

        data = [self._article, xmlcrossref]
        xmlcrossref = export_crossref.XMLArticleCitationsPipe()
        raw, xml = xmlcrossref.transform(data)
        self.assertEqual(
            2, len(xml.findall('.//journal_article//citation_list')))


class ExportCrossRef_XMLArticlePubDatePipe_Tests(unittest.TestCase):

    def setUp(self):
        self.xmlcrossref = ET.Element('doi_batch')
        journal_article = ET.Element('journal_article')
        journal_article.set('publication_type', 'full_text')
        journal = ET.Element('journal')
        journal.append(journal_article)
        body = ET.Element('body')
        body.append(journal)
        self.xmlcrossref.append(body)

    def test_article_publication_date_element_aop_article(self):
        _raw_json = {
            'issue': {
                'issue': {'v32': [{'_': 'ahead'}]},
             },
            'article': {
                'v32': [{'_': 'ahead'}],
                'v223': [{'_': '20190325'}],
            },
        }
        _article = Article(_raw_json)
        data = [_article, self.xmlcrossref]

        xmlcrossref = export_crossref.XMLArticlePubDatePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            b'<doi_batch><body><journal><journal_article publication_type="full_text"><publication_date media_type="online"><month>03</month><day>25</day><year>2019</year></publication_date></journal_article></journal></body></doi_batch>',
            ET.tostring(xml)
        )

    def test_article_publication_date_element_issue_article(self):
        _raw_json = {
            'issue': {
                'issue': {'v32': [{'_': '10'}]},
            },
            'article': {
                'v32': [{'_': '10'}],
                'v65': [{'_': '20190300'}],
            },
        }
        _article = Article(_raw_json)
        data = [_article, self.xmlcrossref]

        xmlcrossref = export_crossref.XMLArticlePubDatePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            b'<doi_batch><body><journal><journal_article publication_type="full_text"><publication_date media_type="online"><month>03</month><year>2019</year></publication_date></journal_article></journal></body></doi_batch>',
            ET.tostring(xml)
        )

    def test_article_publication_date_element_continuospub_article(self):
        _raw_json = {
            'issue': {
                'issue': {'v32': [{'_': '10'}]},
            },
            'article': {
                'v32': [{'_': '10'}],
                'v65': [{'_': '20190000'}],
            },
        }
        _article = Article(_raw_json)
        data = [_article, self.xmlcrossref]

        xmlcrossref = export_crossref.XMLArticlePubDatePipe()
        raw, xml = xmlcrossref.transform(data)

        self.assertEqual(
            b'<doi_batch><body><journal><journal_article publication_type="full_text"><publication_date media_type="online"><year>2019</year></publication_date></journal_article></journal></body></doi_batch>',
            ET.tostring(xml)
        )


class ExportCrossRef_XMLIssuePipe_Tests(unittest.TestCase):

    def setUp(self):
        self.xmlcrossref = ET.Element('doi_batch')
        journal = ET.Element('journal')
        journal.append(ET.Element('journal_issue'))
        body = ET.Element('body')
        body.append(journal)
        self.xmlcrossref.append(body)

    def test_aop_element(self):
        _raw_json = {
            'issue':
                {'issue':
                    {'v32': [{'_': 'ahead'}]},
                 },
            'article':
                {'v32': [{'_': 'ahead'}]},
            }
        _article = Article(_raw_json)

        data = [_article, self.xmlcrossref]

        _xmlcrossref = export_crossref.XMLIssuePipe()
        raw, xml = _xmlcrossref.transform(data)

        self.assertEqual(xml.find('.//journal_issue/issue'), None)
        self.assertEqual(
            b'<doi_batch><body><journal><journal_issue/></journal></body></doi_batch>',
            ET.tostring(xml))

    def test_issue_element(self):
        _raw_json = {
            'issue':
                {'issue':
                    {'v32': [{'_': '10'}]},
                 },
            'article':
                {'v32': [{'_': '10'}]},
            }
        _article = Article(_raw_json)

        data = [_article, self.xmlcrossref]

        _xmlcrossref = export_crossref.XMLIssuePipe()
        raw, xml = _xmlcrossref.transform(data)

        self.assertEqual(xml.findtext('.//journal_issue/issue'), '10')
        self.assertEqual(
            b'<doi_batch><body><journal><journal_issue><issue>10</issue></journal_issue></journal></body></doi_batch>',
            ET.tostring(xml))


class ExportCrossRef_XMLVolumePipe_Tests(unittest.TestCase):

    def setUp(self):
        self.xmlcrossref = ET.Element('doi_batch')
        journal = ET.Element('journal')
        journal.append(ET.Element('journal_issue'))
        body = ET.Element('body')
        body.append(journal)
        self.xmlcrossref.append(body)

    def test_aop_element(self):
        _raw_json = {
            'issue':
                {'issue':
                    {'v32': [{'_': 'ahead'}]},
                 },
            'article':
                {'v32': [{'_': 'ahead'}]},
            }
        _article = Article(_raw_json)
        data = [_article, self.xmlcrossref]

        _xmlcrossref = export_crossref.XMLVolumePipe()
        raw, xml = _xmlcrossref.transform(data)
        self.assertEqual(
            b'<doi_batch><body><journal><journal_issue/></journal></body></doi_batch>',
            ET.tostring(xml))

class ExportCrossRef_XMLCrossmarkUpdatesPipe_Tests(unittest.TestCase):
    POLICY_DOI = '10.1590/crossmark-policy'

    def setUp(self):
        self.xmlcrossref = create_xmlcrossref_with_n_journal_article_element(
            ['pt'], 'publisher_item')
        self.raw = Mock(
            related_documents=[],
            document_type='undefined',
            document_publication_date='2026-09-22',
            scielo_domain='www.scielo.br',
            collection_acronym='scl',
        )
        self.pipe = export_crossref.XMLCrossmarkUpdatesPipe()
        self.related_article = Mock(
            publication_date='2026-09-22',
        )
        self.related_article_patch = patch.object(
            self.pipe,
            '_get_related_article',
            return_value=self.related_article,
        )
        self.related_article_patch.start()

    def tearDown(self):
        self.related_article_patch.stop()

    def transform(self, raw=None, xml=None, policy_doi=None):
        with patch.object(
                self.pipe, '_get_policy_doi', return_value=policy_doi):
            return self.pipe.transform([
                raw or self.raw,
                xml if xml is not None else self.xmlcrossref,
            ])

    def test_resolve_all_supported_related_article_types(self):
        cases = [
            ('corrected-article', 'correction'),
            ('retracted-article', 'retraction'),
            ('partial-retraction', 'partial_retraction'),
            ('addended-article', 'addendum'),
            ('addendum', 'addendum'),
            ('expression-of-concern', 'expression_of_concern'),
        ]

        for related_article_type, expected in cases:
            with self.subTest(related_article_type=related_article_type):
                result = self.pipe._resolve_update_type(
                    {'related_article_type': related_article_type},
                    'undefined',
                )
                self.assertEqual(expected, result)

    def test_resolve_generic_correction_targets_only_for_corrections(self):
        for related_article_type in ('article', 'review-article'):
            with self.subTest(related_article_type=related_article_type):
                related_article = {
                    'related_article_type': related_article_type,
                }
                self.assertEqual(
                    'correction',
                    self.pipe._resolve_update_type(
                        related_article, 'correction'),
                )
                self.assertIsNone(
                    self.pipe._resolve_update_type(
                        related_article, 'research-article'),
                )

    def test_do_not_infer_update_types_missing_from_article_meta(self):
        unsupported_types = (
            'clarification',
            'corrigendum',
            'erratum',
            'new_edition',
            'new_version',
            'removal',
            'withdrawal',
        )

        for related_article_type in unsupported_types:
            with self.subTest(related_article_type=related_article_type):
                self.assertIsNone(self.pipe._resolve_update_type(
                    {'related_article_type': related_article_type},
                    'undefined',
                ))

    def test_get_related_article_by_doi_from_thrift_server(self):
        client = Mock()
        client.get_article.return_value = json.dumps({
            'collection': 'scl',
            'article': {
                'v223': [{'_': '20260922'}],
            },
        })

        with patch.object(
                export_crossref, 'ARTICLEMETA_THRIFT_HOST',
                'articlemeta-thriftserver'), patch.object(
                export_crossref, 'ARTICLEMETA_THRIFT_PORT', 11620), patch.object(
                export_crossref, 'ARTICLEMETA_THRIFT_TIMEOUT', 5000), patch.object(
                    export_crossref,
                    'make_client',
                    return_value=client) as make_client:
                article = (
                    export_crossref.XMLCrossmarkUpdatesPipe
                    ._get_related_article('10.1590/original', 'scl')
                )

        make_client.assert_called_once_with(
            export_crossref.articlemeta_thrift.ArticleMeta,
            'articlemeta-thriftserver',
            11620,
            timeout=5000,
        )
        client.get_article.assert_called_once_with(
            '10.1590/original',
            'scl',
            False,
            '',
            False,
        )
        client.close.assert_called_once_with()
        self.assertEqual('2026-09-22', article.document_publication_date)

    def test_complete_partial_publication_date_with_day(self):
        self.assertEqual(
            '2013-10-01',
            self.pipe._complete_update_date('2013-10'),
        )
        self.assertEqual(
            '2013-01-01',
            self.pipe._complete_update_date('2013'),
        )
        self.assertEqual(
            '2026-09-22',
            self.pipe._complete_update_date('2026-09-22'),
        )

        self.related_article.publication_date = '2013-10'
        self.raw.related_documents = [{
            'id': '10.1590/corrected',
            'related_article_type': 'corrected-article',
            'ext_link_type': 'doi',
        }]

        _, xml = self.transform(policy_doi=self.POLICY_DOI)
        update = xml.find('.//updates/update')
        self.assertEqual('2013-10-01', update.get('date'))

    def test_create_multiple_updates_in_schema_order(self):
        self.raw.related_documents = [
            {
                'id': '10.1590/corrected',
                'related_article_type': 'corrected-article',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/retracted',
                'related_article_type': 'retracted-article',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/partial',
                'related_article_type': 'partial-retraction',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/addendum',
                'related_article_type': 'addendum',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/concern',
                'related_article_type': 'expression-of-concern',
                'ext_link_type': 'doi',
            },
        ]

        _, xml = self.transform(policy_doi=self.POLICY_DOI)

        journal_article = xml.find('.//journal_article')
        self.assertEqual(
            ['publisher_item', 'crossmark'],
            [child.tag for child in journal_article],
        )
        crossmark = journal_article.find('crossmark')
        self.assertEqual(
            ['crossmark_policy', 'crossmark_domains', 'updates'],
            [child.tag for child in crossmark],
        )
        self.assertEqual(
            self.POLICY_DOI,
            crossmark.findtext('crossmark_policy'),
        )
        self.assertEqual(
            'www.scielo.br',
            crossmark.findtext(
                'crossmark_domains/crossmark_domain/domain'),
        )
        updates = crossmark.findall('updates/update')
        self.assertEqual(
            [
                'correction',
                'retraction',
                'partial_retraction',
                'addendum',
                'expression_of_concern',
            ],
            [update.get('type') for update in updates],
        )
        self.assertEqual(
            ['2026-09-22'] * 5,
            [update.get('date') for update in updates],
        )

    def test_ignore_inverse_non_doi_and_missing_identifier_relations(self):
        self.raw.related_documents = [
            {
                'id': '10.1590/correction',
                'related_article_type': 'correction-forward',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/retraction',
                'related_article_type': 'retraction-forward',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/retracted',
                'related_article_type': 'retracted-forward',
                'ext_link_type': 'doi',
            },
            {
                'id': '10.1590/concern',
                'related_article_type': 'object-of-concern',
                'ext_link_type': 'doi',
            },
            {
                'id': '978-65-00-00000-0',
                'related_article_type': 'addendum',
                'ext_link_type': 'isbn',
            },
            {
                'related_article_type': 'corrected-article',
                'ext_link_type': 'doi',
            },
        ]

        _, xml = self.transform(policy_doi=self.POLICY_DOI)

        crossmark = xml.find('.//crossmark')
        self.assertEqual(
            ['crossmark_policy', 'crossmark_domains'],
            [child.tag for child in crossmark],
        )
        self.assertIsNone(crossmark.find('updates'))

    def test_policy_is_required_and_domain_and_updates_are_optional(self):
        self.raw.related_documents = [{
            'id': '10.1590/corrected',
            'related_article_type': 'corrected-article',
            'ext_link_type': 'doi',
        }]

        _, missing_policy = self.transform(policy_doi=None)
        self.assertIsNone(missing_policy.find('.//crossmark'))

        self.raw.scielo_domain = None
        _, missing_domain = self.transform(policy_doi=self.POLICY_DOI)
        crossmark = missing_domain.find('.//crossmark')
        self.assertEqual(
            ['crossmark_policy', 'updates'],
            [child.tag for child in crossmark],
        )

        xml = create_xmlcrossref_with_n_journal_article_element(
            ['pt'], 'publisher_item')
        self.raw.scielo_domain = 'www.scielo.br'
        self.related_article.publication_date = None
        _, missing_date = self.transform(xml=xml, policy_doi=self.POLICY_DOI)
        crossmark = missing_date.find('.//crossmark')
        self.assertEqual(
            ['crossmark_policy', 'crossmark_domains'],
            [child.tag for child in crossmark],
        )
        self.assertIsNone(crossmark.find('updates'))

    def test_move_access_indicators_and_funding_to_custom_metadata(self):
        self.raw.related_documents = [{
            'id': '10.1590/corrected',
            'related_article_type': 'corrected-article',
            'ext_link_type': 'doi',
        }]
        self.raw.project_sponsor = [{'orgname': 'CNPQ'}]
        self.raw.award_ids = ['123']
        access_program = ET.Element(
            '{http://www.crossref.org/AccessIndicators.xsd}program')
        self.xmlcrossref.find('.//journal_article').append(access_program)

        _, xml = self.transform(policy_doi=self.POLICY_DOI)
        _, xml = export_crossref.XMLFundingDataPipe().transform(
            [self.raw, xml])

        journal_article = xml.find('.//journal_article')
        crossmark = journal_article.find('crossmark')
        custom_metadata = crossmark.find('custom_metadata')
        self.assertEqual(
            [
                '{http://www.crossref.org/fundref.xsd}program',
                '{http://www.crossref.org/AccessIndicators.xsd}program',
            ],
            [child.tag for child in custom_metadata],
        )
        direct_programs = [
            child for child in journal_article
            if ET.QName(child).namespace in (
                'http://www.crossref.org/fundref.xsd',
                'http://www.crossref.org/AccessIndicators.xsd',
            )
        ]
        self.assertEqual([], direct_programs)

    def test_add_crossmark_only_to_original_language_article(self):
        self.raw.related_documents = [{
            'id': '10.1590/corrected',
            'related_article_type': 'corrected-article',
            'ext_link_type': 'doi',
        }]
        xml = create_xmlcrossref_with_n_journal_article_element(
            ['pt', 'es'], 'publisher_item')

        _, xml = self.transform(xml=xml, policy_doi=self.POLICY_DOI)

        journal_articles = xml.findall('.//journal_article')
        self.assertIsNotNone(journal_articles[0].find('crossmark'))
        self.assertIsNone(journal_articles[1].find('crossmark'))


class ExportCrossRef_XMLFundingData_Tests(unittest.TestCase):
    def setUp(self):
        namespace_map = {
            "xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "jats": "http://www.ncbi.nlm.nih.gov/JATS1",
            "ai": "http://www.crossref.org/AccessIndicators.xsd",
            "fr": "http://www.crossref.org/fundref.xsd",
        }

        ET.register_namespace('xsi', "http://www.w3.org/2001/XMLSchema-instance")
        ET.register_namespace('jats', "http://www.ncbi.nlm.nih.gov/JATS1")
        ET.register_namespace('ai', "http://www.crossref.org/AccessIndicators.xsd")
        ET.register_namespace('fr', "http://www.crossref.org/fundref.xsd")

        self.xmlcrossref =  ET.Element(
            '{http://www.crossref.org/schema/5.5.0}doi_batch',
            nsmap=namespace_map,
            attrib={
                '{http://www.w3.org/2001/XMLSchema-instance}schemaLocation': (
                    "http://www.crossref.org/schema/5.5.0 "
                    "https://data.crossref.org/schemas/crossref5.5.0.xsd"
                ),
                'version': '5.5.0'
            }
        )
        journal = ET.Element('journal')
        journal_article = ET.Element('journal_article')
        publisher_item = ET.Element('publisher_item')
        xxx = ET.Element('xxx')
        body = ET.Element('body')

        journal_article.append(publisher_item)
        journal_article.append(xxx)
        journal.append(journal_article)

        body.append(journal)
        self.xmlcrossref.append(body)

    def test_funding_data_element(self):
        _raw_json = {
            'article':
                {
                    'v58': [
                        {
                            "_": "CNPQ"
                        },
                        {
                            "_": "Ministério da Saúde"
                        }
                    ],
                    'v60': [
                        {
                            "_": "nº 308051/2022-0-CNPQ"
                        },
                        {
                            "_": "nº 18/2020"
                        }
                    ],
                },
            }
        _article = Article(_raw_json)
        data = [_article, self.xmlcrossref]

        _xmlcrossref = export_crossref.XMLFundingDataPipe()
        raw, xml = _xmlcrossref.transform(data)

        publisher_item = xml.xpath(".//journal_article/publisher_item")[-1]

        self.assertEqual(publisher_item.getnext().find("*").tag, "{http://www.crossref.org/fundref.xsd}assertion")
        self.assertIn("fr:program", ET.tostring(xml).decode("utf-8"))


class ExportCrossRef_XMLArticleContributorsCredit_Tests(unittest.TestCase):

    CONCEPTUALIZATION = 'conceptualization'
    INVESTIGATION = 'investigation'
    SOFTWARE = 'software'

    @staticmethod
    def _credit(role, given_names, last_name, orcid=None):
        return {
            'role': role,
            'role_label': role,
            'contrib_person': {
                'given_names': given_names,
                'last_name': last_name,
                'orcid': orcid,
            },
        }

    @staticmethod
    def _json_response(payload):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = payload
        return response

    def setUp(self):
        self.db = mongomock.MongoClient().db
        self.broker = controller.DataBroker(self.db)
        self.pid = 'S0034-89102010000400007'
        self.other_pid = 'S0034-89102010000400008'
        self.databroker = patch.object(
            export_crossref, 'get_databroker', return_value=self.broker)
        self.core_url = patch.object(
            export_crossref, 'CORE_API_BASE_URL', 'http://core.test')
        self.databroker.start()
        self.core_url.start()

    def tearDown(self):
        self.databroker.stop()
        self.core_url.stop()
        if hasattr(export_crossref.get_databroker, '_cached_databroker'):
            del export_crossref.get_databroker._cached_databroker

    def _article(self, pid=None, authors=None, affiliations=None):
        raw = Mock()
        raw.authors = authors if authors is not None else [{
            'given_names': 'Maria',
            'surname': 'Silva',
            'orcid': '0000-0002-1825-0097',
        }]
        raw.affiliations = affiliations
        raw.publisher_id = pid or self.pid
        raw.data = {'article': {'v880': [{'_': raw.publisher_id}]}}
        return raw

    def _transform(self, raw):
        xml = ET.fromstring(
            '<doi_batch><body><journal><journal_article/>'
            '</journal></body></doi_batch>'
        )
        return export_crossref.XMLArticleContributorsPipe().transform(
            [raw, xml])

    def test_cached_credits_skip_the_core_endpoint(self):
        self.broker.articlecreditmeta.save(self.pid, [
            self._credit(
                self.CONCEPTUALIZATION, 'Maria', 'Silva',
                '0000-0002-1825-0097'),
        ])

        with patch('articlemeta.export_crossref.requests.get') as get:
            _, xml = self._transform(self._article())

        get.assert_not_called()
        role = xml.find('.//role')
        self.assertEqual('conceptualization', role.get('type'))
        self.assertEqual('credit', role.get('vocab'))
        self.assertEqual(
            'author', xml.find('.//person_name').get('contributor_role'))

    def test_missing_cache_fetches_pid_v2_and_stores_roles(self):
        payload = {
            'count': 1,
            'next': None,
            'results': [
                self._credit(
                    self.CONCEPTUALIZATION, 'Outro', 'Nome',
                    '0000-0002-1825-0097'),
            ],
        }
        with patch(
                'articlemeta.export_crossref.requests.get',
                return_value=self._json_response(payload)) as get:
            _, xml = self._transform(self._article())

        get.assert_called_once_with(
            'http://core.test/api/v1/credit/',
            params={'pid': self.pid},
            timeout=10,
        )
        self.assertEqual(
            ['conceptualization'],
            [role.get('type') for role in xml.findall('.//role')],
        )
        self.assertEqual(
            payload['results'],
            self.broker.articlecreditmeta.get(self.pid),
        )

    def test_credits_from_another_article_are_not_reused(self):
        self.broker.articlecreditmeta.save(self.pid, [
            self._credit(
                self.CONCEPTUALIZATION, 'Maria', 'Silva',
                '0000-0002-1825-0097'),
        ])
        self.broker.articlecreditmeta.save(self.other_pid, [
            self._credit(self.SOFTWARE, 'Ana', 'Lima', '0000-0001-0000-0000'),
        ])

        with patch('articlemeta.export_crossref.requests.get') as get:
            _, xml = self._transform(self._article())

        get.assert_not_called()
        self.assertEqual(
            ['conceptualization'],
            [role.get('type') for role in xml.findall('.//role')],
        )

    def test_core_failure_keeps_xml_and_does_not_store(self):
        with patch(
                'articlemeta.export_crossref.requests.get',
                side_effect=RuntimeError('core down')):
            _, xml = self._transform(self._article())

        self.assertEqual([], xml.findall('.//role'))
        self.assertEqual(
            'author', xml.find('.//person_name').get('contributor_role'))
        self.assertIsNone(self.broker.articlecreditmeta.get(self.pid))

    def test_paginated_core_response_is_stored_together(self):
        page_1 = {
            'count': 2,
            'next': 'http://core.test/api/v1/credit/?pid=%s&page=2' % self.pid,
            'results': [
                self._credit(
                    self.CONCEPTUALIZATION, 'Maria', 'Silva',
                    '0000-0002-1825-0097'),
            ],
        }
        page_2 = {
            'count': 2,
            'next': None,
            'results': [
                self._credit(
                    self.INVESTIGATION, 'Maria', 'Silva',
                    '0000-0002-1825-0097'),
            ],
        }

        def side_effect(url, params=None, timeout=None):
            if params:
                return self._json_response(page_1)
            return self._json_response(page_2)

        with patch(
                'articlemeta.export_crossref.requests.get',
                side_effect=side_effect) as get:
            _, xml = self._transform(self._article())

        self.assertEqual(2, get.call_count)
        self.assertEqual(
            ['conceptualization', 'investigation'],
            [role.get('type') for role in xml.findall('.//role')],
        )
        self.assertEqual(
            page_1['results'] + page_2['results'],
            self.broker.articlecreditmeta.get(self.pid),
        )

    def test_empty_core_response_is_stored_and_not_requested_again(self):
        payload = {'count': 0, 'next': None, 'results': []}
        with patch(
                'articlemeta.export_crossref.requests.get',
                return_value=self._json_response(payload)) as get:
            self._transform(self._article())
            self._transform(self._article())

        get.assert_called_once()
        self.assertEqual([], self.broker.articlecreditmeta.get(self.pid))

    def test_name_match_when_orcid_is_absent(self):
        self.broker.articlecreditmeta.save(self.pid, [
            self._credit(self.INVESTIGATION, 'Maria', 'Silva'),
        ])
        raw = self._article(authors=[{
            'given_names': 'Maria',
            'surname': 'Silva',
        }])

        _, xml = self._transform(raw)

        self.assertEqual('investigation', xml.find('.//role').get('type'))

    def test_different_orcid_does_not_match_by_name(self):
        self.broker.articlecreditmeta.save(self.pid, [
            self._credit(
                self.SOFTWARE, 'Maria', 'Silva', '0000-0001-0000-0000'),
        ])

        _, xml = self._transform(self._article())

        self.assertEqual([], xml.findall('.//role'))

    def test_role_is_placed_before_affiliations_and_orcid(self):
        self.broker.articlecreditmeta.save(self.pid, [
            self._credit(
                self.CONCEPTUALIZATION, 'Maria', 'Silva',
                '0000-0002-1825-0097'),
        ])
        raw = self._article(
            authors=[{
                'given_names': 'Maria',
                'surname': 'Silva',
                'orcid': '0000-0002-1825-0097',
                'xref': ['A1'],
                'role': 'ed',
            }],
            affiliations=[{
                'index': 'A1',
                'institution': 'Example University',
            }],
        )

        _, xml = self._transform(raw)

        person = xml.find('.//person_name')
        self.assertEqual('editor', person.get('contributor_role'))
        self.assertEqual(
            ['given_name', 'surname', 'role', 'affiliations', 'ORCID'],
            [child.tag for child in person],
        )

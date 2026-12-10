# coding: utf-8
import json
import logging
import os
import re
import uuid
from copy import deepcopy
from datetime import datetime
from itertools import product

import plumber
import requests
import thriftpy2
from langdetect import DetectorFactory, LangDetectException, detect
from lxml import etree as ET
from thriftpy2.rpc import make_client
from xylose.scielodocument import Article, UnavailableMetadataException

from articlemeta.controller import get_databroker

logger = logging.getLogger(__name__)

logger = logging.getLogger(__name__)

DetectorFactory.seed = 0

SUPPLBEG_REGEX = re.compile(r'^0 ')
SUPPLEND_REGEX = re.compile(r' 0$')

articlemeta_thrift = thriftpy2.load(
    os.path.join(
        os.path.dirname(__file__), 'thrift', 'articlemeta.thrift'
    ),
    module_name='articlemeta_crossref_thrift',
)

ARTICLEMETA_THRIFT_HOST = os.environ.get(
    'ARTICLEMETA_THRIFT_HOST', '127.0.0.1'
)
ARTICLEMETA_THRIFT_PORT = int(
    os.environ.get('ARTICLEMETA_THRIFT_PORT', '11620')
)
ARTICLEMETA_THRIFT_TIMEOUT = int(
    os.environ.get('ARTICLEMETA_THRIFT_TIMEOUT', '3000')
)
CORE_API_BASE_URL = os.environ.get('CORE_API_BASE_URL', '').rstrip('/')


def _same_contributor(author, person):
    author_orcid = author.get('orcid')
    person_orcid = person.get('orcid')
    if author_orcid and person_orcid:
        return author_orcid == person_orcid
    return (
        author.get('surname') == person.get('last_name')
        and author.get('given_names') == person.get('given_names')
    )


def credit_types_for_author(author, credits):
    types = []
    for credit in credits or []:
        person = credit.get('contrib_person') or {}
        if not _same_contributor(author, person):
            continue
        role_type = credit.get('role')
        if role_type and role_type not in types:
            types.append(role_type)
    return types


def fetch_core_credits(pid_v2, base_url=None):
    """Lista paginada de GET /api/v1/credit/?pid=<pid_v2>. None se não houver URL."""
    base_url = CORE_API_BASE_URL if base_url is None else base_url
    base_url = (base_url or '').rstrip('/')
    if not base_url or not pid_v2:
        return None

    url = '%s/api/v1/credit/' % base_url
    params = {'pid': pid_v2}
    credits = []
    seen = set()
    while url and url not in seen:
        seen.add(url)
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, list):
            credits.extend(payload)
            break
        credits.extend(payload.get('results') or [])
        url = payload.get('next')
        params = None
    return credits


def load_article_credits(pid_v2, store, base_url=None):
    """Usa o Mongo do artigo. Só consulta o core quando o pid ainda não foi gravado."""
    if not pid_v2 or store is None:
        return []

    cached = store.get(pid_v2)
    if cached is not None:
        return cached

    try:
        fetched = fetch_core_credits(pid_v2, base_url=base_url)
    except Exception as exc:
        logger.warning(
            'Failed to fetch CRediT roles for pid_v2 %s: %s', pid_v2, exc)
        return []

    if fetched is None:
        return []

    try:
        store.save(pid_v2, fetched)
    except Exception as exc:
        logger.warning(
            'Failed to store CRediT roles for pid_v2 %s: %s', pid_v2, exc)
    return fetched


class SetupDoiBatchPipe(plumber.Pipe):

    def transform(self, data):

        nsmap = {
            'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
            'jats': 'http://www.ncbi.nlm.nih.gov/JATS1',
            'xml': 'http://www.w3.org/XML/1998/namespace',
            'ai': 'http://www.crossref.org/AccessIndicators.xsd',
            'fr': 'http://www.crossref.org/fundref.xsd'
        }

        el = ET.Element('doi_batch', nsmap=nsmap)
        el.set('version', '5.5.0')
        el.set('xmlns', 'http://www.crossref.org/schema/5.5.0')
        el.set(
            '{http://www.w3.org/2001/XMLSchema-instance}schemaLocation',
            'http://www.crossref.org/schema/5.5.0 '
            'https://data.crossref.org/schemas/crossref5.5.0.xsd'
        )

        return data, el


class XMLHeadPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('head')

        xml.append(el)

        return data


class XMLBodyPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('body')

        xml.append(el)

        return data


class XMLDoiBatchIDPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('doi_batch_id')

        el.text = uuid.uuid4().hex

        xml.find('./head').append(el)

        return data


class XMLTimeStampPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('timestamp')

        el.text = datetime.now().strftime('%Y%m%d%H%M%S%f')[:17]

        xml.find('./head').append(el)

        return data


class XMLDepositorPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('depositor')

        depositor_name = ET.Element('depositor_name')
        depositor_name.text = os.environ.get('DEPOSITOR_NAME', 'depositor')
        email_address = ET.Element('email_address')
        email_address.text = os.environ.get('DEPOSITOR_EMAIL_ADRRESS', 'name@domain.com')

        el.append(depositor_name)
        el.append(email_address)

        xml.find('./head').append(el)

        return data


class XMLRegistrantPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('registrant')

        el.text = os.environ.get('CROSSREF_REGISTRANT', 'registrant')

        xml.find('./head').append(el)

        return data


class XMLJournalPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('journal')

        xml.find('./body').append(el)

        return data


class XMLJournalMetadataPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('journal_metadata')

        xml.find('./body/journal').append(el)

        return data


class XMLJournalTitlePipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('full_title')
        el.text = raw.journal.title

        xml.find('./body/journal/journal_metadata').append(el)

        return data


class XMLAbbreviatedJournalTitlePipe(plumber.Pipe):

    def precond(data):

        raw, xml = data

        if not raw.journal.abbreviated_title:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        el = ET.Element('abbrev_title')
        el.text = raw.journal.abbreviated_title

        xml.find('./body/journal/journal_metadata').append(el)

        return data


class XMLISSNPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        if raw.journal.electronic_issn:
            el = ET.Element('issn')
            el.text = raw.journal.electronic_issn
            el.set('media_type', 'electronic')
            xml.find('./body/journal/journal_metadata').append(el)

        if raw.journal.print_issn:
            el = ET.Element('issn')
            el.text = raw.journal.print_issn
            el.set('media_type', 'print')
            xml.find('./body/journal/journal_metadata').append(el)

        return data


class XMLJournalIssuePipe(plumber.Pipe):
    def precond(data):
        raw, xml = data
        try:
            if raw.issue.is_ahead_of_print:
                raise plumber.UnmetPrecondition()
        except UnavailableMetadataException:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data
        el = ET.Element('journal_issue')
        xml.find('./body/journal').append(el)

        return data


def journal_issue_exists(data):
    raw, xml = data
    if xml.find('./body/journal/journal_issue') is None:
        raise plumber.UnmetPrecondition()


class XMLPubDatePipe(plumber.Pipe):
    @plumber.precondition(journal_issue_exists)
    def transform(self, data):
        raw, xml = data

        el = ET.Element('publication_date', media_type='online')
        date = raw.issue_publication_date  # ver export.CustomArticle

        # Month
        if date[5:7]:
            month = ET.Element('month')
            month.text = date[5:7]
            el.append(month)
        # Day
        if date[8:10]:
            day = ET.Element('day')
            day.text = date[8:10]
            el.append(day)
        # Year
        if date[0:4]:
            year = ET.Element('year')
            year.text = date[0:4]
            el.append(year)

        xml.find('./body/journal/journal_issue').append(el)

        return data


class XMLVolumePipe(plumber.Pipe):

    def precond(data):
        raw, __ = data
        if not raw.issue:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    @plumber.precondition(journal_issue_exists)
    def transform(self, data):
        raw, xml = data

        if raw.issue.volume:
            volume = ET.Element('volume')
            volume.text = raw.issue.volume
            el = ET.Element('journal_volume')
            el.append(volume)
            xml.find('./body/journal/journal_issue').append(el)

        return data


class XMLIssuePipe(plumber.Pipe):

    def precond(data):
        raw, __ = data
        if not raw.issue:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    @plumber.precondition(journal_issue_exists)
    def transform(self, data):
        raw, xml = data

        label_issue = raw.issue.number.replace('ahead', '') if raw.issue.number else ''

        label_suppl_issue = ' suppl %s' % raw.issue.supplement_number if raw.issue.supplement_number else ''

        if label_suppl_issue:
            label_issue += label_suppl_issue

        label_suppl_volume = ' suppl %s' % raw.issue.supplement_volume if raw.issue.supplement_volume else ''

        if label_suppl_volume:
            label_issue += label_suppl_volume

        label_issue = SUPPLBEG_REGEX.sub('', label_issue)
        label_issue = SUPPLEND_REGEX.sub('', label_issue)

        if label_issue.strip():
            el = ET.Element('issue')
            el.text = label_issue
            xml.find('./body/journal/journal_issue').append(el)

        return data


def original_language_or_none(raw):
    try:
        return raw.original_language()
    except (KeyError, IndexError, TypeError):
        return None


def iter_doi_and_lang(raw):
    """Pares ``(idioma, doi)`` para cada ``journal_article``.

    Usa ``doi_and_lang`` quando houver 1..N DOIs. Sem DOI, devolve um
    único par com o idioma original e ``doi=None`` (fallback de PID).
    """
    items = list(raw.doi_and_lang or [])
    if items:
        return items
    return [(original_language_or_none(raw), None)]


def zip_doi_data(xml, raw):
    nodes = xml.findall('./body/journal//journal_article/doi_data')
    return zip(nodes, iter_doi_and_lang(raw))


class XMLJournalArticlePipe(plumber.Pipe):

    @staticmethod
    def _create_journal_article(language=None):
        el = ET.Element('journal_article')
        if language:
            el.set('language', language)
        el.set('publication_type', 'full_text')
        return el

    def transform(self, data):
        raw, xml = data
        journal = xml.find('./body/journal')
        for lang, _doi in iter_doi_and_lang(raw):
            journal.append(self._create_journal_article(lang))
        return data


class XMLArticleTitlesPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data
        el = ET.Element('titles')
        for ja in xml.findall('.//journal_article'):
            ja.append(deepcopy(el))
        return data


def title_doi_lang(raw):
    items = {}

    items[raw.original_language()] = {
        "article_title": raw.original_title(),
        "doi": raw.doi,
        "original": True,
    }
    for lang, article_title in (raw.translated_titles() or {}).items():
        items[lang] = items.get(lang) or {}
        items[lang]["article_title"] = article_title

    for lang, doi in raw.doi_and_lang:
        items[lang] = items.get(lang) or {}
        items[lang]["doi"] = doi

    return items


def _correct_article_title_languages(raw):
    """
    Retorna o idioma original e os títulos com seus idiomas corrigidos.

    Se houver v12 para v40, confia nas etiquetas existentes. Caso contrário,
    usa o idioma detectado no texto de cada título.
    """
    original_lang = raw.original_language()
    raw_titles = {original_lang: raw.original_title()}
    raw_titles.update(raw.translated_titles() or {})
    titles = {
        lang: title.strip()
        for lang, title in raw_titles.items()
        if (title or '').strip()
    }

    if original_lang in titles:
        return {
            "original_language": original_lang,
            "titles": titles,
        }

    corrected_titles = {}
    for lang, title in titles.items():
        corrected_lang = _detect_title_language(title) or lang
        corrected_titles.setdefault(corrected_lang, title)

    return {
        "original_language": original_lang,
        "titles": corrected_titles,
    }


def _v12_languages(raw):
    """Idiomas dos títulos como registrados em v12, antes da correção."""
    titles = {raw.original_language(): raw.original_title()}
    titles.update(raw.translated_titles() or {})
    return [lang for lang, title in titles.items() if (title or '').strip()]


def _detect_title_language(title):
    try:
        return detect(title)
    except LangDetectException:
        return None


class XMLArticleTitlePipe(plumber.Pipe):
    """
    ``<title>`` no idioma do journal_article.

    ``<original_language_title>`` só nas versões traduzidas, com o título
    do idioma original (v40).

    Sem título no idioma do journal_article, usa o primeiro título disponível
    (ordem de v12) e registra um aviso, pois v40 e v12 estão inconsistentes.
    """

    def transform(self, data):
        raw, xml = data
        title_data = _correct_article_title_languages(raw)
        titles = title_data["titles"]
        original_lang = title_data["original_language"]
        original_title = titles.get(original_lang)

        for journal_article in xml.findall('.//journal_article'):
            article_lang = journal_article.get('language')
            titles_node = journal_article.find('./titles')

            title = titles.get(article_lang)
            if not title and titles:
                title = next(iter(titles.values()))
                logger.warning(
                    'Crossref %s: sem título em %s (v40: %s, v12: %s); '
                    'usando o primeiro título disponível',
                    raw.publisher_id, article_lang, original_lang,
                    ', '.join(_v12_languages(raw)),
                )

            title_el = ET.Element('title')
            title_el.text = title or '[NO TITLE AVAILABLE]'
            titles_node.append(title_el)

            if article_lang != original_lang:
                alt_el = ET.Element('original_language_title')
                alt_el.set('language', original_lang)
                alt_el.text = original_title
                titles_node.append(alt_el)

        return data


class XMLArticleContributorsPipe(plumber.Pipe):

    translate = {
        "ND": "author",
        "ed": "editor",
        "tr": "translator",
    }

    def precond(data):

        raw, xml = data

        if not raw.authors:
            raise plumber.UnmetPrecondition()

    @staticmethod
    def _create_institution(affiliation):
        institution_name = affiliation.get('institution')
        if not institution_name or not institution_name.strip():
            return None

        institution = ET.Element('institution')

        name = ET.Element('institution_name')
        name.text = institution_name
        institution.append(name)

        place_parts = [
            affiliation.get(field)
            for field in ('city', 'state', 'country')
            if affiliation.get(field) and affiliation.get(field).strip()
        ]
        if place_parts:
            place = ET.Element('institution_place')
            place.text = ', '.join(place_parts)
            institution.append(place)

        return institution

    def _article_credits(self, raw):
        pid_v2 = raw.publisher_id
        try:
            return load_article_credits(
                pid_v2, get_databroker().articlecreditmeta)
        except Exception as exc:
            logger.warning(
                'Failed to load CRediT roles for pid_v2 %s: %s',
                pid_v2, exc)
            return []

    @plumber.precondition(precond)
    def transform(self, data):
        """
        https://data.crossref.org/reports/help/schema_doc/4.4.2/index.html
          <xsd:enumeration value="author"/>
          <xsd:enumeration value="editor"/>
          <xsd:enumeration value="chair"/>
          <xsd:enumeration value="reviewer"/>
          <xsd:enumeration value="review-assistant"/>
          <xsd:enumeration value="stats-reviewer"/>
          <xsd:enumeration value="reviewer-external"/>
          <xsd:enumeration value="reader"/>
          <xsd:enumeration value="translator"/>
        http://data.crossref.org/reports/help/schema_doc/4.3.6/4.3.6.html
          <xsd:enumeration value="author"/>
          <xsd:enumeration value="editor"/>
          <xsd:enumeration value="chair"/>
          <xsd:enumeration value="translator"/>
        """
        raw, xml = data

        el = ET.Element('contributors')
        credits = self._article_credits(raw)

        for ndx, authors in enumerate(raw.authors):
            author = ET.Element('person_name')
            author.set('contributor_role',
                       self.translate.get(authors.get("role"), "author"))

            seq = 'first' if ndx == 0 else 'additional'
            author.set('sequence', seq)
            el.append(author)

            if 'given_names' in authors and authors['given_names']:
                firstname = ET.Element('given_name')
                firstname.text = authors['given_names']
                author.append(firstname)

            if 'surname' in authors and authors['surname']:
                lastname = ET.Element('surname')
                lastname.text = authors['surname']
                author.append(lastname)

                # For para garantir que os credit vao ser inseridos para o author correto.
                for role_type in credit_types_for_author(authors, credits):
                    role = ET.Element('role')
                    role.set('type', role_type)
                    role.set('vocab', 'credit')
                    author.append(role)

            author_index = [i.upper() for i in authors.get('xref', []) or []]

            if raw.affiliations:
                affiliations = ET.Element('affiliations')
                for aff in raw.affiliations:
                    affiliation_index = aff.get('index')
                    if not affiliation_index:
                        continue
                    if affiliation_index.upper() not in author_index:
                        continue

                    institution = self._create_institution(aff)
                    if institution is not None:
                        affiliations.append(institution)

                if len(affiliations):
                    author.append(affiliations)

            if 'orcid' in authors and authors['orcid']:
                orcid = ET.Element('ORCID')
                orcid.text = 'http://orcid.org/%s' % authors['orcid']
                author.append(orcid)

        for journal_article in xml.findall('./body/journal//journal_article'):
            new_el = deepcopy(el)
            journal_article.append(new_el)

        return data


class XMLArticleAbstractPipe(plumber.Pipe):

    def precond(data):

        raw, xml = data

        if not raw.original_abstract():
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        paragraph = ET.Element('{http://www.ncbi.nlm.nih.gov/JATS1}p')
        paragraph.text = raw.original_abstract()
        abstract = ET.Element('{http://www.ncbi.nlm.nih.gov/JATS1}abstract')
        abstract.set('{http://www.w3.org/XML/1998/namespace}lang', raw.original_language())
        abstract.append(paragraph)
        abstracts = {raw.original_language(): abstract}

        if raw.translated_abstracts():
            for language, body in raw.translated_abstracts().items():
                paragraph = ET.Element('{http://www.ncbi.nlm.nih.gov/JATS1}p')
                paragraph.text = body
                abstract = ET.Element('{http://www.ncbi.nlm.nih.gov/JATS1}abstract')
                abstract.set('{http://www.w3.org/XML/1998/namespace}lang', language)
                abstract.append(paragraph)
                abstracts[language] = abstract

        for journal_article in xml.findall('./body/journal//journal_article'):
            language = journal_article.get("language")

            journal_article.append(deepcopy(abstracts[language]))
            for lang, item in abstracts.items():
                if lang == language:
                    continue
                journal_article.append(deepcopy(item))
        return data


class XMLArticlePubDatePipe(plumber.Pipe):

    def _create_date(self, date, media_type):
        if date is not None:
            el = ET.Element('publication_date')
            el.set('media_type', media_type)
            # Month
            if date[5:7]:
                month = ET.Element('month')
                month.text = date[5:7]
                el.append(month)
            # Day
            if date[8:10]:
                day = ET.Element('day')
                day.text = date[8:10]
                el.append(day)
            # Year
            if date[0:4]:
                year = ET.Element('year')
                year.text = date[0:4]
                el.append(year)
            return el

    def precond(data):
        raw, __ = data
        if not raw.issue:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        if raw.issue.is_ahead_of_print:
            date = raw.document_publication_date
        else:
            date = raw.issue_publication_date

        pub_date = self._create_date(date, 'online')
        if pub_date is not None:
            for journal_article in xml.findall('./body/journal//journal_article'):
                journal_article.append(deepcopy(pub_date))
        return data


class XMLPagesPipe(plumber.Pipe):

    def precond(data):

        raw, xml = data

        if not raw.start_page:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        el = ET.Element('pages')

        if raw.start_page:
            firstpage = ET.Element('first_page')
            firstpage.text = raw.start_page
            el.append(firstpage)

        if raw.end_page:
            lastpage = ET.Element('last_page')
            lastpage.text = raw.end_page
            el.append(lastpage)

        if raw.elocation:
            otherpage = ET.Element('other_pages')
            otherpage.text = raw.end_page
            el.append(otherpage)

        for journal_article in xml.findall('./body/journal//journal_article'):
            journal_article.append(deepcopy(el))

        return data


class XMLElocationPipe(plumber.Pipe):
    """Pipeline que verifica a exisência do elocation-id (v14)
    e o adiciona no XML de formato crossref"""

    def precond(data):
        raw, _ = data

        if not raw.elocation:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        item_number = ET.Element("item_number")
        item_number.set("item_number_type", "article_number")
        item_number.text = raw.elocation

        publisher_items = xml.findall("./body/journal//journal_article//publisher_item")

        for publisher_item in publisher_items:
            publisher_item.insert(0, deepcopy(item_number))

        if not publisher_items:
            publisher_item = ET.Element("publisher_item")
            publisher_item.append(item_number)

            for journal_article in xml.findall("./body/journal//journal_article"):
                journal_article.append(deepcopy(publisher_item))

        return data

class XMLPIDPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        identifier = ET.Element('identifier')
        identifier.set('id_type',  'pii')
        identifier.text = raw.publisher_id

        el = ET.Element('publisher_item')
        el.append(identifier)

        for journal_article in xml.findall('./body/journal//journal_article'):
            journal_article.append(deepcopy(el))

        return data

class XMLPermissionsPipe(plumber.Pipe):
    """Adiciona as licenças de uso ao XML para deposito do Crossref"""

    def precond(data):
        raw, _ = data

        try:
            if not raw.permissions:
                raise plumber.UnmetPrecondition()
        except UnavailableMetadataException:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        program = ET.Element(
            "{http://www.crossref.org/AccessIndicators.xsd}program"
        )
        program.set("name", "AccessIndicators")

        free_to_read = ET.Element(
            "{http://www.crossref.org/AccessIndicators.xsd}free_to_read"
        )

        program.append(free_to_read)

        if raw.permissions.get("url"):
            for context in ["vor", "am", "tdm"]:
                license_ref = ET.Element(
                    "{http://www.crossref.org/AccessIndicators.xsd}license_ref"
                )
                license_ref.set("applies_to", context)
                license_ref.text = raw.permissions.get("url")
                program.append(license_ref)

        for journal_article in xml.findall("./body/journal//journal_article"):
                journal_article.append(deepcopy(program))

        return data


class XMLDOIDataPipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        el = ET.Element('doi_data')

        for journal_article in xml.findall('./body/journal//journal_article'):
            journal_article.append(deepcopy(el))

        return data


class XMLDOIPipe(plumber.Pipe):

    DOI_PREFIX = '10.1590'

    def _fallback_doi(self, raw):
        pid = raw.data.get('code')
        if not pid:
            return None
        return '{}/{}'.format(self.DOI_PREFIX, pid)

    @staticmethod
    def _append_doi(doi_data_elem, doi_value):
        doi = ET.Element('doi')
        doi.text = doi_value
        doi_data_elem.append(doi)

    def transform(self, data):
        raw, xml = data
        for doi_data_elem, (_lang, doi_value) in zip_doi_data(xml, raw):
            value = doi_value or self._fallback_doi(raw)
            if value:
                self._append_doi(doi_data_elem, value)
        return data


class XMLResourcePipe(plumber.Pipe):

    ARTICLE_URL = 'http://{}/scielo.php?script=sci_arttext&pid={}&tlng={}'

    def precond(data):
        raw, xml = data
        try:
            if not raw.scielo_domain or not raw.data.get('code'):
                raise plumber.UnmetPrecondition()
        except Exception:
            raise plumber.UnmetPrecondition()

    def _resource_url(self, raw, lang):
        pid = raw.data.get('code')
        if not raw.scielo_domain or not pid or not lang:
            return None
        return self.ARTICLE_URL.format(raw.scielo_domain, pid, lang)

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data
        for doi_data_elem, (lang, _doi) in zip_doi_data(xml, raw):
            url = self._resource_url(raw, lang)
            if url:
                resource = ET.Element('resource')
                resource.text = url
                doi_data_elem.append(resource)
        return data


class XMLCollectionPipe(plumber.Pipe):

    ARTICLE_PDF = 'http://{}/scielo.php?script=sci_pdf&pid={}&tlng={}'

    def create_collection_element(self, resource_value):
        resource = ET.Element('resource')
        resource.text = resource_value

        item = ET.Element('item')
        item.set('crawler', 'iParadigms')
        item.append(resource)

        collection = ET.Element('collection')
        collection.set('property', 'crawler-based')
        collection.append(item)
        return collection

    def transform(self, data):
        raw, xml = data

        for doi_data, doi_and_lang in zip(
                xml.findall('.//journal_article/doi_data'),
                raw.doi_and_lang):
            collection = self.create_collection_element(
                self.ARTICLE_PDF.format(
                    raw.scielo_domain, raw.publisher_id, doi_and_lang[0]
                )
            )
            doi_data.append(collection)

        return data


class XMLTextMiningPipe(plumber.Pipe):
    """Deposita a URL do PDF em ``collection property="text-mining"``.

    A URL é a mesma de ``XMLCollectionPipe``.
    """

    @staticmethod
    def _create_collection(url):
        resource = ET.Element('resource')
        resource.set('mime_type', 'application/pdf')
        resource.set('content_version', 'vor')
        resource.text = url

        item = ET.Element('item')
        item.append(resource)

        collection = ET.Element('collection')
        collection.set('property', 'text-mining')
        collection.append(item)
        return collection

    def transform(self, data):
        raw, xml = data
        for doi_data, doi_and_lang in zip(
                xml.findall('.//journal_article/doi_data'),
                raw.doi_and_lang):
            url = XMLCollectionPipe.ARTICLE_PDF.format(
                raw.scielo_domain, raw.publisher_id, doi_and_lang[0]
            )
            doi_data.append(self._create_collection(url))
        return data


class XMLArticleCitationsPipe(plumber.Pipe):

    def precond(data):

        raw, xml = data

        if not raw.citations:
            raise plumber.UnmetPrecondition()

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        citations = ET.Element('citation_list')

        cit = XMLCitation()
        for citation in raw.citations:
            citations.append(cit.deploy(citation)[1])

        for ja in xml.findall('.//journal_article'):
            ja.append(deepcopy(citations))

        return data


class XMLCitation(object):

    def __init__(self):
        self._ppl = plumber.Pipeline(self.SetupCitationPipe(),
                                     self.CitationIdPipe(),
                                     self.ISSNPipe(),
                                     self.JournalTitlePipe(),
                                     self.ThesisTitlePipe(),
                                     self.AuthorPipe(),
                                     self.VolumePipe(),
                                     self.IssuePipe(),
                                     self.StartPagePipe(),
                                     self.DatePipe(),
                                     self.ArticleTitlePipe(),
                                     self.ISBNPipe(),
                                     self.SeriesTitlePipe(),
                                     self.VolumeTitlePipe(),
                                     self.EditionPipe())

    class SetupCitationPipe(plumber.Pipe):

        def transform(self, data):

            xml = ET.Element('citation')

            return data, xml

    class CitationIdPipe(plumber.Pipe):
        def transform(self, data):
            raw, xml = data

            ref = xml.find('.')

            ref.set('key', 'ref{0}'.format(str(raw.index_number)))

            return data

    class ArticleTitlePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.article_title:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            articletitle = ET.Element('article_title')

            articletitle.text = raw.article_title

            xml.find('.').append(articletitle)

            return data

    class SeriesTitlePipe(plumber.Pipe):

        def precond(data):
            raw, xml = data

            if not raw.source or not raw.publication_type == 'book':
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            booktitle = ET.Element('series_title')

            booktitle.text = raw.source

            xml.find('.').append(booktitle)

            return data

    class VolumeTitlePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.chapter_title:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            chaptertitle = ET.Element('volume_title')

            chaptertitle.text = raw.chapter_title

            xml.find('.').append(chaptertitle)

            return data

    class EditionPipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.edition:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            edition = ET.Element('edition_number')

            edition.text = raw.edition

            xml.find('.').append(edition)

            return data

    class DatePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.publication_date:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            year = raw.publication_date[0:4]

            if len(year) > 0 and year.isdigit() and int(year) > 0:
                pdate = ET.Element("cYear")
                pdate.text = year
                xml.find(".").append(pdate)

            return data

    class ISSNPipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.issn:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            issn = ET.Element('issn')

            issn.text = raw.issn

            xml.find('.').append(issn)

            return data

    class ISBNPipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.isbn:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            isbn = ET.Element('isbn')

            isbn.text = raw.isbn

            xml.find('.').append(isbn)

            return data

    class StartPagePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.start_page:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            fpage = ET.Element('first_page')
            fpage.text = raw.start_page
            xml.find('.').append(fpage)

            return data

    class IssuePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.issue:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            issue = ET.Element('issue')
            issue.text = raw.issue
            xml.find('.').append(issue)

            return data

    class VolumePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.volume:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            volume = ET.Element('volume')
            volume.text = raw.volume
            xml.find('.').append(volume)

            return data

    class JournalTitlePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.source or not raw.publication_type == 'article':
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            journaltitle = ET.Element('journal_title')

            journaltitle.text = raw.source

            xml.find('.').append(journaltitle)

            return data

    class ThesisTitlePipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.thesis_title:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            source = ET.Element('series_title')

            source.text = raw.thesis_title

            xml.find('.').append(source)

            return data

    class AuthorPipe(plumber.Pipe):
        def precond(data):
            raw, xml = data

            if not raw.authors:
                raise plumber.UnmetPrecondition()

        @plumber.precondition(precond)
        def transform(self, data):
            raw, xml = data

            if raw.authors and len(raw.authors) > 0:
                persongroup = ET.Element('author')
                persongroup.text = ' '.join(
                    [
                        raw.authors[0].get('surname', ''),
                        raw.authors[0].get('given_names', '')
                    ]
                )
                xml.find('.').append(persongroup)

            return data

    def deploy(self, raw):

        transformed_data = self._ppl.run(raw, rewrap=True)

        return next(transformed_data)


class XMLClosePipe(plumber.Pipe):

    def transform(self, data):
        raw, xml = data

        data = ET.tostring(
            xml, encoding="utf-8", method="xml", xml_declaration=True)

        return data


class XMLProgramRelatedItemPipe(plumber.Pipe):
    RELATIONS_NAMESPACE = 'http://www.crossref.org/relations.xsd'

    # Relações derivadas do atributo `related-article-type` do
    # <related-article> (vocabulário SciELO/JATS, o mesmo da tabela do manual
    # de marcação). Cada valor mapeia para (elemento_crossref, relationship-type).
    #
    # Os valores "commentary" e "letter" se repetem na especificação SciELO e
    # são desambiguados pelo `document_type` do documento CORRENTE (valores de
    # choices.article_types do xylose, além de "reply" quando aplicável).
    # Somente combinações conhecidas/documentadas são emitidas; demais
    # combinações são ignoradas até haver casos reais.
    # Tipos ausentes deste dicionário não geram related_item.
    RELATED_ARTICLE_TYPE_RELATIONS = {
        'commentary-article': ('inter_work_relation', 'isCommentOn'),
        'reply': ('inter_work_relation', 'isReplyTo'),
        'reviewed-article': ('inter_work_relation', 'isReviewOf'),
        'peer-reviewed-material': ('inter_work_relation', 'isReviewOf'),
        'reviewer-report': ('inter_work_relation', 'hasReview'),
        'preprint': ('intra_work_relation', 'hasPreprint'),
        'commentary': {
            'article-commentary': ('inter_work_relation', 'isCommentOn'),
            'commentary-article': ('inter_work_relation', 'isCommentOn'),
            'research-article': ('inter_work_relation', 'hasComment'),
            'reply': ('inter_work_relation', 'isReplyTo'),
        },
        'letter': {
            'article-commentary': ('inter_work_relation', 'isCommentOn'),
            'commentary-article': ('inter_work_relation', 'isCommentOn'),
            'reply': ('inter_work_relation', 'isReplyTo'),
            'undefined': ('inter_work_relation', 'isReplyTo'),
        },
        'article': {
            'letter': ('inter_work_relation', 'isCommentOn'),
        },
        'book': {
            'book-review': ('inter_work_relation', 'isReviewOf'),
        },
        'article-commentary': ('inter_work_relation', 'isCommentOn'),
    }

    @classmethod
    def _resolve_relation(cls, related_article, current_document_type):
        """Resolve (elemento, relationship-type) do Crossref para um documento
        relacionado.

        Usa o `related-article-type` do documento relacionado como fonte
        primária e o `current_document_type` do documento corrente para desambiguar
        os valores que se repetem na especificação SciELO (ex.: "letter" e
        "commentary"). Combinações não mapeadas retornam ``None``.
        """
        related_article_type = related_article.get('related_article_type')
        if not related_article_type:
            return None

        relation = cls.RELATED_ARTICLE_TYPE_RELATIONS.get(related_article_type)
        if relation is None:
            return None

        if isinstance(relation, dict):
            return relation.get(current_document_type)

        return relation

    def transform(self, data):
        raw, xml = data
        data = self._transform_original(data)
        data = self._transform_related_articles(data)
        data = self._transform_translations(data)
        return data

    @classmethod
    def _create_program(cls):
        program_node = ET.Element('program')
        program_node.set('xmlns', cls.RELATIONS_NAMESPACE)
        return program_node

    @classmethod
    def _get_or_create_program(cls, journal_article_node):
        program_node = journal_article_node.find('program')
        if program_node is None:
            program_node = cls._create_program()
            journal_article_node.append(program_node)
        return program_node

    @staticmethod
    def _create_related_item(
            relation_element,
            relationship_type,
            identifier,
            identifier_type='doi',
            description=None):
        related_item_node = ET.Element('related_item')

        if description is not None:
            description_node = ET.Element('description')
            description_node.text = description
            related_item_node.append(description_node)

        relation_node = ET.Element(relation_element)
        relation_node.set('relationship-type', relationship_type)
        relation_node.set('identifier-type', identifier_type)
        relation_node.text = identifier
        related_item_node.append(relation_node)

        return related_item_node

    def _transform_original(self, data):
        raw, xml = data

        journal_article_node = xml.find('.//journal_article')

        original_language = raw.original_language()
        translated_titles = raw.translated_titles() or {}
        program_node = None
        for lang, doi in raw.doi_and_lang:
            if lang == original_language:
                continue

            program_node = self._get_or_create_program(journal_article_node)

            program_node.append(self._create_related_item(
                'intra_work_relation',
                'hasTranslation',
                doi,
                description=translated_titles.get(lang),
            ))

        return data

    def _transform_translations(self, data):
        raw, xml = data

        for journal_article_node in xml.findall('.//journal_article')[1:]:
            program_node = self._create_program()
            program_node.append(self._create_related_item(
                'intra_work_relation',
                'isTranslationOf',
                raw.doi,
                description=raw.original_title(),
            ))
            journal_article_node.append(program_node)

        return data

    def _transform_related_articles(self, data):
        raw, xml = data
        related_articles = getattr(raw, 'related_documents', None)

        if not related_articles:
            return data

        current_document_type = getattr(raw, 'document_type', None)

        journal_article_node = xml.find('.//journal_article')

        for related_article in related_articles:
            relation_data = self._resolve_relation(
                related_article, current_document_type)
            identifier = related_article.get('id')
            if not relation_data or not identifier:
                continue

            program_node = self._get_or_create_program(journal_article_node)
            program_node.append(self._create_related_item(
                relation_element=relation_data[0],
                relationship_type=relation_data[1],
                identifier=identifier,
                identifier_type=related_article.get('ext_link_type') or 'doi',
            ))

        return data


class XMLCrossmarkUpdatesPipe(plumber.Pipe):
    AI_NAMESPACE = 'http://www.crossref.org/AccessIndicators.xsd'
    FR_NAMESPACE = 'http://www.crossref.org/fundref.xsd'
    CT_NAMESPACE = 'http://www.crossref.org/clinicaltrials.xsd'

    UPDATE_TYPES = {
        'corrected-article': 'correction',
        'retracted-article': 'retraction',
        'partial-retraction': 'partial_retraction',
        'addended-article': 'addendum',
        'addendum': 'addendum',
        'expression-of-concern': 'expression_of_concern',
    }
    CORRECTION_TARGET_TYPES = {'article', 'review-article'}
    PROGRAM_ORDER = {
        FR_NAMESPACE: 0,
        AI_NAMESPACE: 1,
        CT_NAMESPACE: 2,
    }

    @classmethod
    def _resolve_update_type(cls, related_article, current_document_type):
        related_article_type = related_article.get('related_article_type')
        update_type = cls.UPDATE_TYPES.get(related_article_type)
        if update_type:
            return update_type

        if (
                current_document_type == 'correction'
                and related_article_type in cls.CORRECTION_TARGET_TYPES):
            return 'correction'

        return None

    @staticmethod
    def _get_related_article(identifier, collection):
        client = None
        try:
            client = make_client(
                articlemeta_thrift.ArticleMeta,
                ARTICLEMETA_THRIFT_HOST,
                ARTICLEMETA_THRIFT_PORT,
                timeout=ARTICLEMETA_THRIFT_TIMEOUT,
            )
            result = client.get_article(
                identifier,
                collection or '',
                False,
                '',
                False,
            )
            data = json.loads(result)
            if data.get('article'):
                return Article(data)
        except (OSError, ValueError, thriftpy2.thrift.TException):
            return None
        finally:
            if client is not None:
                client.close()
        return None

    def _collect_updates(self, raw):
        related_articles = getattr(raw, 'related_documents', None) or []
        current_document_type = getattr(raw, 'document_type', None)
        collection = getattr(raw, 'collection_acronym', None)
        updates = []

        for related_article in related_articles:
            update_type = self._resolve_update_type(
                related_article, current_document_type
            )
            identifier_type = str(related_article.get('ext_link_type')).lower()
            identifier = related_article.get('id')
            if not update_type or identifier_type != 'doi' or not identifier:
                continue

            article = self._get_related_article(identifier, collection)
            update_date = self._complete_update_date(
                article.publication_date if article else None
            )
            if update_date:
                updates.append((update_type, update_date, identifier))

        return updates

    @staticmethod
    def _complete_update_date(update_date):
        """
        Completa a data de atualização fornecida em formato AAAA, AAAA-MM ou AAAA-MM-DD.
        Retorna uma string no formato AAAA-01-01 se apenas o ano for fornecido,
        AAAA-MM-01 se ano e mês forem fornecidos, ou retorna o valor original se já estiver completo.
        Se nenhum valor for fornecido, retorna None.
        """
        if not update_date:
            return None

        parts = str(update_date).split('-')
        if len(parts) == 1:
            return '{}-01-01'.format(parts[0])
        if len(parts) == 2:
            return '{}-01'.format(update_date)
        return update_date

    @staticmethod
    def _get_or_create_custom_metadata(crossmark):
        custom_metadata = crossmark.find('custom_metadata')
        if custom_metadata is None:
            custom_metadata = ET.Element('custom_metadata')
            crossmark.append(custom_metadata)
        return custom_metadata

    @classmethod
    def append_custom_metadata_program(cls, crossmark, program):
        custom_metadata = cls._get_or_create_custom_metadata(crossmark)
        namespace = ET.QName(program).namespace
        program_order = cls.PROGRAM_ORDER[namespace]

        for index, child in enumerate(custom_metadata):
            child_namespace = ET.QName(child).namespace
            child_order = cls.PROGRAM_ORDER.get(child_namespace, -1)
            if child_order > program_order:
                custom_metadata.insert(index, program)
                break
        else:
            custom_metadata.append(program)

    @classmethod
    def _move_custom_metadata_programs(cls, journal_article, crossmark):
        """Move os programas de metadados não bibliográficos para o Crossmark.

        O schema exige que ``fr:program`` (FundRef), ``ai:program``
        (Access Indicators) e ``ct:program`` (Clinical Trials) fiquem dentro
        de ``crossmark/custom_metadata``, nessa ordem. Os pipes anteriores
        acrescentam esses programas como filhos de ``journal_article``.
        Esta função os retira de lá e os reinsere em ``custom_metadata``,
        preservando a ordem do schema.
        """
        for program in list(journal_article):
            namespace = ET.QName(program).namespace
            if namespace in cls.PROGRAM_ORDER:
                journal_article.remove(program)
                cls.append_custom_metadata_program(crossmark, program)

    @staticmethod
    def _create_crossmark(policy, domain, updates):
        crossmark = ET.Element('crossmark')

        crossmark_policy = ET.Element('crossmark_policy')
        crossmark_policy.text = policy
        crossmark.append(crossmark_policy)

        if domain:
            crossmark_domains = ET.Element('crossmark_domains')
            crossmark_domain = ET.Element('crossmark_domain')
            domain_element = ET.Element('domain')
            domain_element.text = domain
            crossmark_domain.append(domain_element)
            crossmark_domains.append(crossmark_domain)
            crossmark.append(crossmark_domains)

        if updates:
            updates_element = ET.Element('updates')
            for update_type, update_date, identifier in updates:
                update = ET.Element('update')
                update.set('type', update_type)
                update.set('date', update_date)
                update.text = identifier
                updates_element.append(update)
            crossmark.append(updates_element)

        return crossmark

    @staticmethod
    def _journal_issns(raw):
        journal = getattr(raw, 'journal', None)
        if not journal:
            return []

        issns = []
        for name in ('electronic_issn', 'print_issn', 'scielo_issn'):
            try:
                value = getattr(journal, name)
            except Exception:
                continue
            if value and value not in issns:
                issns.append(value)
        return issns

    def _get_policy_doi(self, raw):
        issns = self._journal_issns(raw)
        return get_databroker().get_crossmark_policy_doi(issns)

    def transform(self, data):
        raw, xml = data

        journal_article = xml.find('.//journal_article')
        if journal_article is None:
            return data

        policy = self._get_policy_doi(raw)
        if not policy:
            return data


        domain = getattr(raw, 'scielo_domain', None)
        updates = self._collect_updates(raw)

        crossmark = self._create_crossmark(policy, domain, updates)
        self._move_custom_metadata_programs(journal_article, crossmark)

        publisher_item = journal_article.find('publisher_item')
        if publisher_item is not None:
            publisher_item.addnext(crossmark)
        else:
            journal_article.append(crossmark)

        return data


class XMLFundingDataPipe(plumber.Pipe):
    def precond(data):
        raw, _ = data
        if not raw.award_ids and not raw.project_sponsor:
            raise plumber.UnmetPrecondition()

    @staticmethod
    def create_assertion(name, text):
        element = ET.Element("{http://www.crossref.org/fundref.xsd}assertion")
        element.set("name", name)
        element.text = text

        return element

    @staticmethod
    def create_fundgroup():
        foundgroup = ET.Element(
            "{http://www.crossref.org/fundref.xsd}assertion"
        )
        foundgroup.set("name", "fundgroup")
        return foundgroup

    def append_funding_data(self, program, sponsors=None, award_ids=None):
        if sponsors and award_ids:
            sponsors_name = [i.get("orgname") for i in sponsors if i.get("orgname")]
            for sponsor, contract in product(sponsors_name, award_ids):
                foundgroup = self.create_fundgroup()
                foundgroup.append(self.create_assertion(name="funder_name", text=sponsor))
                foundgroup.append(self.create_assertion(name="award_number", text=contract))
                program.append(foundgroup)
        elif sponsors:
            sponsors_name = [i.get("orgname") for i in sponsors if i.get("orgname")]
            for sponsor in sponsors_name:
                foundgroup = self.create_fundgroup()
                foundgroup.append(self.create_assertion(name="funder_name", text=sponsor))
                program.append(foundgroup)
        elif award_ids:
            for contract in award_ids:
                foundgroup = self.create_fundgroup()
                foundgroup.append(self.create_assertion(name="award_number", text=contract))
                program.append(foundgroup)

    @plumber.precondition(precond)
    def transform(self, data):
        raw, xml = data

        program = ET.Element(
            "{http://www.crossref.org/fundref.xsd}program"
        )
        program.set("name", "fundref")

        self.append_funding_data(
            program=program,
            sponsors=raw.project_sponsor,
            award_ids=raw.award_ids
        )

        publisher_item = xml.xpath(".//journal_article/publisher_item")[-1]
        crossmark = publisher_item.getparent().find("crossmark")

        if crossmark is not None:
            XMLCrossmarkUpdatesPipe.append_custom_metadata_program(
                crossmark, program)
        else:
            publisher_item.addnext(program)

        return data


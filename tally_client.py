"""Tally Prime Client.

Sends XML/TDL requests to Tally Prime over HTTP (port 9000) and parses XML responses.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

try:
    import requests
    _HAS_REQUESTS = True
except ImportError:
    import urllib.request
    import urllib.error
    _HAS_REQUESTS = False

from config import TALLY_URL


class TallyConnectionError(Exception):
    """Raised when Tally cannot be reached or XML server is disabled."""


def post_tally_xml(xml_content: str, timeout: float = 60.0) -> str:
    """Sends an XML payload to Tally Prime encoded in UTF-16-LE.
    
    Supports both `requests` and Python standard library `urllib.request`.
    """
    raw_data = xml_content.encode("utf-16-le")
    headers = {"Content-Type": "text/xml;charset=utf-16"}

    if _HAS_REQUESTS:
        try:
            response = requests.post(TALLY_URL, data=raw_data, headers=headers, timeout=timeout)
            raw = response.content
        except requests.exceptions.ConnectionError as err:
            raise TallyConnectionError(
                f"Cannot connect to Tally at {TALLY_URL}. Ensure Tally Prime is open and "
                f"XML Server is enabled (F1 > Settings > Connectivity > Both/Server on port 9000)."
            ) from err
        except requests.exceptions.Timeout as err:
            raise TallyConnectionError(f"Request to Tally timed out after {timeout}s.") from err
    else:
        # Fallback to standard library urllib.request
        req = urllib.request.Request(TALLY_URL, data=raw_data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
        except urllib.error.URLError as err:
            raise TallyConnectionError(
                f"Cannot connect to Tally at {TALLY_URL}. Ensure Tally Prime is open and "
                f"XML Server is enabled (F1 > Settings > Connectivity > Both/Server on port 9000)."
            ) from err
        except Exception as err:
            raise TallyConnectionError(f"Failed to communicate with Tally: {err}") from err

    # Decode UTF-16 response
    encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-16-le"
    text = raw.decode(encoding, errors="replace").lstrip("\ufeff")
    return text


def sanitize_xml(xml_text: str) -> str:
    """Removes invalid XML declarations and control characters from Tally response."""
    text = re.sub(r"^\s*<\?xml[^>]*\?>", "", xml_text)
    # Remove XML control references like &#4;
    text = re.sub(r"&#(\d+);", lambda m: "" if int(m.group(1)) < 32 and int(m.group(1)) not in (9, 10, 13) else m.group(), text)
    # Remove non-printable control characters
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    return text.strip()


def parse_rows(xml_text: str) -> List[Dict[str, str]]:
    """Parses <ROW> elements under <DATA> tag into a list of dicts."""
    cleaned = sanitize_xml(xml_text)
    if not cleaned:
        return []

    try:
        root = ET.fromstring(cleaned)
    except ET.ParseError:
        # Fallback wrapper if root tag is not self-contained
        root = ET.fromstring(f"<DATA>{cleaned}</DATA>")

    rows = []
    # If root is DATA, find all ROW; otherwise search deep for ROW
    row_elements = root.findall("ROW") if root.tag == "DATA" else root.findall(".//ROW")
    for row_el in row_elements:
        row_dict = {}
        for child in row_el:
            row_dict[child.tag.upper()] = (child.text or "").strip()
        rows.append(row_dict)
    return rows


def build_party_query_xml(primary_group: str, company: Optional[str] = None) -> str:
    """Generates TDL XML to fetch all Ledgers belonging to a Primary Group.
    
    Includes contact details: Address, Phone, Mobile, Email, Pincode, State, GSTIN, PAN.
    """
    company_tag = f"<SVCURRENTCOMPANY>{company}</SVCURRENTCOMPANY>" if company else ""

    xml = f"""<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export</TALLYREQUEST>
    <TYPE>Data</TYPE>
    <ID>PartyMasterExport</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
        {company_tag}
      </STATICVARIABLES>
      <TDL>
        <TDLMESSAGE>
          <REPORT NAME="PartyMasterExport">
            <FORMS>PartyForm</FORMS>
          </REPORT>
          <FORM NAME="PartyForm">
            <PARTS>PartyPart</PARTS>
            <XMLTAG>DATA</XMLTAG>
          </FORM>
          <PART NAME="PartyPart">
            <LINES>PartyLine</LINES>
            <REPEAT>PartyLine : PartyCollection</REPEAT>
            <SCROLLED>Vertical</SCROLLED>
          </PART>
          <LINE NAME="PartyLine">
            <FIELDS>fldName,fldParent,fldAddress,fldState,fldPincode,fldCountry,fldPhone,fldMobile,fldEmail,fldGstin,fldPan</FIELDS>
            <XMLTAG>ROW</XMLTAG>
          </LINE>
          <FIELD NAME="fldName"><SET>$Name</SET><XMLTAG>NAME</XMLTAG></FIELD>
          <FIELD NAME="fldParent"><SET>$Parent</SET><XMLTAG>PARENT</XMLTAG></FIELD>
          <FIELD NAME="fldAddress"><SET>$Address</SET><XMLTAG>ADDRESS</XMLTAG></FIELD>
          <FIELD NAME="fldState"><SET>$LedStateName</SET><XMLTAG>STATE</XMLTAG></FIELD>
          <FIELD NAME="fldPincode"><SET>$PINCode</SET><XMLTAG>PINCODE</XMLTAG></FIELD>
          <FIELD NAME="fldCountry"><SET>$CountryName</SET><XMLTAG>COUNTRY</XMLTAG></FIELD>
          <FIELD NAME="fldPhone"><SET>$LedgerPhone</SET><XMLTAG>PHONE</XMLTAG></FIELD>
          <FIELD NAME="fldMobile"><SET>$LedgerMobile</SET><XMLTAG>MOBILE</XMLTAG></FIELD>
          <FIELD NAME="fldEmail"><SET>$Email</SET><XMLTAG>EMAIL</XMLTAG></FIELD>
          <FIELD NAME="fldGstin"><SET>if $$IsEmpty:$$CollectionField:$GSTIN:Last:LedGSTRegDetails then $PartyGSTIN else $$CollectionField:$GSTIN:Last:LedGSTRegDetails</SET><XMLTAG>GSTIN</XMLTAG></FIELD>
          <FIELD NAME="fldPan"><SET>$IncomeTaxNumber</SET><XMLTAG>PAN</XMLTAG></FIELD>
          
          <COLLECTION NAME="PartyCollection">
            <TYPE>Ledger</TYPE>
            <FILTER>fltrPrimaryGroup</FILTER>
            <FETCH>LedGSTRegDetails,PartyGSTIN,IncomeTaxNumber,LedgerMobile,LedgerPhone,Email,PINCode,Address,LedStateName,CountryName</FETCH>
          </COLLECTION>
          <SYSTEM TYPE="Formulae" NAME="fltrPrimaryGroup">$$IsEqual:$_PrimaryGroup:"{primary_group}"</SYSTEM>
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""
    return xml


def get_active_companies() -> List[str]:
    """Returns names of all open/available companies in Tally."""
    xml = """<ENVELOPE>
  <HEADER><VERSION>1</VERSION><TALLYREQUEST>Export</TALLYREQUEST><TYPE>Data</TYPE><ID>CompanyList</ID></HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES><SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT></STATICVARIABLES>
      <TDL>
        <TDLMESSAGE>
          <REPORT NAME="CompanyList"><FORMS>CompForm</FORMS></REPORT>
          <FORM NAME="CompForm"><PARTS>CompPart</PARTS><XMLTAG>DATA</XMLTAG></FORM>
          <PART NAME="CompPart"><LINES>CompLine</LINES><REPEAT>CompLine : CompCol</REPEAT></PART>
          <LINE NAME="CompLine"><FIELDS>fldCompName</FIELDS><XMLTAG>ROW</XMLTAG></LINE>
          <FIELD NAME="fldCompName"><SET>$Name</SET><XMLTAG>NAME</XMLTAG></FIELD>
          <COLLECTION NAME="CompCol"><TYPE>Company</TYPE></COLLECTION>
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""
    resp = post_tally_xml(xml)
    rows = parse_rows(resp)
    return [r.get("NAME", "") for r in rows if r.get("NAME")]


def get_customers(company: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetches all Sundry Debtors (Customers) with address & phone."""
    xml = build_party_query_xml("Sundry Debtors", company=company)
    resp = post_tally_xml(xml)
    raw_rows = parse_rows(resp)
    
    customers = []
    for r in raw_rows:
        gstin = r.get("GSTIN", "").strip().upper()
        pan = r.get("PAN", "").strip().upper()
        # If PAN is empty but valid GSTIN exists, characters 3-12 are the PAN
        if not pan and len(gstin) == 15:
            pan = gstin[2:12]

        customers.append({
            "name": r.get("NAME", ""),
            "party_type": "Customer",
            "primary_group": "Sundry Debtors",
            "group": r.get("PARENT", ""),
            "address": r.get("ADDRESS", ""),
            "state": r.get("STATE", ""),
            "pincode": r.get("PINCODE", ""),
            "country": r.get("COUNTRY", ""),
            "phone": r.get("PHONE", ""),
            "mobile": r.get("MOBILE", ""),
            "email": r.get("EMAIL", ""),
            "gstin": gstin,
            "pan": pan,
        })
    return customers


def get_vendors(company: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetches all Sundry Creditors (Vendors) with address & phone."""
    xml = build_party_query_xml("Sundry Creditors", company=company)
    resp = post_tally_xml(xml)
    raw_rows = parse_rows(resp)
    
    vendors = []
    for r in raw_rows:
        gstin = r.get("GSTIN", "").strip().upper()
        pan = r.get("PAN", "").strip().upper()
        if not pan and len(gstin) == 15:
            pan = gstin[2:12]

        vendors.append({
            "name": r.get("NAME", ""),
            "party_type": "Vendor",
            "primary_group": "Sundry Creditors",
            "group": r.get("PARENT", ""),
            "address": r.get("ADDRESS", ""),
            "state": r.get("STATE", ""),
            "pincode": r.get("PINCODE", ""),
            "country": r.get("COUNTRY", ""),
            "phone": r.get("PHONE", ""),
            "mobile": r.get("MOBILE", ""),
            "email": r.get("EMAIL", ""),
            "gstin": gstin,
            "pan": pan,
        })
    return vendors


def query_tally(
    collection: str,
    fields: List[str],
    company: Optional[str] = None,
    filter_formula: Optional[str] = None,
) -> List[Dict[str, str]]:
    """Generic Tally Query.
    
    Queries ANY collection (Voucher, StockItem, Ledger, Group, Godown)
    and returns a list of dictionaries with the requested fields.
    """
    company_tag = f"<SVCURRENTCOMPANY>{company}</SVCURRENTCOMPANY>" if company else ""
    field_tags = "".join([f'<FIELD NAME="f_{f}"><SET>${f}</SET><XMLTAG>{f.upper()}</XMLTAG></FIELD>' for f in fields])
    field_names = ",".join([f"f_{f}" for f in fields])
    
    filter_decl = '<FILTER>customFilter</FILTER>' if filter_formula else ''
    formula_decl = f'<SYSTEM TYPE="Formulae" NAME="customFilter">{filter_formula}</SYSTEM>' if filter_formula else ''

    xml = f"""<ENVELOPE>
  <HEADER><VERSION>1</VERSION><TALLYREQUEST>Export</TALLYREQUEST><TYPE>Data</TYPE><ID>CustomReport</ID></HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES><SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>{company_tag}</STATICVARIABLES>
      <TDL>
        <TDLMESSAGE>
          <REPORT NAME="CustomReport"><FORMS>CForm</FORMS></REPORT>
          <FORM NAME="CForm"><PARTS>CPart</PARTS><XMLTAG>DATA</XMLTAG></FORM>
          <PART NAME="CPart"><LINES>CLine</LINES><REPEAT>CLine : CCollection</REPEAT><SCROLLED>Vertical</SCROLLED></PART>
          <LINE NAME="CLine"><FIELDS>{field_names}</FIELDS><XMLTAG>ROW</XMLTAG></LINE>
          {field_tags}
          <COLLECTION NAME="CCollection">
            <TYPE>{collection}</TYPE>
            {filter_decl}
            <FETCH>{",".join(fields)}</FETCH>
          </COLLECTION>
          {formula_decl}
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""

    resp = post_tally_xml(xml)
    raw_rows = parse_rows(resp)
    results = []
    for r in raw_rows:
        row_dict = {}
        for f in fields:
            row_dict[f] = r.get(f.upper(), "")
        results.append(row_dict)
    return results


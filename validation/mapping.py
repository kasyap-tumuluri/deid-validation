"""Machine-readable mirror of docs/SCHEMA_MAPPING.md (the frozen, committed mapping).

Source label class -> pipeline DIRECT type, or None for EXCLUDED. This module is the
single code-side source of truth; it must stay identical to the committed doc. No
scoring logic lives here.
"""
from __future__ import annotations

# ai4privacy/pii-masking-200k : 56 classes (17 mapped, 39 EXCLUDED=None)
AI4PRIVACY_MAP = {
    "FIRSTNAME": "NAME", "LASTNAME": "NAME", "MIDDLENAME": "NAME", "PREFIX": "NAME",
    "COMPANYNAME": "ORG",
    "CITY": "LOCATION", "COUNTY": "LOCATION", "STATE": "LOCATION",
    "BUILDINGNUMBER": "ADDRESS", "STREET": "ADDRESS", "SECONDARYADDRESS": "ADDRESS",
    "ZIPCODE": "ADDRESS",
    "DATE": "DATE", "DOB": "DATE",
    "PHONENUMBER": "PHONE",
    "EMAIL": "EMAIL",
    "SSN": "ID",
    # EXCLUDED (None):
    "AGE": None, "GENDER": None, "SEX": None, "EYECOLOR": None, "HEIGHT": None,
    "JOBAREA": None, "JOBTITLE": None, "JOBTYPE": None, "ACCOUNTNAME": None,
    "ACCOUNTNUMBER": None, "AMOUNT": None, "BIC": None, "IBAN": None,
    "CREDITCARDCVV": None, "CREDITCARDISSUER": None, "CREDITCARDNUMBER": None,
    "CURRENCY": None, "CURRENCYCODE": None, "CURRENCYNAME": None, "CURRENCYSYMBOL": None,
    "BITCOINADDRESS": None, "ETHEREUMADDRESS": None, "LITECOINADDRESS": None,
    "IP": None, "IPV4": None, "IPV6": None, "MAC": None, "USERAGENT": None, "URL": None,
    "USERNAME": None, "PASSWORD": None, "PIN": None, "PHONEIMEI": None,
    "MASKEDNUMBER": None, "NEARBYGPSCOORDINATE": None, "ORDINALDIRECTION": None,
    "VEHICLEVIN": None, "VEHICLEVRM": None, "TIME": None,
}

# nvidia/Nemotron-PII : 55 classes (21 mapped, 34 EXCLUDED=None)
NEMOTRON_MAP = {
    "first_name": "NAME", "last_name": "NAME",
    "company_name": "ORG",
    "city": "LOCATION", "county": "LOCATION", "state": "LOCATION", "country": "LOCATION",
    "street_address": "ADDRESS", "postcode": "ADDRESS",
    "date": "DATE", "date_of_birth": "DATE", "date_time": "DATE",
    "phone_number": "PHONE",
    "email": "EMAIL",
    "ssn": "ID", "national_id": "ID", "tax_id": "ID", "medical_record_number": "ID",
    "health_plan_beneficiary_number": "ID", "employee_id": "ID",
    "certificate_license_number": "ID",
    # EXCLUDED (None):
    "age": None, "gender": None, "sexuality": None, "race_ethnicity": None,
    "religious_belief": None, "political_view": None, "occupation": None,
    "education_level": None, "employment_status": None, "blood_type": None,
    "language": None, "biometric_identifier": None, "account_number": None,
    "bank_routing_number": None, "credit_debit_card": None, "cvv": None,
    "swift_bic": None, "pin": None, "password": None, "api_key": None,
    "http_cookie": None, "mac_address": None, "ipv4": None, "ipv6": None,
    "device_identifier": None, "coordinate": None, "url": None, "user_name": None,
    "customer_id": None, "unique_id": None, "vehicle_identifier": None,
    "license_plate": None, "fax_number": None, "time": None,
}

# Source classes tagged STATE, for the dual-report (with / without STATE in denominator).
STATE_CLASSES = {"STATE", "state"}

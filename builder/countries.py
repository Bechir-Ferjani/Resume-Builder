"""Country -> international dialling prefix lookup.

Each line: ISO2|Country name|aliases (comma separated, optional)|dial code
Matching is case-insensitive on ISO2, name or any alias.
"""

_TABLE = """
AF|Afghanistan||93
AL|Albania||355
DZ|Algeria|Algérie|213
AD|Andorra||376
AO|Angola||244
AR|Argentina||54
AM|Armenia||374
AU|Australia||61
AT|Austria|Österreich|43
AZ|Azerbaijan||994
BH|Bahrain||973
BD|Bangladesh||880
BY|Belarus||375
BE|Belgium|Belgique,België|32
BJ|Benin|Bénin|229
BO|Bolivia||591
BA|Bosnia and Herzegovina|Bosnia|387
BW|Botswana||267
BR|Brazil|Brasil|55
BG|Bulgaria||359
BF|Burkina Faso||226
BI|Burundi||257
KH|Cambodia||855
CM|Cameroon|Cameroun|237
CA|Canada||1
CV|Cape Verde|Cabo Verde|238
CF|Central African Republic||236
TD|Chad|Tchad|235
CL|Chile||56
CN|China||86
CO|Colombia||57
KM|Comoros||269
CG|Congo|Republic of the Congo|242
CD|DR Congo|Democratic Republic of the Congo,DRC|243
CR|Costa Rica||506
CI|Ivory Coast|Côte d'Ivoire,Cote d'Ivoire|225
HR|Croatia|Hrvatska|385
CU|Cuba||53
CY|Cyprus||357
CZ|Czechia|Czech Republic|420
DK|Denmark|Danmark|45
DJ|Djibouti||253
DO|Dominican Republic||1
EC|Ecuador||593
EG|Egypt|Égypte|20
SV|El Salvador||503
GQ|Equatorial Guinea||240
ER|Eritrea||291
EE|Estonia||372
SZ|Eswatini|Swaziland|268
ET|Ethiopia||251
FI|Finland|Suomi|358
FR|France||33
GA|Gabon||241
GM|Gambia||220
GE|Georgia||995
DE|Germany|Deutschland,Allemagne|49
GH|Ghana||233
GR|Greece|Hellas|30
GT|Guatemala||502
GN|Guinea|Guinée|224
GW|Guinea-Bissau||245
HT|Haiti|Haïti|509
HN|Honduras||504
HK|Hong Kong||852
HU|Hungary||36
IS|Iceland||354
IN|India||91
ID|Indonesia||62
IR|Iran||98
IQ|Iraq||964
IE|Ireland||353
IL|Israel||972
IT|Italy|Italia,Italie|39
JM|Jamaica||1
JP|Japan||81
JO|Jordan||962
KZ|Kazakhstan||7
KE|Kenya||254
KW|Kuwait||965
KG|Kyrgyzstan||996
LA|Laos||856
LV|Latvia||371
LB|Lebanon|Liban|961
LS|Lesotho||266
LR|Liberia||231
LY|Libya|Libye|218
LI|Liechtenstein||423
LT|Lithuania||370
LU|Luxembourg||352
MO|Macau|Macao|853
MG|Madagascar||261
MW|Malawi||265
MY|Malaysia||60
MV|Maldives||960
ML|Mali||223
MT|Malta||356
MR|Mauritania|Mauritanie|222
MU|Mauritius|Maurice|230
MX|Mexico|México|52
MD|Moldova||373
MC|Monaco||377
MN|Mongolia||976
ME|Montenegro||382
MA|Morocco|Maroc|212
MZ|Mozambique||258
MM|Myanmar|Burma|95
NA|Namibia||264
NP|Nepal||977
NL|Netherlands|Holland,Nederland,Pays-Bas|31
NZ|New Zealand||64
NI|Nicaragua||505
NE|Niger||227
NG|Nigeria||234
KP|North Korea||850
MK|North Macedonia|Macedonia|389
NO|Norway|Norge|47
OM|Oman||968
PK|Pakistan||92
PS|Palestine||970
PA|Panama||507
PG|Papua New Guinea||675
PY|Paraguay||595
PE|Peru|Perú|51
PH|Philippines||63
PL|Poland|Polska|48
PT|Portugal||351
PR|Puerto Rico||1
QA|Qatar||974
RO|Romania||40
RU|Russia|Russian Federation|7
RW|Rwanda||250
SM|San Marino||378
SA|Saudi Arabia|KSA|966
SN|Senegal|Sénégal|221
RS|Serbia||381
SC|Seychelles||248
SL|Sierra Leone||232
SG|Singapore||65
SK|Slovakia||421
SI|Slovenia||386
SO|Somalia||252
ZA|South Africa||27
KR|South Korea|Korea|82
SS|South Sudan||211
ES|Spain|España,Espagne|34
LK|Sri Lanka||94
SD|Sudan||249
SE|Sweden|Sverige|46
CH|Switzerland|Schweiz,Suisse,Svizzera|41
SY|Syria||963
TW|Taiwan||886
TJ|Tajikistan||992
TZ|Tanzania||255
TH|Thailand||66
TG|Togo||228
TT|Trinidad and Tobago||1
TN|Tunisia|Tunisie|216
TR|Turkey|Türkiye,Turkiye|90
TM|Turkmenistan||993
UG|Uganda||256
UA|Ukraine||380
AE|United Arab Emirates|UAE,Emirates|971
GB|United Kingdom|UK,Great Britain,England,Scotland,Wales,Northern Ireland,Britain|44
US|United States|USA,United States of America,America|1
UY|Uruguay||598
UZ|Uzbekistan||998
VA|Vatican City|Vatican,Holy See|39
VE|Venezuela||58
VN|Vietnam|Viet Nam|84
YE|Yemen||967
ZM|Zambia||260
ZW|Zimbabwe||263
"""

# Countries whose national numbers keep their leading 0 after the prefix.
KEEP_LEADING_ZERO = {"IT", "SM", "VA"}

_INDEX: dict[str, tuple[str, str, str]] = {}
for _line in _TABLE.strip().splitlines():
    _iso, _name, _aliases, _code = _line.split("|")
    _entry = (_iso, _name, _code)
    for _key in [_iso, _name, *[a for a in _aliases.split(",") if a]]:
        _INDEX[_key.strip().lower()] = _entry


def lookup(country: str):
    """Return (iso2, name, dial_code) or None."""
    if not country:
        return None
    return _INDEX.get(country.strip().lower())


def format_phone(phone: str, country: str = "", prefix_override: str = ""):
    """Return (international_phone, note). international_phone is '' if unknown."""
    raw = (phone or "").strip()
    if not raw:
        return "", "no phone"
    compact = "".join(ch for ch in raw if ch.isdigit() or ch == "+")
    if compact.startswith("00"):
        compact = "+" + compact[2:]
    if compact.startswith("+"):
        return raw if raw.startswith("+") else "+" + raw.lstrip("0 "), "already international"

    code, iso, source = "", "", ""
    if prefix_override:
        code = prefix_override.strip().lstrip("+")
        source = "contact.phone_prefix"
    else:
        hit = lookup(country)
        if hit:
            iso, name, code = hit
            source = f"country '{name}'"
    if not code:
        return "", f"cannot derive prefix: unknown country '{country}' (set contact.phone_prefix)"

    national = raw.strip()
    if national.startswith("0") and iso not in KEEP_LEADING_ZERO:
        national = national[1:].lstrip()
    return f"+{code} {national}", f"prefix +{code} from {source}"

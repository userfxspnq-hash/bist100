"""THY ve Pegasus'un aylık yolcu trafiğini, şirketlerin kendi yatırımcı sitelerindeki Excel dosyalarından okur.

Sonuç: {"THYAO": {"2026-11": [AKK (milyon koltuk-km), doluluk (0-1), yolcu (milyon)]}, "PGSUS": {...}}
"""
import io
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from urllib.parse import urljoin

THY = "https://investor.turkishairlines.com/en/financial-and-operational/traffic-results"
PEGASUS = "https://www.pegasusinvestorrelations.com/en/operational-information/traffic-data"
AYLAR = ["January", "February", "March", "April", "May", "June", "July", "August",
         "September", "October", "November", "December"]
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
BAG = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def al(url):
    istek = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=60) as yanit:
        return yanit.read()


def excel_oku(icerik):
    """{sayfa adı: {satır no: {sütun harfi: değer}}} döndürür."""
    z = zipfile.ZipFile(io.BytesIO(icerik))
    metinler = []
    if "xl/sharedStrings.xml" in z.namelist():
        metinler = ["".join(t.text or "" for t in si.iter(NS + "t"))
                    for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    yollar = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    sayfalar = {}
    for s in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
        hedef = yollar[s.get(BAG)].lstrip("/")
        satirlar = {}
        for h in ET.fromstring(z.read(hedef if hedef.startswith("xl/") else "xl/" + hedef)).iter(NS + "c"):
            v = h.find(NS + "v")
            if v is None or v.text is None:
                continue
            harf, no = re.fullmatch(r"([A-Z]+)(\d+)", h.get("r")).groups()
            if h.get("t") == "s":
                deger = metinler[int(v.text)].strip()
            else:
                try:
                    deger = float(v.text)
                except ValueError:
                    deger = v.text
            satirlar.setdefault(int(no), {})[harf] = deger
        sayfalar[s.get("name").strip()] = satirlar
    return sayfalar


def satir_bul(satirlar, baslangic):
    """Toplam bloğu en üstte olduğu için adı uyan ilk satır alınır."""
    for no in sorted(satirlar):
        if str(satirlar[no].get("B", "")).startswith(baslangic):
            return satirlar[no]
    raise RuntimeError(f"Trafik dosyasında '{baslangic}' satırı yok")


def kayit(akk, doluluk, yolcu):
    """Boş, sıfır ya da anlamsız ayları eler."""
    if not all(isinstance(x, float) for x in (akk, doluluk, yolcu)) or akk <= 0 or not 0 < doluluk <= 1:
        return None
    return [round(akk, 1), round(doluluk, 5), round(yolcu, 4)]


def thy():
    baglantilar = re.findall(r'href="([^"]+\.xlsx)"', al(THY).decode("utf-8", "replace"))
    sonuc = {}
    # Yeni dosyada geçen yılın aralık ayı boş kalabiliyor, onu bir önceki dosya tamamlar.
    sayfalar = [sayfa for b in baglantilar[1::-1] for sayfa in excel_oku(al(urljoin(THY, b))).items()]
    for ad, s in sayfalar:
        if not re.fullmatch(r"20\d\d", ad):
            continue
        akk, doluluk, yolcu = (satir_bul(s, b) for b in
                               ("Available Seat Km", "Passenger Load Factor", "Passengers Carried"))
        for i, sutun in enumerate("CDEFGHIJKLMN", 1):
            if isinstance(akk.get(sutun), float) and isinstance(yolcu.get(sutun), float):
                k = kayit(akk[sutun] / 1e3, doluluk.get(sutun), yolcu[sutun] / 1e6)
                if k:
                    sonuc[f"{ad}-{i:02d}"] = k
    return sonuc


def pegasus():
    baglantilar = re.findall(r'href="([^"]*excel[^"]*)"', al(PEGASUS).decode("utf-8", "replace"), re.I)
    s = excel_oku(al(urljoin(PEGASUS, baglantilar[0])))["TRAFFIC"]
    akk, doluluk, yolcu = (satir_bul(s, b) for b in ("ASK", "Load Factor", "Pax"))
    sonuc = {}
    for sutun, ay in s[3].items():
        if ay in AYLAR and sutun in s[2]:
            k = kayit(akk.get(sutun), doluluk.get(sutun), yolcu.get(sutun))
            if k:
                sonuc[f"{int(float(s[2][sutun]))}-{AYLAR.index(ay) + 1:02d}"] = k
    return sonuc


def son12(aylar, donem):
    """Bilanço dönemiyle biten 12 ayın AKK (milyon), ÜYK (milyon) ve yolcu (milyon) toplamı."""
    yil, ay = donem
    toplam = [0, 0, 0]
    for _ in range(12):
        k = (aylar or {}).get(f"{yil}-{ay:02d}")
        if not k:
            return None
        toplam = [toplam[0] + k[0], toplam[1] + k[0] * k[1], toplam[2] + k[2]]
        yil, ay = (yil - 1, 12) if ay == 1 else (yil, ay - 1)
    return toplam

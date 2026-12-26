"""BIST 100 günlük değerleme tablosu.

Endeks listesi ve fiyatlar TradingView'dan, sektörler ve bilançolar İş Yatırım'dan alınır.
Oranlar burada hesaplanır, sonuç index.html ve bist100.csv dosyalarına yazılır.
"""
import csv
import html
import json
import logging
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

KLASOR = Path(__file__).resolve().parent
VERI = KLASOR / "veri"
TR = timezone(timedelta(hours=3))
ISY = "https://www.isyatirim.com.tr"
MALI_TABLO = ISY + "/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo"
SEKTOR_SAYFASI = ISY + "/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx"

# İş Yatırım'ın dar sektörleri, sektör medyanı anlamlı olsun diye daha geniş gruplarda toplanır.
# Burada olmayan bir sektör kendi adıyla görünür.
GRUPLAR = {
    "Bankacılık": "Bankacılık",
    "Sigorta": "Sigorta",
    "Aracı Kurumlar": "Aracı Kurum ve Finansman",
    "Faktoring": "Aracı Kurum ve Finansman",
    "Finansal Kiralama": "Aracı Kurum ve Finansman",
    "Holdingler": "Holding",
    "GYO": "Gayrimenkul (GYO)",
    "Cam": "Cam ve Çimento",
    "Çimento": "Cam ve Çimento",
    "Dayanıklı Tüketim": "Dayanıklı Tüketim",
    "Demir-Çelik Döküm": "Demir-Çelik",
    "Demir-Çelik Temel": "Demir-Çelik",
    "Elektrik - Doğalgaz Dağıtım": "Enerji",
    "Elektrik Üretim": "Enerji",
    "Elektrik Enerji Ürt.Teçh/Tesis Kurulum": "Enerji Ekipmanları",
    "Endüstriyel Tekstil": "Tekstil ve Elyaf",
    "Tekstil Entegre": "Tekstil ve Elyaf",
    "Gıda": "Gıda ve İçecek",
    "Meşrubat / İçecek": "Gıda ve İçecek",
    "Havayolları ve Hizm.": "Ulaştırma ve Havacılık",
    "Ulaştırma-Lojistik": "Ulaştırma ve Havacılık",
    "İletişim": "Telekom",
    "İnşaat- Taahhüt": "İnşaat ve Taahhüt",
    "Otomotiv": "Otomotiv",
    "Otomotiv Parçası": "Otomotiv",
    "Perakande - Ticaret": "Perakende",
    "Petrol": "Petrol ve Petrokimya",
    "Sağlık ve İlaç": "Sağlık ve İlaç",
    "Tarım Kimyasalları": "Gübre ve Tarım Kimyasalları",
}
FINANS_SEKTORLERI = {"Bankacılık", "Sigorta"}

log = logging.getLogger("bist100")


def indir(url, veri=None):
    """Üç denemeyle indirir."""
    for deneme in range(3):
        try:
            istek = urllib.request.Request(
                url,
                data=json.dumps(veri).encode() if veri is not None else None,
                # İş Yatırım, GET isteğinde Content-Type görünce hata sayfası döndürüyor.
                headers={"Content-Type": "application/json"} if veri is not None else {},
            )
            with urllib.request.urlopen(istek, timeout=40) as yanit:
                return yanit.read().decode("utf-8")
        except OSError:
            if deneme == 2:
                raise
            time.sleep(2 * (deneme + 1))


def yaz(yol, metin, kodlama="utf-8"):
    """Yarım dosya bırakmamak için önce geçici dosyaya yazar."""
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text(metin, encoding=kodlama, newline="")
    os.replace(gecici, yol)


def piyasa_verisi():
    sutunlar = ["name", "close", "change", "market_cap_basic", "dividends_yield_current",
                "time", "price_earnings_ttm", "price_book_fq", "description"]
    yanit = json.loads(indir("https://scanner.tradingview.com/turkey/scan", {
        "symbols": {"symbolset": ["SYML:BIST;XU100"]}, "columns": sutunlar, "range": [0, 200]}))
    hisseler = [dict(zip(sutunlar, satir["d"])) for satir in yanit["data"]]
    if not 90 <= len(hisseler) <= 110:
        raise RuntimeError(f"BIST 100 listesi beklenmedik uzunlukta: {len(hisseler)}")
    return hisseler


def sektorler():
    kalip = r'hisse=(\w+)">\w+</a></td><td>([^<]+)</td><td>([^<]+)</td><td class="text-right">'
    bulunan = {kod: [html.unescape(ad).strip(), html.unescape(sektor).strip()]
               for kod, ad, sektor in re.findall(kalip, indir(SEKTOR_SAYFASI))}
    if len(bulunan) < 300:
        raise RuntimeError(f"Sektör listesi okunamadı ({len(bulunan)} satır)")
    return bulunan


def tablo_cek(kod, grup, donemler):
    """Dört dönemin her biri için {kalem kodu: değer} döndürür. Dönem = (yıl, ay).

    Servis dörtten az dönem istenince boş yanıt veriyor.
    """
    sorgu = "&".join(f"year{i}={y}&period{i}={a}" for i, (y, a) in enumerate(donemler, 1))
    yanit = json.loads(indir(f"{MALI_TABLO}?companyCode={kod}&exchange=TRY&financialGroup={grup}&{sorgu}"))
    sonuc = [{} for _ in donemler]
    kar_toplam = False
    for satir in yanit.get("value") or []:
        kalem, ad = satir["itemCode"], satir["itemDescTr"] or ""
        # Banka ve sigorta tablolarında azınlık payının kodu değişir, adı değişmez.
        if kalem.startswith("2") and "Azınlık Pay" in ad:
            kalem = "AZINLIK"
        elif kalem == "3Z" and "Ana Ortaklık" not in ad:
            kar_toplam = True
        elif kalem.startswith("3Z") and "Azınlık" in ad:
            kalem = "AZINLIK_KAR"
        for i in range(len(donemler)):
            deger = satir.get(f"value{i + 1}")
            if deger not in (None, ""):
                sonuc[i][kalem] = float(deger)
    if kar_toplam:  # Bankalarda 3Z azınlık payını da içerir, ana ortaklık kârına çevrilir.
        for tablo in sonuc:
            if "3Z" in tablo:
                tablo["3Z"] -= tablo.get("AZINLIK_KAR", 0)
    return sonuc


def ceyrekler(bugun, adet):
    yil, ay = bugun.year, (bugun.month + 2) // 3 * 3
    liste = []
    for _ in range(adet):
        liste.append((yil, ay))
        yil, ay = (yil - 1, 12) if ay == 3 else (yil, ay - 3)
    return liste


def bilanco(kod, finans, bugun, eski):
    """Son bilançoyu ve son 12 ay hesabı için gereken geçmiş dönemleri getirir."""
    adaylar = ceyrekler(bugun, 8)
    for grup in (("UFRS_K", "UFRS", "XI_29") if finans else ("XI_29", "UFRS_K", "UFRS")):
        for parca in (adaylar[:4], adaylar[4:]):
            for (yil, ay), tablo in zip(parca, tablo_cek(kod, grup, parca)):
                if not tablo.get("2O") or tablo.get("3Z") is None:
                    continue
                if (eski and eski["grup"] == grup and eski["donem"] == [yil, ay]
                        and eski["son"] == tablo):
                    return eski
                kayit = {"grup": grup, "donem": [yil, ay], "son": tablo, "yillik": None, "gecen": None}
                if ay != 12:
                    onceki = [(yil - 1, 12), (yil - 1, ay), (yil - 2, 12), (yil - 2, ay)]
                    kayit["yillik"], kayit["gecen"] = tablo_cek(kod, grup, onceki)[:2]
                return kayit
    raise RuntimeError("bilanço bulunamadı")


def son12(b, kalem):
    """Son 12 ay = bu yılın birikimlisi + geçen yılın tamamı - geçen yılın aynı dönemi."""
    son = b["son"].get(kalem)
    if b["donem"][1] == 12 or son is None:
        return son
    yillik, gecen = b["yillik"].get(kalem), b["gecen"].get(kalem)
    if yillik is None or gecen is None:
        return None
    return son + yillik - gecen


def bol(pay, payda):
    return pay / payda if pay is not None and payda and payda > 0 else None


def hesapla(p, ad, sektor, b):
    pd_, s = p["market_cap_basic"], b["son"]
    kar = son12(b, "3Z")
    ozkaynak = s["2O"]
    sanayi = b["grup"] == "XI_29"
    if not sanayi:
        ozkaynak -= s.get("AZINLIK", 0)

    ciro = favok = net_borc = fd = None
    if sanayi:
        ciro = son12(b, "3C")
        brut, finans_brut = son12(b, "3D"), son12(b, "3CAF") or 0
        # Bünyesinde banka ya da finans şirketi olanlarda borç, işin hammaddesidir:
        # FD/FAVÖK ve net borç yanıltıcı olacağı için boş bırakılır.
        if brut is not None and abs(finans_brut) <= 0.1 * abs(brut):
            parcalar = [son12(b, k) for k in ("3D", "3DA", "3DB", "3DC", "4B")]
            if None not in parcalar:
                favok = sum(parcalar)
            net_borc = s.get("2AA", 0) + s.get("2BA", 0) - s.get("1AA", 0) - s.get("1AB", 0)
            fd = pd_ + net_borc

    return {
        "kod": p["name"], "ad": ad, "sektor": GRUPLAR.get(sektor, sektor),
        "fiyat": p["close"], "degisim": p["change"], "pd": pd_,
        "fk": bol(pd_, kar), "pddd": bol(pd_, ozkaynak),
        "fdfavok": bol(fd, favok), "pdsatis": bol(pd_, ciro),
        "roe": kar / ozkaynak * 100 if kar is not None and ozkaynak > 0 else None,
        "nbfavok": bol(net_borc, favok),
        "temettu": p["dividends_yield_current"],
        "netkar": kar, "ozkaynak": ozkaynak,
        "donem": "{}/{:02d}".format(*b["donem"]),
        "tvfk": p["price_earnings_ttm"], "tvpddd": p["price_book_fq"],
    }


SUTUNLAR = [
    ("sektor", "Sektör"), ("kod", "Kod"), ("ad", "Şirket"), ("fiyat", "Fiyat (TL)"),
    ("degisim", "Günlük değişim (%)"), ("pd", "Piyasa değeri (TL)"), ("fk", "F/K"),
    ("pddd", "PD/DD"), ("fdfavok", "FD/FAVÖK"), ("pdsatis", "PD/Satış"),
    ("roe", "Özkaynak kârlılığı (%)"), ("nbfavok", "Net borç/FAVÖK"),
    ("temettu", "Temettü verimi (%)"), ("netkar", "Son 12 ay net kâr (TL)"),
    ("ozkaynak", "Özkaynak (TL)"), ("donem", "Bilanço dönemi"),
]


def csv_yaz(yol, satirlar):
    """Türkçe Excel'in çift tıklamayla doğru açtığı biçim: noktalı virgül ve ondalık virgül."""
    def bicim(d):
        if d is None:
            return ""
        return f"{d:.2f}".replace(".", ",") if isinstance(d, (int, float)) else d

    gecici = yol.with_name(yol.name + ".tmp")
    with gecici.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([baslik for _, baslik in SUTUNLAR])
        w.writerows([bicim(s[anahtar]) for anahtar, _ in SUTUNLAR] for s in satirlar)
    os.replace(gecici, yol)


def gecmise_ekle(tarih, satirlar):
    """Her işlem günü için bir satır seti saklar. Aynı gün tekrar çalışırsa üzerine yazar."""
    yol = VERI / "gecmis.csv"
    eski = []
    if yol.exists():
        with yol.open(encoding="utf-8", newline="") as f:
            eski = [r for r in csv.reader(f) if r and r[0] not in ("tarih", tarih)]
    yeni = [[tarih, s["kod"], s["fiyat"], s["fk"], s["pddd"], s["fdfavok"]] for s in satirlar]
    with yol.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([["tarih", "kod", "fiyat", "fk", "pddd", "fdfavok"], *eski, *yeni])


def json_oku(yol):
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else {}


def calistir():
    simdi = datetime.now(TR)
    hisseler = piyasa_verisi()

    sektor_yolu, bilanco_yolu = VERI / "sektorler.json", VERI / "bilancolar.json"
    try:
        sektor = sektorler()
        yaz(sektor_yolu, json.dumps(sektor, ensure_ascii=False))
    except (OSError, RuntimeError) as hata:
        sektor = json_oku(sektor_yolu)
        if not sektor:
            raise
        log.warning("Sektörler alınamadı, kayıtlı liste kullanıldı: %s", hata)

    onbellek = json_oku(bilanco_yolu)
    eksik, eski_kalan = [], []

    def getir(p):
        kod = p["name"]
        finans = sektor.get(kod, ["", ""])[1] in FINANS_SEKTORLERI
        try:
            return kod, bilanco(kod, finans, simdi, onbellek.get(kod))
        except (OSError, RuntimeError, ValueError) as hata:
            log.warning("%s bilançosu alınamadı: %s", kod, hata)
            (eski_kalan if kod in onbellek else eksik).append(kod)
            return kod, onbellek.get(kod)

    with ThreadPoolExecutor(6) as havuz:
        bilancolar = {k: b for k, b in havuz.map(getir, hisseler) if b}
    if len(bilancolar) < 0.8 * len(hisseler):
        raise RuntimeError(f"Yalnızca {len(bilancolar)} bilanço alınabildi, site değiştirilmedi")
    onbellek.update(bilancolar)
    yaz(bilanco_yolu, json.dumps(onbellek, ensure_ascii=False))

    satirlar = []
    for p in hisseler:
        if p["name"] in bilancolar:
            ad, sek = sektor.get(p["name"], [p["description"], "Diğer"])
            satirlar.append(hesapla(p, ad, sek, bilancolar[p["name"]]))
    satirlar.sort(key=lambda s: (s["sektor"], -s["pd"]))

    kari_olan = [s for s in satirlar if s["netkar"] is not None]
    if len(kari_olan) < 0.8 * len(hisseler):
        raise RuntimeError(f"Son 12 ay kârı yalnızca {len(kari_olan)} hissede hesaplandı, site değiştirilmedi")

    tarih = datetime.fromtimestamp(max(p["time"] for p in hisseler), TR).strftime("%Y-%m-%d")
    paket = {"tarih": tarih, "guncelleme": simdi.strftime("%d.%m.%Y %H:%M"),
             "eksik": sorted(eksik), "eski": sorted(eski_kalan), "satirlar": satirlar}
    sablon = (KLASOR / "sablon.html").read_text(encoding="utf-8")
    gomulu = json.dumps(paket, ensure_ascii=False).replace("<", "\\u003c")
    yaz(KLASOR / "index.html", sablon.replace("/*VERI*/null", gomulu))
    try:
        csv_yaz(KLASOR / "bist100.csv", satirlar)
        gecmise_ekle(tarih, satirlar)
    except PermissionError as hata:
        log.warning("CSV yazılamadı, dosya Excel'de açık olabilir: %s", hata)

    fkler = [s["fk"] for s in satirlar if s["fk"]]
    log.info("Tamam: %s, %d hisse, medyan F/K %.1f, eksik: %s, eski bilanço: %s",
             tarih, len(satirlar), median(fkler), eksik or "yok", eski_kalan or "yok")


if __name__ == "__main__":
    VERI.mkdir(exist_ok=True)
    cikislar = [logging.FileHandler(VERI / "gunluk.log", encoding="utf-8")]
    if sys.stdout:  # pythonw ile çalışırken konsol yoktur
        cikislar.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=cikislar)
    try:
        calistir()
    except Exception:
        log.exception("Güncelleme başarısız, site son haliyle bırakıldı")
        sys.exit(1)

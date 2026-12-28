"""Son 7 günün KAP bildirimlerini şirketlere göre gruplar. Yalnız başlık ve bağlantı alınır, metin kopyalanmaz."""
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

SORGU = "https://www.kap.org.tr/tr/api/disclosure/members/byCriteria"
SINIR = 2000  # Servis tek sorguda en çok bu kadar satır döndürüyor.
SINIFLAR = ("ODA", "FR", "DG")  # Devre kesici ve benzeri borsa sistem duyuruları (DKB) alınmaz.
RUTIN = ("Piyasa Yapıcılığı", "Varant", "Pay Dışında Sermaye Piyasası Aracı", "Borçlanma Araç", "İhraç Belgesi",
         "Şirket Genel Bilgi Formu", "Kurumsal Yönetim Bilgi Formu", "VİOP", "BISTECH", "Devre Kesici",
         "Tipe Dönüşüm")


def cek(gun, sinif):
    tarih = gun.strftime("%Y-%m-%d")
    govde = {"fromDate": tarih, "toDate": tarih, "mkkMemberOidList": [], "disclosureClass": sinif,
             "subjectList": [], "bdkMemberOidList": [], "inactiveMkkMemberOidList": [], "fromSrc": False,
             "srcCategory": "", "disclosureIndexList": []}
    istek = urllib.request.Request(SORGU, data=json.dumps(govde).encode(),
                                   headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=40) as yanit:
        satirlar = json.loads(yanit.read())
    if len(satirlar) >= SINIR:
        raise RuntimeError(f"{tarih} {sinif} listesi eksik geldi")
    return satirlar


def kodlar(metin):
    return set(re.findall(r"[A-Z0-9]+", metin or ""))


def son_hafta(simdi, hisseler):
    """{"THYAO": [{"t": "2026-12-25 18:15", "k": konu, "o": özet, "n": bildirim no, "r": rutin mi, "g": gönderen}]}"""
    gunler = [simdi - timedelta(days=i) for i in range(8)]
    with ThreadPoolExecutor(4) as havuz:
        parcalar = list(havuz.map(lambda a: cek(*a), [(g, s) for g in gunler for s in SINIFLAR]))
    en_eski = simdi.replace(tzinfo=None) - timedelta(days=7)
    sonuc, gorulen = {kod: [] for kod in hisseler}, set()
    for b in (b for parca in parcalar for b in parca):
        zaman = datetime.strptime(b["publishDate"], "%d.%m.%Y %H:%M:%S")
        if zaman < en_eski or b["disclosureIndex"] in gorulen:
            continue
        gorulen.add(b["disclosureIndex"])
        kendi = kodlar(b["stockCodes"])
        konu = " ".join((b["subject"] or "Bildirim").split())
        ozet = " ".join((b["summary"] or "").split())
        for kod in (kendi | kodlar(b["relatedStocks"])) & sonuc.keys():
            sonuc[kod].append({"t": zaman.strftime("%Y-%m-%d %H:%M"), "k": konu,
                               "o": "" if ozet == konu else ozet, "n": b["disclosureIndex"],
                               "r": any(r in konu for r in RUTIN),
                               "g": "" if kod in kendi else (b["kapTitle"] or "").strip()})
    for liste in sonuc.values():
        liste.sort(key=lambda x: x["t"], reverse=True)
    return sonuc

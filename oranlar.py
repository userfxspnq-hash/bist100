"""Sektöre özel oranlar ve sektör lideri puanı."""
from trafik import son12 as trafik12

# anahtar: (başlık, ondalık, açıklama)
ORANLAR = {
    "nfm": ("Net faiz marjı %", 1, "Son 12 ay net faiz geliri ÷ ortalama toplam aktif. Bankaların kendi açıkladığı marj yalnız faiz getiren aktiflere bölündüğü için biraz daha yüksektir."),
    "maliyetgelir": ("Gider/gelir %", 1, "Faaliyet giderleri ÷ faaliyet gelirleri. Düşük olması iyidir."),
    "riskmaliyeti": ("Kredi risk maliyeti %", 1, "Son 12 ay kredi karşılık gideri ÷ ortalama krediler. Düşük olması iyidir."),
    "kredimevduat": ("Kredi/mevduat %", 0, "Krediler ÷ mevduat."),
    "roa": ("Aktif kârlılığı %", 1, "Son 12 ay net kâr ÷ toplam aktif."),
    "ozkaynakaktif": ("Özkaynak/aktif %", 1, "Sermaye gücü. Resmî sermaye yeterlilik oranı değildir."),
    "kombine": ("Bileşik rasyo %", 1, "Hayat dışı (hasar + faaliyet gideri) ÷ kazanılmış net prim. 100’ün altı, yatırım geliri olmadan da kâr demektir. Hayat ve emeklilik şirketlerinde boştur."),
    "hasarprim": ("Hasar/prim %", 1, "Hayat dışı gerçekleşen hasar ÷ kazanılmış net prim."),
    "teknikmarj": ("Teknik kâr/prim %", 1, "Genel teknik bölüm dengesi ÷ brüt yazılan prim."),
    "rask": ("Gelir/koltuk-km (kuruş)", 0, "RASK: toplam satış ÷ arz edilen koltuk-km (AKK). Kargo ve diğer gelirler dahildir."),
    "cask": ("Gider/koltuk-km (kuruş)", 0, "CASK: faaliyet giderleri ÷ arz edilen koltuk-km. Düşük olması iyidir."),
    "karakk": ("Net kâr/koltuk-km (kuruş)", 1, "Net kâr ÷ arz edilen koltuk-km: uçurulan her koltuğun km başına bıraktığı kâr."),
    "yolcukar": ("Yolcu başına net kâr (TL)", 0, "Net kâr ÷ taşınan yolcu."),
    "doluluk": ("Doluluk %", 1, "Ücretli yolcu-km ÷ arz edilen koltuk-km, son 12 ay."),
    "nadfark": ("Defter değerine fark %", 0, "PD/DD − 1. GYO’lar gayrimenkulünü çoğunlukla değerleme raporuyla yazdığı için net aktif değer iskontosunun yaklaşık karşılığıdır. Eksi, iskonto demektir."),
    "gmpay": ("Gayrimenkul/aktif %", 0, "Yatırım amaçlı gayrimenkul + stok (proje) ÷ toplam aktif."),
    "borcaktif": ("Net borç/aktif %", 0, "Eksiyse nakit borçtan fazladır."),
    "istirakpay": ("İştirak/aktif %", 0, "Özkaynak yöntemiyle değerlenen iştirakler ÷ toplam aktif. Tam konsolide edilen şirketler dahil değildir."),
    "brutmarj": ("Brüt marj %", 1, "Brüt kâr ÷ satış."),
    "favokmarj": ("FAVÖK marjı %", 1, "FAVÖK ÷ satış."),
    "netmarj": ("Net marj %", 1, "Net kâr ÷ satış."),
    "stokgun": ("Stok süresi (gün)", 0, "Stok ÷ satışların maliyeti × 365. Dönem sonu stoku kullanılır."),
    "tahsilatgun": ("Tahsilat süresi (gün)", 0, "Ticari alacak ÷ satış × 365."),
    "nakitdongu": ("Nakit döngüsü (gün)", 0, "Stok + tahsilat − ödeme süresi. Eksiyse şirket tedarikçisinin parasıyla çalışıyordur."),
    "yatirimsatis": ("Yatırım/satış %", 1, "Sabit sermaye yatırımı ÷ satış."),
    "yurtdisi": ("Yurt dışı satış payı %", 0, "Bilanço dönemindeki yurt dışı satış ÷ toplam brüt satış. Şirket ayrım vermediyse boştur."),
    "nbfavok": ("Net borç/FAVÖK", 1, "Borcun kaç yıllık FAVÖK’le ödeneceği."),
}
URETIM = ["brutmarj", "favokmarj", "stokgun", "nakitdongu", "yurtdisi", "yatirimsatis"]
PROJE = ["favokmarj", "netmarj", "tahsilatgun", "nakitdongu", "yurtdisi", "nbfavok"]
SEKTOR_ORANLARI = {
    "Bankacılık": ["nfm", "maliyetgelir", "riskmaliyeti", "kredimevduat", "roa", "ozkaynakaktif"],
    "Sigorta": ["kombine", "hasarprim", "teknikmarj", "roa", "ozkaynakaktif"],
    "Aracı Kurum ve Finansman": ["roa", "ozkaynakaktif"],
    "Holding": ["istirakpay", "roa", "ozkaynakaktif", "borcaktif"],
    "Gayrimenkul (GYO)": ["nadfark", "gmpay", "borcaktif", "brutmarj"],
    "Havacılık": ["karakk", "rask", "cask", "yolcukar", "doluluk", "favokmarj", "nbfavok"],
    "Taşımacılık ve Lojistik": ["brutmarj", "favokmarj", "netmarj", "tahsilatgun", "yatirimsatis", "nbfavok"],
    "Perakende": ["brutmarj", "favokmarj", "netmarj", "stokgun", "nakitdongu", "yatirimsatis"],
    "Telekom": ["favokmarj", "netmarj", "yatirimsatis", "nbfavok"],
    "Enerji": ["favokmarj", "netmarj", "yatirimsatis", "nbfavok"],
    "Savunma": PROJE,
    "İnşaat ve Taahhüt": PROJE,
    "Enerji Ekipmanları": PROJE,
}

# Bankaların ve katılım bankasının gelir tablosu kodları farklıdır.
BANKA = {"faiz": "3C", "gelir": "3CE", "karsilik": "3CF", "gider": "3CG", "kredi": "1AF"}
KATILIM = {"faiz": "3AAR", "gelir": "3ABH", "karsilik": "3ABI", "gider": "3ABJ", "kredi": "1ABF"}

KRITERLER = {
    "olcek": ("Büyüklük", 25), "karlilik": ("Kârlılık", 25), "verim": ("Verimlilik", 20),
    "buyume": ("Büyüme", 15), "saglam": ("Sağlamlık", 15),
}


def bol(pay, payda, kat=1):
    return pay / payda * kat if pay is not None and payda and payda > 0 else None


def topla(*sayilar):
    return None if None in sayilar else sum(sayilar)


def sektor_oranlari(kod, grup, b, s12, kar, favok, net_borc, pddd, trafik, enflasyon):
    """grup: geniş sektör adı. s12: kalem kodunun son 12 ay toplamını veren fonksiyon. enflasyon: yıllık %."""
    s, gecen = b["son"], b["gecen"] or {}
    aktif, ozkaynak = s.get("1Z") or s.get("1BL"), s["2O"]
    o = {"roa": bol(kar, aktif, 100), "ozkaynakaktif": bol(ozkaynak, aktif, 100)}
    olcek, buyume_kalemi, verim = None, None, None

    if grup == "Bankacılık":
        k = BANKA if "3CE" in s else KATILIM
        ort = lambda kalem: bol(topla(s.get(kalem), gecen.get(kalem)), 2)
        gelir = s12(k["gelir"])
        o["nfm"] = bol(s12(k["faiz"]), ort("1Z"), 100)
        o["maliyetgelir"] = bol(s12(k["gider"]), gelir, 100)
        o["riskmaliyeti"] = bol(s12(k["karsilik"]), ort(k["kredi"]), 100)
        o["kredimevduat"] = bol(s.get(k["kredi"]), s.get("2A"), 100)
        olcek, buyume_kalemi = aktif, (k["gelir"],)
        verim = -o["maliyetgelir"] if o["maliyetgelir"] is not None else None
    elif grup == "Sigorta":
        hayat_disi, hayat, net_prim = s12("3AAAA"), s12("3DAAB") or 0, s12("3AA")
        brut = topla(hayat_disi, hayat)
        if hayat_disi and hayat_disi > hayat:
            hasar, gider = s12("3BA"), s12("3BD")
            o["hasarprim"] = bol(-hasar if hasar is not None else None, net_prim, 100)
            toplam = topla(hasar, gider)
            o["kombine"] = bol(-toplam if toplam is not None else None, net_prim, 100)
        o["teknikmarj"] = bol(s12("3K"), brut, 100)
        olcek, buyume_kalemi, verim = brut, ("3AAAA", "3DAAB"), o["teknikmarj"]
    elif b["grup"] == "XI_29":
        ciro, smm = s12("3C"), s12("3CA")
        smm = -smm if smm is not None else None
        yatirim = s12("4CAI")
        ic, dis = s.get("4BC") or 0, s.get("4BD") or 0
        stok, alacak, borc = s.get("1AF"), s.get("1AC"), s.get("2AAGAA")
        o.update({
            "brutmarj": bol(s12("3D"), ciro, 100), "favokmarj": bol(favok, ciro, 100),
            "netmarj": bol(kar, ciro, 100), "stokgun": bol(stok, smm, 365),
            "tahsilatgun": bol(alacak, ciro, 365), "nbfavok": bol(net_borc, favok),
            "yatirimsatis": bol(-yatirim, ciro, 100) if yatirim is not None and yatirim <= 0 else None,
            "yurtdisi": bol(dis, ic + dis, 100),
            "borcaktif": bol(net_borc, aktif, 100),
            "istirakpay": bol(s.get("1BD"), aktif, 100),
            "gmpay": bol((s.get("1BF") or 0) + (stok or 0), aktif, 100),
            "nadfark": (pddd - 1) * 100 if pddd else None,
        })
        odeme = bol(borc, smm, 365)
        o["nakitdongu"] = (o["stokgun"] + o["tahsilatgun"] - odeme
                           if None not in (o["stokgun"], o["tahsilatgun"], odeme) else None)
        ucus = trafik12(trafik.get(kod), b["donem"]) if kod in trafik else None
        if ucus:
            akk, uyk, yolcu = (x * 1e6 for x in ucus)
            gider = topla(s12("3CA"), s12("3DA"), s12("3DB"), s12("3DC"))
            o.update({"rask": bol(ciro, akk, 100), "cask": bol(-gider, akk, 100) if gider is not None else None,
                      "karakk": bol(kar, akk, 100), "yolcukar": bol(kar, yolcu), "doluluk": bol(uyk, akk, 100)})
        portfoy = grup in ("Holding", "Gayrimenkul (GYO)")
        olcek = aktif if portfoy else ciro
        verim = o["roa"] if grup == "Holding" else o["favokmarj"]
        buyume_kalemi = ("2O",) if portfoy else ("3C",)

    # Enflasyon muhasebesi yapan şirketlerde iki dönem de aynı alım gücündedir, artış zaten reeldir.
    # Banka, sigorta ve dövizli şirketlerde nominal artıştan yıllık enflasyon çıkarılır.
    buyume = None
    if buyume_kalemi == ("2O",):
        once = (b["ham"] or {}).get("2O")
        buyume = bol(ozkaynak - once, once, 100) if once else None
    elif buyume_kalemi and any(s.get(k) for k in buyume_kalemi):
        simdi, once = (sum(t.get(k) or 0 for k in buyume_kalemi) for t in (s, gecen))
        buyume = bol(simdi - once, once, 100)
        if buyume is not None and (b["dovizli"] or b["grup"] != "XI_29"):
            buyume = ((1 + buyume / 100) / (1 + enflasyon / 100) - 1) * 100 if enflasyon is not None else None

    borc_orani = bol(net_borc, ozkaynak)
    if grup in ("Bankacılık", "Sigorta", "Holding", "Aracı Kurum ve Finansman"):
        saglam = o["ozkaynakaktif"]
    else:
        saglam = -borc_orani if borc_orani is not None else None

    gosterilen = SEKTOR_ORANLARI.get(grup, URETIM)
    o = {k: v for k, v in o.items() if v is not None and (k in gosterilen or k in ("favokmarj", "netmarj"))}
    return o, buyume, {"olcek": olcek, "karlilik": bol(kar, ozkaynak, 100), "verim": verim,
                       "buyume": buyume, "saglam": saglam}


def liderleri_sec(satirlar):
    """Her kriterde şirketin sektör içindeki sırası 0-100 puana çevrilir, ağırlıklı ortalaması alınır.

    Değerler yerine sıra kullanıldığı için tek bir uç değer sonucu bozamaz.
    Lider olmak için son 12 ayda kâr etmek ve en az 4 kriterde verisi olmak gerekir.
    """
    gruplar = {}
    for s in satirlar:
        s["puan"], s["puanlar"], s["lider"] = None, {}, False
        gruplar.setdefault(s["sektor"], []).append(s)
    for ad, grup in gruplar.items():
        if len(grup) < 2 or ad == "Diğer":
            continue
        for k in KRITERLER:
            degerler = [s["ham"][k] for s in grup if s["ham"][k] is not None]
            if len(degerler) < 2:
                continue
            for s in grup:
                x = s["ham"][k]
                if x is not None:
                    alt, esit = sum(d < x for d in degerler), sum(d == x for d in degerler) - 1
                    s["puanlar"][k] = round((alt + esit / 2) / (len(degerler) - 1) * 100)
        adaylar = []
        for s in grup:
            if len(s["puanlar"]) >= 4:
                agirlik = sum(KRITERLER[k][1] for k in s["puanlar"])
                s["puan"] = round(sum(p * KRITERLER[k][1] for k, p in s["puanlar"].items()) / agirlik, 1)
                if s["netkar"] and s["netkar"] > 0:
                    adaylar.append(s)
        if adaylar:
            max(adaylar, key=lambda s: (s["puan"], s["pd"]))["lider"] = True
    for s in satirlar:
        del s["ham"]

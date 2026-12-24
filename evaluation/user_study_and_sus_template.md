# Aerowear AI - Kullanıcı Çalışması ve SUS (System Usability Scale) Şablonu

Bu şablon, en az **8-10 katılımcı** ile yapılacak kısa kullanıcı denemesini ve SUS anketini
standart biçimde toplamak için hazırlanmıştır. Sonuçlar `evaluation/sus_responses.csv`
dosyasına işlenir ve `evaluation/analyze_sus.py` betiği ile analiz edilir.

---

## 1. Katılımcı Bilgileri (anonim)

| Alan | Değer |
|------|-------|
| Katılımcı kodu (P01, P02, ...) | |
| Yaş aralığı | |
| Cinsiyet (belirtmek isterse) | |
| Şehir / ilçe (hava senaryosu için) | |
| Hava durumuna göre giyim konusunda kendini nasıl bulur? (1-5) | |

## 2. Görev Senaryosu (kullanıcıya okunur)

> "Aerowear AI uygulamasını aç. Gardırobuna en az 5 kıyafet ekle (birini fotoğrafla eklemeyi dene).
> Konumunu seç ve bugünün kombinini gör. Açıklamayı oku, yorumla. Ardından 'Alternatif kombin'
> oluştur ve bir kombin hakkında geri bildirim gönder."

### Gözlem Notları (araştırmacı doldurur)
| Adım | Tamamlandı mı? (E/H) | Süre (sn) | Not |
|------|----------------------|-----------|-----|
| Kayıt / misafir girişi | | | |
| Kıyafet ekleme (fotoğraflı) | | | |
| Konum seçimi | | | |
| Günün kombini | | | |
| Kombin açıklaması | | | |
| Alternatif kombin | | | |
| Geri bildirim | | | |

## 3. Kısa Görüşme Soruları
1. Kombin önerisi bugünkü hava koşuluna uygun muydu? Neden?
2. Rüzgâr/kumaş açıklaması anlaşılır mıydı? Hangi kısmı anlamadın?
3. Uygulamada en çok zorlandığın yer neresiydi?
4. Bir özellik ekleseydin ne olurdu?

## 4. SUS (System Usability Scale) Anketi

Her ifade için 1 (Kesinlikle katılmıyorum) ile 5 (Kesinlikle katılıyorum) arasında bir puan verin.

| # | İfade | 1 | 2 | 3 | 4 | 5 |
|---|-------|---|---|---|---|---|
| 1 | Bu uygulamayı sık sık kullanmak isterim. | | | | | |
| 2 | Bu uygulamayı gereksiz karmaşık buldum. | | | | | |
| 3 | Bu uygulamayı kullanmanın kolay olduğunu düşünüyorum. | | | | | |
| 4 | Bu uygulamayı kullanmak için teknik bir desteğe ihtiyaç duyarım. | | | | | |
| 5 | Bu uygulamadaki farklı işlevlerin iyi bütünleştiğini düşünüyorum. | | | | | |
| 6 | Bu uygulamada çok fazla tutarsızlık olduğunu düşünüyorum. | | | | | |
| 7 | Diğer insanların bu uygulamayı hızlıca öğrenebileceğini düşünüyorum. | | | | | |
| 8 | Bu uygulamayı kullanmayı çok hantal buldum. | | | | | |
| 9 | Bu uygulamayı kullanırken kendimi çok güvende hissettim. | | | | | |
| 10 | Bu uygulamayı kullanmaya başlamak için çok şey öğrenmem gerekti. | | | | | |

### SUS Puanlama Yöntemi
- Tek numaralı (pozitif) ifadeler: `puan - 1`
- Çift numaralı (negatif) ifadeler: `5 - puan`
- Toplamı 2.5 ile çarpın. Sonuç 0-100 arası SUS puanıdır.
- Yorumlama (Bangor ve ark.): 85+ "İnanılmaz/Mükemmel", 72-84 "İyi", 51-71 "Kabul edilebilir",
  35-50 "Zayıf", 0-34 "Kabul edilemez".

## 5. CSV Şablonu (`evaluation/sus_responses.csv`)

Aşağıdaki başlık satırını boş bir CSV dosyasına kopyalayıp her katılımcı için bir satır doldurun:

```csv
participant,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10
P01,5,2,5,2,5,1,5,2,4,2
```

## 6. Analiz Komutu

```powershell
backend\.venv\Scripts\python.exe evaluation\analyze_sus.py evaluation\sus_responses.csv
```

# Eğitim Shorts Video Aracı

Windows 11 için, eğitim metnini dikey MP4 videoya dönüştüren ücretsiz başlangıç projesi. Görsel kartları Pillow ile oluşturur, Windows'un yerleşik SAPI sesini kullanır ve FFmpeg ile videoyu birleştirir. Harici ücretli API veya GPU gerekmez.

> Bu ilk sürüm konu hakkında kendi başına doğrulanmış içerik üreten bir yapay zekâ değildir. Verdiğin metni videoya dönüştürür; konu girilirse yalnızca basit bir taslak oluşturur. Bilgileri yayınlamadan önce kontrol et. YouTube/Instagram/TikTok'a otomatik yükleme bu sürümde yoktur.

## Gereksinimler

- Windows 11
- Python 3.10 veya üzeri
- FFmpeg (PATH'e eklenmiş olmalı)
- İnternet gerekmiyor; ses için Windows'taki kullanılabilir SAPI sesleri kullanılır.

## Kurulum

PowerShell'de depo klasöründe:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

FFmpeg kurulu değilse, Windows için FFmpeg'i yükleyip `ffmpeg.exe` dosyasının PATH üzerinden bulunabildiğini doğrula:

```powershell
ffmpeg -version
```

## Kullanım

Kısa bir konu taslağıyla:

```powershell
python src/main.py --topic "Fotosentez nedir?" --duration 45
```

Daha iyi sonuç için kendi metnini `ornekler/fotosentez.txt` benzeri bir UTF-8 dosyasına yazıp ver:

```powershell
python src/main.py --topic "Fotosentez" --script ornekler/fotosentez.txt
```

Video ve altyazı `output/` klasörüne yazılır. Seslendirme için mevcut Windows SAPI seslerinden birini görmek üzere:

```powershell
Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Speech\Voices\Tokens' | Select-Object -ExpandProperty PSChildName
```

Varsayılan sesi kullanabilir veya `--voice` ile bulunan SAPI ses token'ını belirtebilirsin.

## Notlar

- Çıktı 9:16, 1080×1920 MP4'tür; Shorts, Reels ve TikTok için başlangıç formatıdır. Her platformun güncel süre/format koşullarını ayrıca kontrol et.
- 8 GB RAM ve eski Radeon kartında video kodlama CPU'da yapılır; işlem uzun sürebilir.
- `--script` kullanıldığında her boş satır ayrı sahne olur. Metni kısa parçalara bölmek daha okunaklı altyazılar sağlar.
- İlk sürüm otomatik paylaşım yapmaz. Platform yayınlama API'leri hesap türü, erişim ve onay gerektirebilir; parolaları veya erişim token'larını depoya koyma.
- İçeriğin doğruluğu, görsel ve ses hakları ile platform kurallarından kullanıcı sorumludur.

## Sonraki geliştirme adımları

1. Yerel hafif model veya isteğe bağlı sağlayıcıyla metin taslağı ve sahne planı.
2. Daha iyi zamanlanmış kelime altyazısı ve kullanıcı görselleri.
3. Önizleme/onay arayüzü.
4. Resmî platform API'leriyle, kullanıcı onaylı paylaşım.

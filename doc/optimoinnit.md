# Pool Coachin suorituskyky 26.12.2026

RTX 5070, Ryzen 5 5600G, OpenCV 4.13 ja Qt XCB. Demovideon alusta jätettiin
pois 10 lämmittelykuvaa. Mallin syöte oli 960 × 544 FP32, ellei toisin mainita.
Näyttökoko ei muuta tunnistuksen syötettä.

## Jokainen kuva näytetään

Kummassakin sarjassa oli kolme 600 kuvan ajoa oikealla 1280 × 720 ikkunalla.
Taulukon p95 on ajokohtaisten p95-arvojen mediaani.

| Toteutus | FPS ajokerroittain | FPS mediaani | p95 ms | Havaintoja/kuva |
| --- | --- | ---: | ---: | ---: |
| Alkuperäinen | 24,24 / 24,92 / 24,45 | 24,45 | 44,90 | 3,58 |
| Skaalaus ennen piirtoa, rajatut tehosteet, 4 säiettä | 34,04 / 33,36 / 33,58 | 33,58 | 32,04 | 3,58 |

Alkuperäisen ohjelman oma odotus oli käytössä. Uusi ajettiin ilman
tahdistusta. Molemmissa käsittely ylitti 16,67 ms budjetin. Uusi ajo käytti
waitKey(1)-kutsua. Mittaukset edelsivät tekstin reunaviivan lisäystä.
Lähtöraportit ovat hakemistossa ~/tmp/nvidia-test/raportit nimillä
coach-before-1.log … coach-before-3.log. Uusien raporttien kellonajat ovat
14.41.09, 14.41.32 ja 14.41.54. Niissä säiemäärä tulostettiin ennen
sovelluksen tekemää muutosta. Mittausskripti on sittemmin korjattu.

Yksittäisissä 180 kuvan kokeissa ilman tahdistusta waitKey(1) vei 12,95 ms
ja pollKey() 12,45 ms vanhalla piirrolla. Uudella piirrolla ilman ikkunaa
1, 2 ja 4 säiettä tuottivat 62,50, 64,38 ja 64,77 FPS. Ikkunalla 1600 × 900
saatiin 25,72 FPS. Qt-asennuksessa oli vain XCB-liitännäinen.

## Analyysi ja näyttö eri säikeissä

Ikkunallinen videotiedoston toisto käyttää oletuksena rinnakkaista käsittelyä ja 960 × 540 näyttökokoa. Esiluku voi olla yhden kuvan
edellä. Näytölle odottaa enintään yksi valmis tulos. Uusi tulos syrjäyttää
näyttämättömän kuvan, kun ikkuna on varattu. Tunnistus, peli ja tallennus
käsittelevät kaikki kuvat. Nopeuden laskennan INIT_FPS ja kynnykset säilyivät.
Aikaleima source_ms kertoo videon kohdan. Pelikello ja aikaisemmat JSON-ajat
käyttävät edelleen käsittelyaikaa.

1280 × 720 ikkunalla 1 810 kuvasta näytettiin 1 754. Lämmittelyn jälkeen
analyysi saavutti 50,89 FPS ja näyttö 49,38 FPS. Keskimääräinen aika lukemisen
alusta ikkunatapahtumien käsittelyn loppuun oli 66,48 ms käynnistys mukaan
lukien. Mittaus ei sisällä näytön fyysistä vasteaikaa.

Samojen 1 810 kuvan alkuperäisen analyysin ja uuden rinnakkaisajon
tunnukset, laatikoiden koordinaatit, pelin aktiivisuus ja lyöntien
valmistumistilat täsmäsivät kuva kuvalta. Tämä vertailu ei mittaa mallin
tarkkuutta käsin merkittyyn aineistoon nähden.

960 × 540 ikkunalla kolmessa 610 kuvan ajossa analyysin mediaani oli
59,14 FPS ja näytön 59,15 FPS kymmenen lämmittelykuvan jälkeen.
Näyttökuvien välisten aikojen p95-arvojen mediaani oli 20,14 ms.

| Ajo | Analyysi FPS | Näyttö FPS | Näyttämättä | Keskimääräinen ikä ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 59,14 | 59,15 | 1 | 48,70 |
| 2 | 57,32 | 57,33 | 2 | 51,86 |
| 3 | 59,60 | 59,62 | 1 | 48,89 |

Ikä ja näyttämättä jääneiden kuvien määrä sisältävät käynnistyksen.
Kaikkien kolmen ajon analyysitulokset täsmäsivät edellä kuvattuun
alkuperäiseen ajoon ensimmäisten 610 kuvan osalta.

Koko videon yhdessä 960 × 540 ajossa kaikki 4 562 luettavissa olevaa
kuvaa analysoitiin ja näytettiin. Sekä OpenCV:n erillinen lukukoe että
`ffprobe -count_frames` vahvistivat tämän kuvamäärän, vaikka tiedoston
metatiedoissa on 4 691 kuvaa. Lämmittelyn jälkeen analyysi ja näyttö
saavuttivat kumpikin 59,77 FPS. Näyttövälin p95 oli 18,24 ms.
Keskimääräinen ikä käynnistys mukaan lukien oli 45,93 ms.
Yksittäisten kuvien 16,67 ms aikabudjetti ylittyi siis ajoittain.

## Tehosteet ja malli

Kun samaan videokuvaan piirrettiin 600 kuvan vaihtuvat tunnistustulokset
ilman ikkunaa, 1280 × 720 skaalaus ja piirto kestivät keskimäärin
0,94 ms molemmilla tehosteilla, 0,83 ms ilman kehyksiä ja 0,80 ms ilman
jälkiä. Molemmat tehosteet säilytettiin.

Seurannan ensimmäisen tuloksen boxes.data.device oli cpu. Erillistä
siirtoa ei lisätty. Peräkkäisessä ajossa 960 × 540 ikkunalla 768 FP32
saavutti 45,47 FPS ja 3,00 havaintoa kuvaa kohti. Vastaava 960 FP32
saavutti 43,91 FPS ja 3,58 havaintoa kuvaa kohti. Otos oli kummassakin
600 kuvaa. Mallin vaihtoa, pöydän rajausta tai TensorRT:tä ei viety
käyttöön. Tarkkuuden arviointi vaatii merkittyjä vertailukuvia.

## Toisto

Aja projektin juuresta. Normaali sovellus tallentaa mahdolliset lyönnit
recordings-hakemistoon. Mittauksissa käytettiin tilapäishakemistoa.

```bash
./run.sh --max-frames 610
POOL_COACH_DISPLAY_SIZE=1280x720 ./run.sh --no-pipeline --max-frames 610
```

Ulkoinen profiloija mittaa peräkkäistä käsittelyä. Sen oletus on
tahdistamaton ajo. Valitsin `--paced` ottaa videotahdistuksen käyttöön.

```bash
cd ~/tmp/nvidia-test
./pool.sh --ui --frames 600
POOL_COACH_KEY_METHOD=pollKey ./pool.sh --ui --frames 600
POOL_COACH_THREADS=2 ./pool.sh --draw --frames 600
POOL_COACH_DISPLAY_SIZE=960x540 ./pool.sh --ui --imgsz 768 --frames 600
```

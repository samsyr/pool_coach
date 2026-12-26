# Pool Coachin optimoinnit ja tulokset

26.12.2026 · Ryzen 5 5600G · RTX 5070 · Ubuntu 26.04.1 LTS · GNOME/Wayland · OpenCV 4.13 · Qt XCB

**Noin 60 FPS:n tavoite toteutui demovideolla.** Koko videon yhdessä ajossa analyysi ja näyttö saavuttivat lämmittelyn jälkeen **59,77 FPS**. Kaikki 4 562 luettavissa olevaa kuvaa analysoitiin ja näytettiin. Näyttövälin p95 oli 18,24 ms, joten osa kuvista ylitti 16,67 ms:n tavoiteajan.

Käynnistä komennolla `./run.sh`. Ikkunallinen videotiedoston toisto käyttää oletuksena rinnakkaista käsittelyä, **960 × 540 näyttökuvaa** ja neljää OpenCV-säiettä. YOLO käsittelee edelleen **960 × 544 FP32** -syötteen laitteella `cuda:0`. Kamera ja ikkunaton ajo toimivat peräkkäin.

## Mitä saavutettiin?

| Toteutus | Näyttökoko | Mittaus | Näyttö FPS | Näyttämättä jääneet kuvat |
|---|---|---|---:|---:|
| Alkuperäinen, peräkkäinen | 1280 × 720 | 3 × 600, mediaani | 24,45 | 0 |
| Kevyempi piirto ja neljä säiettä, peräkkäinen | 1280 × 720 | 3 × 600, mediaani | 33,58 | 0 |
| Rinnakkainen | 1280 × 720 | 1 × 1 810 | 49,38 | 56 |
| Rinnakkainen, nykyiset oletukset | 960 × 540 | 3 × 610, mediaani | 59,15 | 1–2 / ajo |
| Rinnakkainen, nykyiset oletukset | 960 × 540 | Koko video, yksi ajo | 59,77 | 0 |

FPS-luvuista jätettiin pois 10 lämmittelykuvaa. Peräkkäisissä ajoissa mitattiin sen jälkeen 600 kuvaa, rinnakkaisissa kuvamäärä sisältää lämmittelyn. Samankokoisella 1280 × 720 ikkunalla peräkkäisen käsittelyn mediaani parani **37 %** ja kuva-ajan p95 laski 44,90 millisekunnista 32,04 millisekuntiin. Alkuperäisessä ajossa oli oma tahdistus, uudessa tahdistus oli pois. Taulukon eri otospituudet ja asetukset rajoittavat yksittäisten muutosten vaikutusten arviointia.

**Seuranta säilyi vertailujaksolla.** Alkuperäisen analyysin ja rinnakkaisajon pallotunnukset, rajauslaatikot, pelin aktiivisuus ja lyöntien valmistumistilat täsmäsivät kuva kuvalta ensimmäisissä 1 810 kuvassa. Kolmen lyhyen oletusajon tulokset täsmäsivät vastaavasti 610 kuvassa. Pelikello ja aiemmat JSON-ajat perustuvat edelleen käsittelyaikaan. Videon oma aikaleima tallennetaan erikseen kenttään `source_ms`.

**Kuvan keskimääräinen ikä oli 45,93 ms** koko videon ajossa. Aika mitattiin lukemisen alusta ikkunatapahtumien käsittelyn loppuun käynnistys mukaan lukien. Näytön fyysinen vasteaika jää mittauksen ulkopuolelle. [Tarkempi mittausraportti](doc/optimoinnit.md) sisältää ajokohtaiset luvut.

### Viiveen seuranta 26.12.2026 — osittainen tulos

**Videon loppua koskeva tarkistus on kesken.** Kolme mittausyritystä päättyi ennen videon loppua. Analyysi ehti käsitellä 3 148, 134 ja 100 kuvaa kaikkiaan 4 562 kuvasta. Näitä yrityksiä ei lasketa mukaan yllä oleviin koko videon tuloksiin.

Pisimmässä yrityksessä näytettiin 3 147 kuvaa. Alla verrataan ensimmäisiä 600 kuvaa kymmenen lämmittelykuvan jälkeen ja viimeisiä 600 näytettyä kuvaa ennen keskeytystä. Kuvan ikä mitattiin lukemisen alusta ikkunatapahtumien käsittelyn loppuun.

| Videon kohta | Kuvat | Mediaani | Keskiarvo | p95 |
|---|---:|---:|---:|---:|
| Alku | 11–610 | 45,30 ms | 45,51 ms | 47,35 ms |
| Ennen keskeytystä | 2 548–3 147 | 45,67 ms | 45,97 ms | 48,49 ms |

Mediaani kasvoi 0,37 ms ja p95 kasvoi 1,14 ms. Kuvan ikä muuttui siis vain vähän ensimmäisten 52 sekunnin aikana. Videon viimeiset noin 24 sekuntia jäivät mittaamatta. Aiemman täyden ajon keskiarvosta ei voi päätellä, kasvaako viive loppua kohti.

### Viive koko videolla Radeonilla 26.12.2026

**Viive ei kasvanut videon loppua kohti.** Yksi ikkunallinen ajo näytti videon alusta loppuun Vulkan-taustalla. Laite oli Radeon HD 8600M, syöte 960 × 544 ja näyttökuva 960 × 540. Kuvan ikä mitattiin samoin kuin yllä.

| Videon kohta | Näytetyt kuvat | Mediaani | Keskiarvo | p95 |
|---|---:|---:|---:|---:|
| 5–24 s | 32 | 343,8 ms | 348,9 ms | 376,7 ms |
| 24–52 s | 49 | 299,4 ms | 314,4 ms | 381,7 ms |
| 52–76 s | 45 | 292,8 ms | 293,7 ms | 307,9 ms |

Toisto pysyi videon tahdissa, koska 4 562 kuvasta ohitettiin 4 426 ennen analyysia. Näyttönopeus oli lämmittelyn jälkeen 1,77 FPS. Tulos ei korvaa RTX 5070:n mittausta, jonka viimeiset noin 24 sekuntia puuttuvat yhä.

## Tehdyt optimoinnit ja kokeet

### 1. Kuvatahti ja ikkunan viive

- [x] Korvattiin MAX FPS toteutuneella kuvatahdilla. Peräkkäisessä ajossa käytetään lukukutsujen aloitusvälejä. Rinnakkaisajossa analyysin ja näytön nopeudet raportoidaan erikseen.
- [x] Erotettiin pyydetty odotus, toteutunut tapahtumakäsittely, skaalaus, `imshow` ja tahdistukseen käytetty aika.
- [x] Verrattiin kutsuja ilman tahdistusta. `waitKey(1)` vei 12,95 ms ja `pollKey()` 12,45 ms. Pieni ero ei perustellut vaihtoa. Videon tahdistus käyttää `perf_counter()`-määräaikaa ja jättää lisäodotuksen pois myöhästyneeltä kuvalta.
- [x] Testattiin Q ja +/− automaattisesti simuloiduilla näppäinpainalluksilla.

### 2. Piirto ja skaalaus

- [x] Kokeiltiin kokoja 1280 × 720, 1600 × 900 ja 960 × 540. Suurimmalla ikkunalla peräkkäinen ajo jäi 25,72 FPS:ään. Päivitettiin `run.sh` ja ulkoinen `pool.sh` käyttämään oletuksena kokoa 960 × 540.
- [x] Siirrettiin skaalaus ennen piirtoa. Vain näyttökoordinaatit muunnetaan. Testattiin kaikki neljä kulmaa ja päällekkäiset kehykset.
- [x] Rajattiin läpinäkyvyyden sekoitus tehosteiden alueille ja otettiin näyttöpuskuri ja maski uudelleenkäyttöön. Kehysten ja jälkien erilliset peittävyydet säilyivät.
- [x] Mitattiin tehosteet erikseen. Skaalaus ja piirto ilman ikkunaa veivät 1280 × 720 kokeessa 0,94 ms molemmilla tehosteilla, 0,83 ms ilman kehyksiä ja 0,80 ms ilman jälkiä. Molemmat säilytettiin.
- [x] Verrattiin OpenCV:n 1, 2 ja 4 säiettä Ultralyticsin tuonnin jälkeen. Ilman ikkunaa saatiin vastaavasti 62,50, 64,38 ja 64,77 FPS. Toteutunut säiemäärä kirjataan lokiin. Vanhentuneet tunnukset poistetaan piirtohistoriasta.

### 3. Analyysi ja näyttö

- [x] Rajattiin esiluku yhteen kuvaan. Analyysi käsittelee kuvat järjestyksessä ja ikkunatapahtumat pysyvät pääsäikeessä.
- [x] Näytölle odottaa vain viimeisin valmis kuva tuloksineen. Jos ikkuna jää jälkeen, ohitetut näyttökuvat lasketaan erikseen. Kaikki kuvat kulkevat edelleen tunnistuksen, pelilogiikan ja lyöntitallennuksen läpi.
- [x] Tarkistettiin liikkeen laskenta. `INIT_FPS`, nopeuden yksiköt ja lyöntikynnykset säilyivät ennallaan.

### 4. Mallin optimointipäätökset

- [x] Tarkistettiin ensimmäisen seurantatuloksen `boxes.data.device`. Tulos oli jo CPU:lla, joten ylimääräistä tiedonsiirtoa ei lisätty.
- [x] Verrattiin 768 FP32- ja 960 FP32 -syötteitä peräkkäisessä ajossa 960 × 540 ikkunalla. Pienempi syöte nosti nopeuden 43,91 FPS:stä 45,47 FPS:ään, mutta havaintoja tuli 3,00 kuvaa kohti aiemman 3,58 sijaan. Säilytettiin 960 FP32. Havaintomäärä yksin ei mittaa tarkkuutta.

## Mitä jäi tekemättä?

### Seuraavat tarkistukset

- [ ] Toista koko videon ajo vielä kahdesti samoilla oletuksilla. Vertaa kuvan ikää myös videon alussa ja lopussa, jotta mahdollinen viiveen kasvu näkyy. Nykyinen keskiarvo ei yksin osoita viiveen pysyvän vakaana.
- [ ] Tarkista oikeassa ikkunassa Q, +/− ja jälkien sujuvuus nopeiden lyöntien aikana.
- [ ] Merkitse vertailukuvista reunapallot, peittymiset, tunnusten vaihdot sekä nopeiden lyöntien alku ja loppu. Vertaa tapahtuma-aikoja videon aikaleimoihin. Tähän asti on tarkistettu vastaavuus aiempaan ohjelmaan.

### Vain tarvittaessa

- [ ] Vertaa XCB:tä Waylandiin, jos samassa Qt-asennuksessa on molemmat liitännäiset. Nyt käytettävissä oli vain XCB.
- [ ] Jos lisänopeutta tarvitaan, kokeile pöydän rajausta ja TensorRT:tä erillisinä muutoksina. Arvioi tunnistuksen laatu merkityllä aineistolla ennen käyttöönottoa.

## Mittausten toistaminen

Aja samassa työpöytäistunnossa ilman muuta rasitustestiä. Pidä toistonopeus vakiona. Sovellus voi tallentaa lyöntejä `recordings/`-hakemistoon.

```bash
./run.sh
./run.sh --max-frames 610
POOL_COACH_DISPLAY_SIZE=1280x720 ./run.sh --no-pipeline --max-frames 610
```

Ulkoinen profiloija mittaa peräkkäistä käsittelyä oletuksena ilman tahdistusta. Se käyttää tilapäistä tallennushakemistoa. Raportit löytyvät hakemistosta `~/tmp/nvidia-test/raportit/`.

```bash
cd ~/tmp/nvidia-test
./pool.sh --frames 600
./pool.sh --draw --frames 600
./pool.sh --ui --frames 600
./pool.sh --ui --imgsz 768 --frames 600
```

Toista uudet vertailut kolme kertaa ennen muutosta ja sen jälkeen samalla videon kohdalla. Kirjaa asetukset, FPS-mediaani, p95, havaintomäärä ja tunnusten jatkuvuus. Rinnakkaisajossa kirjaa myös analyysin ja näytön erilliset nopeudet, näyttämättä jääneet kuvat ja kuvan ikä.

## Alkuperäiset 180 kuvan lähtömittaukset

Alla oleva 19,28 FPS on alkuperäinen yksittäinen mittaus. Yllä olevan 1280 × 720 vertailun lähtötaso 24,45 FPS perustuu kolmeen pidempään ajoon. Raporttilinkit viittaavat tämän koneen paikallisiin tiedostoihin.

Demovideo on 1920 × 1080, 60 FPS. Samasta alusta jätettiin pois 10 lämmittelykuvaa ja mitattiin seuraavat 180. Yhden kuvan aikabudjetti on 16,67 ms. Ajot tehtiin kerran asetusta kohti. Profilointi käyttää projektin koodia ja tilapäistä tallennushakemistoa.

| Ajo | FPS | ms/kuva | p95 ms | YOLO + seuranta ms | Havaintoja/kuva |
|---|---:|---:|---:|---:|---:|
| [Alkuperäinen ikkuna](../../tmp/nvidia-test/raportit/pool-20261226-124105-198450.txt) | 19,28 | 51,87 | 55,47 | 14,26 | 3,61 |
| [Ilman piirtoa ja ikkunaa](../../tmp/nvidia-test/raportit/pool-20261226-124119-198536.txt) | 73,68 | 13,57 | 14,08 | 11,38 | 3,61 |
| [960 FP32, pelkkä piirto ja skaalaus](../../tmp/nvidia-test/raportit/pool-20261226-124156-198882.txt) | 38,72 | 25,83 | 28,17 | 12,04 | 3,61 |
| [960 FP16, sama piirto](../../tmp/nvidia-test/raportit/pool-20261226-124126-198616.txt) | 43,16 | 23,17 | 24,54 | 12,05 | 3,61 |
| [768 FP16, sama piirto](../../tmp/nvidia-test/raportit/pool-20261226-124136-198696.txt) | 43,30 | 23,09 | 24,95 | 11,80 | 3,47 |
| [640 FP16, sama piirto](../../tmp/nvidia-test/raportit/pool-20261226-124146-198804.txt) | 46,41 | 21,55 | 22,55 | 11,25 | 2,28 |

Ikkunallisessa ajossa videon luku vei 3,97 ms, YOLO ja seuranta 14,26 ms, piirto 8,46 ms, skaalaus ja kuvan näyttökutsu 3,67 ms, näppäimistön ja ikkunan tapahtumakäsittely 21,36 ms ja muu työ 0,15 ms. Verkon laskenta sisältyy YOLO-aikaan ja vei 7,24 ms.

**Pelkkä odotuksen poistaminen ei riitä.** Vaikka koko 21,36 ms jäisi pois, jäljelle jäisi 30,51 ms eli noin 33 FPS. Eri ajoissa myös lukeminen ja esikäsittely vaihtelivat. Ajojen erot eivät sellaisenaan osoita yksittäisen muutoksen vaikutusta.

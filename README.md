<p align="center">
  <img src="Docs/logo.png" alt="ForkliftSim" width="560">
</p>

<p align="center">
  <b>Symulator wózka widłowego w magazynie</b>
</p>

<p align="center">
  <a href="https://github.com/KubaPocz/ForkliftSim/releases/latest"><b>⬇ Pobierz grę (Windows 64-bit)</b></a>
</p>

---

![ForkliftSim](Docs/screenshot_menu.jpg)

## O grze

**ForkliftSim** to symulator pracy operatora wózka widłowego. Zaczynasz zmianę w dużej hali magazynowej, wsiadasz za kierownicę i dostajesz zlecenie: trzeba załadować ciężarówkę czekającą przy bramie dokowej.

W hali stoją **72 regały** wypełnione paletami z najróżniejszym towarem: kartonami, workami, beczkami, butlami i bloczkami. Palety ze zlecenia są podświetlone. Trzeba je odnaleźć, ostrożnie zdjąć z regału i dowieźć na strefę załadunku. Stamtąd trafiają do naczepy, która zapełnia się od samego końca, jak przy prawdziwym załadunku.

Zlecenie obejmuje **10 palet**. Na ekranie widzisz, ile palet zostało i ile trwa zmiana, więc możesz próbować pobić swój czas.

## Wózek

Wózek prowadzi się jak prawdziwy:
- **skręca tylną osią**, więc trzeba wyczuć, jak zarzuca tyłem przy manewrach między regałami;
- ma **dwustopniowy maszt**, który wysuwa się przy podnoszeniu palet na wyższe poziomy;
- **kamera wideł** w rogu ekranu pokazuje widok z wideł, co pomaga trafić w otwory palety na górnych półkach;
- widły i maszt mają kolizje, więc źle wycelowane widły zahaczą o paletę albo regał;
- cięższe ładunki trzeba wieźć z wyczuciem.

## Jak grać

1. Podjedź do podświetlonej palety i ustaw widły na wysokości jej otworów.
2. Wsuń widły pod paletę i podnieś ją.
3. Zawieź ją na **żółtą, kreskowaną strefę** przy bramie załadunkowej i opuść.
4. Paleta sama trafi do naczepy. Jedź po następną.
5. Po dostarczeniu wszystkich 10 palet zlecenie jest wykonane.

### Sterowanie

| Klawisz | Akcja |
|---|---|
| **W / S** | jazda do przodu / do tyłu |
| **A / D** | skręt |
| **Lewy przycisk myszy** | podnoszenie wideł |
| **Prawy przycisk myszy** | opuszczanie wideł |
| **Mysz** | rozglądanie się |
| **ESC** | pauza |

## Klimat

Magazyn żyje:
- słychać szum elektrycznego silnika, który narasta z prędkością;
- słychać pracę hydrauliki wideł;
- przy jeździe tyłem włącza się sygnał cofania;
- palety głucho stukają przy odkładaniu.

Obok regałów jest strefa pakowania z owijarką, stoły pakowe, biuro i dok z naczepą. W tle gra muzyka.

## Instalacja

1. Pobierz `ForkliftSim-v1.0-Win64.zip` z zakładki [Releases](https://github.com/KubaPocz/ForkliftSim/releases/latest).
2. Rozpakuj archiwum w dowolnym miejscu.
3. Uruchom `ForkliftSim.exe`.

Jeśli gra się nie uruchamia, zainstaluj [Microsoft Visual C++ Redistributable (x64)](https://aka.ms/vs/17/release/vc_redist.x64.exe).

**Wymagania:**
- Windows 10/11 64-bit;
- karta graficzna z DirectX 12;
- około 700 MB wolnego miejsca.

---

<p align="center">
  Autor: <a href="https://github.com/KubaPocz">KubaPocz</a> · Zrobione w Unreal Engine 5.8 · Dźwięki częściowo z <a href="https://freesound.org">Freesound</a> (CC0)
</p>

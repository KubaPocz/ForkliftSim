<p align="center">
  <img src="Docs/logo.png" alt="ForkliftSim" width="560">
</p>

<p align="center">
  <b>Symulator wózka widłowego w magazynie</b> · Unreal Engine 5.8 · Windows
</p>

<p align="center">
  <a href="https://github.com/KubaPocz/ForkliftSim/releases/latest"><b>⬇ Pobierz grę (Windows 64-bit)</b></a>
</p>

---

![Menu główne](Docs/screenshot_menu.jpg)

## O grze

**ForkliftSim** to gra, w której jako operator wózka widłowego realizujesz zlecenia w dużym magazynie.

Każda zmiana to zlecenie na **10 palet**:
- palety do przewiezienia są podświetlone na regałach;
- trzeba je zdjąć wózkiem i zawieźć na strefę załadunku przy bramie;
- stamtąd trafiają do naczepy ciężarówki.

Wózek ma skrętną tylną oś, wysuwany dwustopniowy maszt i kamerę wideł, więc trafienie w otwory palety wymaga trochę wprawy.

## Jak zagrać

1. Pobierz `ForkliftSim-v1.0-Win64.zip` z zakładki [Releases](https://github.com/KubaPocz/ForkliftSim/releases/latest).
2. Rozpakuj archiwum i uruchom `ForkliftSim\ForkliftSim.exe`.

Jeśli gra się nie uruchamia, zainstaluj [Microsoft Visual C++ Redistributable (x64)](https://aka.ms/vs/17/release/vc_redist.x64.exe).

**Wymagania:**
- Windows 10/11 64-bit;
- karta graficzna z DirectX 12;
- ok. 700 MB miejsca na dysku.

### Sterowanie

| Klawisz | Akcja |
|---|---|
| **W / S** | jazda do przodu / do tyłu |
| **A / D** | skręt |
| **LPM** | podnoszenie wideł |
| **PPM** | opuszczanie wideł |
| **Mysz** | rozglądanie się |
| **ESC** | pauza |

### Rozgrywka krok po kroku

1. Podjedź do podświetlonej palety. Kamera wideł w rogu ekranu pomaga ustawić widły na wysokości otworów.
2. Wsuń widły pod paletę i podnieś ją (LPM).
3. Zawieź paletę na **żółtą, kreskowaną strefę** przy bramie i opuść ją (PPM).
4. Paleta sama przesunie się do naczepy. Naczepa zapełnia się od najgłębszego miejsca.
5. Po 10 paletach zlecenie jest wykonane. HUD pokazuje postęp i czas.

## Co jest w grze

| | |
|---|---|
| **Magazyn** | hala z 72 regałami w 6 rzędach, brama dokowa z naczepą, strefa pakowania, biuro, oświetlenie hali |
| **Palety** | 36 rodzajów ładunku (kartony, worki, beczki, butle, bloczki…), losowanych przy każdej grze |
| **Wózek** | własny model z Blendera, skrętna tylna oś, dwustopniowy maszt, kolizje wideł i masztu |
| **Dźwięk** | silnik elektryczny zależny od prędkości, pompa hydrauliki, sygnał cofania, odgłosy palet, muzyka |
| **Interfejs** | menu główne z widokiem na magazyn, HUD zlecenia, pauza, ekran powitalny i ikona gry |

## Dla twórców

Projekt jest zrobiony **wyłącznie w Blueprintach** (bez C++). Modele powstały w Blenderze.

### Wymagania

- **Unreal Engine 5.8**
- **Blender**, jeśli chcesz edytować modele
- **Python 3 z Pillow**, do skryptów logo i ikony

### Struktura repozytorium

```
ForkliftSim/                 projekt Unreal Engine (ForkliftSim.uproject)
├── Config/                  ustawienia projektu i pakowania
├── Content/
│   ├── Blueprints/          wózek, paleta, regał, strefa załadunku, GameMode
│   ├── Input/               Enhanced Input (IMC_Forklift, akcje)
│   ├── Maps/                MainMenu, Warehouse
│   ├── Meshes/              wózek, regały, palety, wyposażenie magazynu
│   ├── Audio/               dźwięki i muzyka
│   ├── UI/                  menu główne, HUD, pauza, logo
│   └── Splash/              ekran powitalny
└── SourceArt/               pliki źródłowe
    ├── *.blend              modele wózka, palet i magazynu
    ├── Export/              eksporty FBX
    ├── Audio/               źródła dźwięków (+ skrypty)
    ├── Logo/                logo, emblemat, podgląd splasha
    ├── make_logo.py         generuje logo, ikonę .ico i splash
    ├── apply_icon.py        wstawia ikonę do spakowanego .exe
    └── prepare_models.py    przygotowanie modeli przed eksportem
Docs/                        grafiki do README
```

### Budowanie gry

1. Otwórz `ForkliftSim/ForkliftSim.uproject` w Unreal Engine 5.8.
2. Wybierz **Platforms → Windows → Package Project**. Możesz też spakować grę z wiersza poleceń:

   ```powershell
   & "<UE_5.8>\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="<repo>\ForkliftSim\ForkliftSim.uproject" -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -prereqs -archive -archivedirectory="<repo>\Build" -unattended
   ```

3. Po spakowaniu wstaw ikonę gry do pliku wykonywalnego. Projekt bez C++ używa standardowego `.exe` Unreala, więc trzeba to robić po każdym buildzie:

   ```powershell
   python ForkliftSim\SourceArt\apply_icon.py
   ```

Gotowa gra znajduje się w `Build/Windows/`.

## Autorzy i licencje

- Gra, modele 3D i grafika: **Kuba** ([KubaPocz](https://github.com/KubaPocz)).
- Dźwięki: częściowo generowane proceduralnie, częściowo z [Freesound](https://freesound.org) na licencji **CC0**. Lista źródeł jest w [`SourceArt/Audio/freesound/SOURCES.md`](ForkliftSim/SourceArt/Audio/freesound/SOURCES.md).
- Zbudowano na Unreal® Engine. Unreal® jest znakiem towarowym Epic Games, Inc.

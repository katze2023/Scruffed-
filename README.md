# Scruffed

*[Türkçe özet aşağıda](#türkçe-özet)*

A two-player household comedy: one player is the cat, the other is the owner. The owner has a to-do list. The cat has other plans.

> **scruffed** *(adj.)*: picked up by the back of the neck, usually moments before being given medicine.

## Status

Early prototype, in active development. Right now it is single-player: a cat, a room and 23 things to knock over. It has not been tested inside Unity yet. Models are simple shapes and sounds are generated in code; both are placeholders.

## Planned gameplay

The cat is never told what the owner is up to and has to work it out from what they do. An opened cupboard could mean dinner or nail clippers.

| Mission | The owner wants to | The cat wants to |
|---|---|---|
| Medicine | Hide the pill in the food | Sniff it out and hide |
| Bath | Fill the tub and carry the cat over | Get wet, get slippery, get away |
| Brushing | Brush the safe spots | Resist purring |
| Dinner | Prepare the right food | Demand it, then refuse it |
| Nail trim | Clip every claw | Pull away at the worst moment |

## Getting started

1. Install **Unity 6.3 LTS** through Unity Hub and create a project from the **3D (URP)** template.
2. Copy the contents of this repository's `Assets` folder into your project's `Assets` folder. Alternatively, run `python tools/build_package.py` and import the resulting package.
3. In the top menu, choose **Scruffed > Build Room**.
4. Press **Play**.

## Controls

| Input | Action |
|---|---|
| WASD | Move |
| Shift | Run |
| Space | Jump |
| Left click | Swipe |
| Q | Meow |
| R | Restart |
| Esc | Free the cursor |

## Code overview

Everything lives in `Assets/Scruffed`.

| File | Purpose |
|---|---|
| `Scripts/CatController.cs` | Movement, jumping, swiping and animation, plus the game feel settings |
| `Scripts/CatCamera.cs` | Follow camera |
| `Scripts/CatVoice.cs` | The meow button |
| `Scripts/Toppleable.cs` | Props that fall over and shatter |
| `Scripts/GameManager.cs` | Score, combos and on-screen text |
| `Scripts/SoundSynth.cs` | Placeholder sounds generated in code |
| `Scripts/GameInput.cs` | Keyboard and mouse bindings |
| `Editor/RoomBuilder.cs` | The menu that builds the room and the cat |

## Roadmap

- [x] Playable cat and a room to wreck
- [ ] First test in Unity and movement tuning
- [ ] The owner
- [ ] Two-player networking
- [ ] Medicine mission
- [ ] Dinner, bath, brushing and nail trim missions

---

## Türkçe özet

**Scruffed**, bir oyuncunun kediyi, diğerinin sahibini oynadığı iki kişilik bir ev komedisi. Sahibin yapılacak işleri var, kedinin ise başka planları. Oyunun adı "ensesinden yakalanmış" anlamına geliyor.

**Durum:** Geliştirmenin başındayız. Şimdilik tek kişilik: bir kedi, bir oda ve devrilecek 23 eşya var. Henüz Unity içinde denenmedi. Modeller ve sesler geçici.

**Çalıştırma:** Unity 6.3 LTS ile 3D (URP) şablonunda bir proje aç, bu deponun `Assets` klasörünün içindekileri projenin `Assets` klasörüne kopyala, üst menüden **Scruffed > Build Room**'u seç ve **Play**'e bas.

**Tuşlar:** WASD yürü, Shift koş, Boşluk zıpla, sol tık pati at, Q miyavla, R baştan başla, Esc fareyi bırak.

**Sırada:** Unity'de ilk deneme, sahip karakteri, iki oyunculu bağlantı ve ilaç görevi.

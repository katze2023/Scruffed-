# Scruffed

*[Türkçe özet aşağıda](#türkçe-özet)*

A two-player household comedy: one player is the cat, the other is the owner. The owner has a to-do list. The cat has other plans.

> **scruffed** *(adj.)*: picked up by the back of the neck, usually moments before being given medicine.

![The owner chasing the cat](docs/preview-chase.jpg)
![Caught by the scruff](docs/preview-scruffed.jpg)

*Previews rendered in Blender from the game's own models, materials, poses and HUD code. In-engine screenshots will replace them.*

## Status

Early prototype, in active development. Right now it is single-player: you are the cat, and the computer plays the owner. The game logic has been tested in a simulation outside Unity, but the project has not been run inside Unity yet, so expect some tuning. Sounds are generated in code as placeholders.

## The apartment

![Floor plan](docs/floor-plan.jpg)
![Rooms](docs/preview-rooms.jpg)

A seventh-floor New York apartment of about 1,800 square feet (165 m²): a living room with an open kitchen and breakfast bar, a hall, a bedroom, a cat room with a climbing wall, a study and a bathroom. Exposed brick, steel loft windows with a fire escape, a radiator that never quite works, and water towers across the street. Small cat flaps link the back rooms, so the cat has shortcuts the owner cannot use.

## How it plays

An open-world crime game, except that the city is outside, the world is one apartment and the criminal is a cat.

- **Free roam and missions.** Wander, wreck things, or step into a glowing marker to start a job: *The Vase Job*, *Rude Awakening*, *Breakfast Heist*, *Conference Call*, *Something Is Up* and *Scorched Earth*.
- **Anger stars.** The owner reacts to what he knows. Smash a vase in front of him and he comes after you. Do it out of sight and he only investigates the noise, unless he finds you next to the pieces.
- **A house that gets used.** The owner cooks, watches television, works at his desk, does the laundry and sleeps. While he is asleep he sees nothing and hears little, and getting out of a chair costs him time.
- **Climbing.** Jump at the sisal wall or a curtain to hang on. Curtains give way after a moment, and the owner notices.
- **Hiding.** Sit still behind a curtain, under the bed or in the cardboard castle to vanish. He does check hiding spots. For small crimes, sitting still and looking innocent also works.
- **Getting scruffed.** If he grabs you, mash Space to wriggle free before you lose treats and dignity.
- **Slapstick.** Things you knock over stay on the floor, and he can trip over them while running.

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
3. In the top menu, choose **Scruffed > Build House**. This also adjusts the project's URP shadow distance and anti-aliasing for a small indoor room.
4. Press **Play**.

## Controls

| Input | Action |
|---|---|
| WASD | Move |
| Shift | Run (uses stamina) |
| Space | Jump, leap off a wall, or wriggle when caught |
| W / S on a wall | Climb up and down |
| Left click | Swipe |
| Q | Meow |
| R | Restart |
| Esc | Free the cursor |

## Code overview

Everything lives in `Assets/Scruffed`.

| File | Purpose |
|---|---|
| `Scripts/CatController.cs` | Movement, jumping and swiping, plus the game feel settings |
| `Scripts/OwnerBrain.cs` | The owner: sight, hearing, anger, chasing, searching and grabbing |
| `Scripts/PathGrid.cs` | Path finding around the furniture |
| `Scripts/Chore.cs` | What the owner does around the house, and where he sits or lies down |
| `Scripts/HidingSpot.cs` | Places where a still cat cannot be seen |
| `Scripts/ClimbSurface.cs` | Curtains and walls that claws can hold on to |
| `Scripts/MissionDirector.cs` | Missions, markers and time limits |
| `Scripts/BoneRig.cs`, `CatRig.cs`, `OwnerRig.cs` | Character animation written in code |
| `Scripts/CatCamera.cs` | Follow camera |
| `Scripts/CatVoice.cs` | The meow button |
| `Scripts/Toppleable.cs` | Props that fall over and shatter |
| `Scripts/GameManager.cs` | Treats, combos, messages and slow motion |
| `Scripts/Hud.cs` | Map, stars, mission text, subtitles and banners |
| `Scripts/SoundSynth.cs` | Placeholder sounds generated in code |
| `Scripts/CityAmbience.cs`, `Spin.cs` | Distant traffic, and the ceiling fan |
| `Scripts/GameInput.cs` | Keyboard and mouse bindings |
| `Editor/RoomBuilder.cs` | The menu that builds everything, plus materials, the cat and the owner |
| `Editor/RoomBuilder.House.cs` | The floor plan: furniture, lights, props, chores, hiding spots and climbing surfaces |
| `Data/*.txt` | Collision boxes, written by `tools/art/make_house.py` |
| `Editor/Urp/UrpLook.cs` | Tone mapping, bloom and other image settings |

### Art

Every model and texture is original and generated by the scripts in `tools/art`, so any of them can be changed and rebuilt:

```
pip install bpy numpy opencv-python scikit-image pillow
python tools/art/make_textures.py
python tools/art/make_models.py
python tools/art/make_house.py   # also runs make_american.py
python tools/art/make_cat.py
python tools/art/make_owner.py
```

### Testing without Unity

`tools/test/run.sh` compiles the game against a small stand-in for Unity, builds the house and plays ten minutes against the real owner AI. `tools/test/check_layout.py` then looks for props that overlap or float. It checks the logic, not the look, and does not replace a run in the editor. `tools/test/preview.py` renders the result in Blender.

## Roadmap

- [x] Playable cat and a room to wreck
- [x] Realistic models, materials and lighting
- [ ] First test in Unity and movement tuning
- [x] The owner, anger stars, hiding and the first missions
- [x] A New York apartment, with a cat that climbs and an owner who uses the furniture
- [ ] Two-player networking
- [ ] Second player as the owner, with a full medicine mission
- [ ] Dinner, bath, brushing and nail trim missions

---

## Türkçe özet

**Scruffed**, bir oyuncunun kediyi, diğerinin sahibini oynadığı iki kişilik bir ev komedisi. Sahibin yapılacak işleri var, kedinin ise başka planları. Oyunun adı "ensesinden yakalanmış" anlamına geliyor.

**Nasıl oynanıyor:** Açık dünya suç oyunu gibi, ama dünya tek bir ev, suçlu da bir kedi. Ev, New York'ta yedinci katta bir apartman dairesi: tuğla duvarlar, çelik çerçeveli pencereler, yangın merdiveni, dışarıda su kuleleri ve şehir silueti. Amerikan mutfaklı büyük bir salon, koridor, yatak odası, tırmanma duvarlı kedi odası, çalışma odası ve banyo var. Kedi perdelere ve sisal duvara tırmanabiliyor, odalar arasındaki küçük kedi geçitlerini kullanabiliyor. Sahip yemek yapıyor, televizyon izliyor, çalışıyor ve uyuyor; uyurken görmüyor ve az duyuyor. Serbestçe dolaş, ortalığı dağıt ya da parlayan işarete girip görev başlat. Sahip gördüğüne ve anladığına göre kızar: gözünün önünde vazo kırarsan kovalar, görmediyse yalnızca sesi araştırır. Perde arkasında kıpırdamadan durursan saklanırsın. Yakalanırsan Boşluk tuşuna hızla basarak kurtulmaya çalış.

**Durum:** Geliştirmenin başındayız. Şimdilik tek kişilik: kediyi sen, sahibi bilgisayar oynuyor. Oyun mantığı Unity dışında bir simülasyonla denendi, ama proje henüz Unity içinde çalıştırılmadı. Sesler geçici. Yukarıdaki görseller Blender önizlemesidir. Bütün modeller ve dokular bu proje için `tools/art` içindeki kodlarla üretildi.

**Çalıştırma:** Unity 6.3 LTS ile 3D (URP) şablonunda bir proje aç, bu deponun `Assets` klasörünün içindekileri projenin `Assets` klasörüne kopyala, üst menüden **Scruffed > Build House**'u seç ve **Play**'e bas.

**Tuşlar:** WASD yürü, Shift koş, Boşluk zıpla, sol tık pati at, Q miyavla, R baştan başla, Esc fareyi bırak.

**Sırada:** Unity'de ilk deneme, ardından sahibi ikinci bir oyuncunun yönetmesi ve çevrim içi bağlantı.

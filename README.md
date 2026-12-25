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

![Floor plan with room sizes](docs/floor-plan-drawing.png)
![The same plan in 3D, seen from above](docs/floor-plan.jpg)
![Rooms](docs/preview-rooms.jpg)

Apartment 7C is a prewar New York "classic seven" after a modern renovation: 1,666 square feet (155 m²) of rooms on the seventh floor. The bones follow real floor plans. The front door opens into a gallery, the living room and bedrooms face the street, the bathrooms share one stack of pipes and the quiet rooms look out on a light court. The renovation opened the kitchen up to the living room, put the study behind steel and glass and turned one closet over to the cat.

| Room | Apartment 7C | [Two real apartments](https://www.brownstoner.com/real-estate-market/classic-six-apartment-nyc-brooklyn-eastern-parkway-definition-features/) |
|---|---|---|
| Living room | 24'11" × 15'5" | 21'2" × 13'7", 26' × 13' |
| Kitchen and dining | 17'8" × 20'11" | two rooms: 18'10" × 14'1" and 19'3" × 6'7", 20'10" × 12'2" and 22'7" × 6'10" |
| Primary bedroom | 15'1" × 15'5" | 16'7" × 11'8", 17'7" × 15'2" |
| Second bedroom (cat room) | 12'2" × 13'2" | 14'7" × 11'7", 14'3" × 12' |
| Gallery | 6'11" × 17'0" | 6'10" × 20'11", 9'4" × 12'5" |

The plan lives in [`tools/art/plan.py`](tools/art/plan.py). The walls, the collision boxes, the map in the corner of the screen and the drawing above all come from that one file, and `tools/test/check_plan.py` checks it against New York room size and daylight rules and common kitchen planning distances.

Three cat flaps link the back rooms, so the cat has shortcuts the owner cannot use.

## The cat

![The cat: at ease, sitting, stretching and not amused](docs/cat.jpg)

Four kilos, black and white, one freckle on the nose. The body follows real measurements (24 cm at the shoulder), with shoulder blades that slide under the skin, hocks that bend the right way and pupils that open when things get interesting. The fur grows in sixteen layers plus 15,000 guard hairs, and all of it stands up when somebody drops a pan.

![Movement: walk, trot, gallop, sneaking, hissing, and the owner discovering that socks are slippery](docs/movement.gif)

The paws stay where they are planted, and the order in which they land comes from real cats. Every move comes from the game's own code, but the picture was drawn in Blender. It is not a recording of the game.

## The owner

![The owner: calm, surprised and at the end of his patience](docs/owner.jpg)

Thirty-six, works from home, boss of nobody. He has a real body under real clothes: the T-shirt and joggers were draped on him with a cloth simulation, every eyebrow hair follows his expression, and the cat has already left its mark on his forearms, his clothes and his left sock.

## How it plays

An open-world crime game, except that the city is outside, the world is one apartment and the criminal is a cat.

- **Free roam and missions.** Wander, wreck things, or step into a glowing marker to start a job: *The Vase Job*, *Rude Awakening*, *Breakfast Heist*, *Conference Call*, *Something Is Up* and *Scorched Earth*.
- **An owner with a body.** He notices with his eyes first, then his head, then the rest of him, and a sneaking cat takes him twice as long. He reaches for the cat with both hands, runs out of breath, slides through corners in his socks and sometimes ends up on the floor, face first or the other way around.
- **Anger stars.** The owner reacts to what he knows. Smash a vase in front of him and he comes after you. Do it out of sight and he only investigates the noise, unless he finds you next to the pieces.
- **A house that gets used.** The owner cooks, watches television, works at his desk, does the laundry and sleeps. While he is asleep he sees nothing and hears little, and getting out of a chair costs him time.
- **Cat physics.** Paws are planted on the floor and the body moves over them: a walk, a trot and a gallop with the footfalls of a real cat. Running on varnished oak means claws that spin before the cat moves, slides through corners and the occasional wall. Rugs give grip and swallow the noise.
- **Being heard.** A gallop carries through the house and gives away where you are, even at night. Sneaking is silent.
- **Climbing.** Jump at the sisal wall or a curtain to hang on. Curtains give way after a moment, and the owner notices.
- **Hiding.** Sit still behind a curtain, under the shirts in the dressing room, next to the washing machine or in the cardboard castle to vanish. He does check hiding spots, and he can see you through glass doors. For small crimes, sitting still and looking innocent also works.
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
3. In the top menu, choose **Scruffed > Build House**. This also adjusts the project's URP shadow distance, anti-aliasing and rendering path (Forward+) for an indoor scene with many lamps.
4. Press **Play**.

## Controls

| Input | Action |
|---|---|
| WASD | Move |
| Shift | Run (uses stamina, and wooden floors are slippery) |
| C | Sneak: slow, low and silent |
| Space | Jump, leap off a wall, or wriggle when caught |
| W / S on a wall | Climb up and down |
| Left click | Swipe |
| Q | Meow, or hiss at an angry owner who comes too close |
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
| `Scripts/HidingSpot.cs`, `SoftFloor.cs` | Places where a still cat cannot be seen, and rugs where a running one cannot be heard |
| `Scripts/ClimbSurface.cs` | Curtains and walls that claws can hold on to |
| `Scripts/MissionDirector.cs` | Missions, markers and time limits |
| `Scripts/BoneRig.cs`, `CatRig.cs`, `OwnerRig.cs` | Character animation written in code: planted feet, reaching hands, faces, fur and tail |
| `Scripts/OwnerVoice.cs` | His voice, one mumbled syllable at a time, with matching lips |
| `Scripts/CatCamera.cs` | Follow camera |
| `Scripts/CatVoice.cs` | The meow button, hissing and claws on wood |
| `Scripts/Toppleable.cs` | Props that fall over and shatter |
| `Scripts/GameManager.cs` | Treats, combos, messages and slow motion |
| `Scripts/Hud.cs` | Map, stars, mission text, subtitles and banners |
| `Scripts/SoundSynth.cs` | Placeholder sounds generated in code |
| `Scripts/CityAmbience.cs`, `Spin.cs`, `Flicker.cs` | Distant traffic, the ceiling fan and the fire |
| `Scripts/GameInput.cs` | Keyboard and mouse bindings |
| `Editor/RoomBuilder.cs` | The menu that builds everything, plus materials |
| `Editor/RoomBuilder.Characters.cs` | The cat, the owner and what they are made of |
| `Editor/RoomBuilder.House.cs` | Where everything stands: furniture, lights, props, chores, hiding spots and climbing surfaces |
| `Data/*.txt` | Walls, rooms, doors and collision boxes, written by `tools/art/make_house.py` |
| `Editor/Urp/UrpLook.cs` | Tone mapping, bloom and other image settings |

### Art

Models and textures are generated by the scripts in `tools/art`, so any of them can be changed and rebuilt. Everything is original except the starting point of the owner's body, see [Credits](#credits).

```
pip install bpy numpy scipy opencv-python scikit-image pillow cairocffi
python tools/art/make_textures.py
python tools/art/make_models.py
python tools/art/make_house.py               # shell, city, kitchen and furniture, or only the parts you name
python tools/art/make_cat.py
python tools/art/make_owner.py               # body, clothes, hair and skin
python tools/art/draw_plan.py --furnished    # the floor plan drawing
```

### Credits

The owner's body and facial expressions start from the [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh and morph targets, which their authors released into the public domain (CC0). `tools/art/import_human.py` turns them into this particular man. His skin, hair, eyes and clothes are made here.

### Testing without Unity

`tools/test/run.sh` compiles the game against a small stand-in for Unity, builds the house and plays ten minutes against the real owner AI. `tools/test/ApiCheck` compares every Unity call in the code with the C# source that Unity publishes for reference (6.3, Input System and URP), so a wrong or outdated call shows up before the editor is opened. `tools/test/check_plan.py` checks the floor plan itself, and `tools/test/check_layout.py` looks for props that overlap or float. It checks the logic, not the look, and does not replace a run in the editor. `tools/test/preview.py` renders the result in Blender. `tools/test/Clips.cs` acts out short scenes with the real controllers, and `tools/test/flipbook.py` draws them as contact sheets to check every step of a movement. `tools/test/film.py` turns them into the animation above.

## Roadmap

- [x] Playable cat and a room to wreck
- [x] Realistic models, materials and lighting
- [ ] First test in Unity and movement tuning
- [x] The owner, anger stars, hiding and the first missions
- [x] A New York apartment, with a cat that climbs and an owner who uses the furniture
- [x] A floor plan based on real apartments
- [x] A realistic cat and owner that move, look and react like the real thing
- [ ] Two-player networking
- [ ] Second player as the owner, with a full medicine mission
- [ ] Dinner, bath, brushing and nail trim missions

---

## Türkçe özet

**Scruffed**, bir oyuncunun kediyi, diğerinin sahibini oynadığı iki kişilik bir ev komedisi. Sahibin yapılacak işleri var, kedinin ise başka planları. Oyunun adı "ensesinden yakalanmış" anlamına geliyor.

**Nasıl oynanıyor:** Açık dünya suç oyunu gibi, ama dünya tek bir ev, suçlu da bir kedi. Ev, New York'ta yedinci katta bir apartman dairesi. Kedi perdelere ve sisal duvara tırmanabiliyor, odalar arasındaki küçük kedi geçitlerini kullanabiliyor. Sahip yemek yapıyor, televizyon izliyor, çalışıyor ve uyuyor; uyurken görmüyor ve az duyuyor. Serbestçe dolaş, ortalığı dağıt ya da parlayan işarete girip görev başlat. Sahip seni önce gözüyle, sonra başıyla, sonra bütün bedeniyle fark eder; sessizce yürürsen iki kat geç. Koşarken nefesi kesilir, çoraplarıyla parkede kayar, bazen de yeri boylar. Gördüğüne ve anladığına göre kızar: gözünün önünde vazo kırarsan kovalar, görmediyse yalnızca sesi araştırır. Perde arkasında ya da dolaptaki gömleklerin altında kıpırdamadan durursan saklanırsın. Parkede koşan kedi kayar ve sesi bütün evde duyulur; halılar hem tutunma sağlar hem sesi keser. Yakalanırsan Boşluk tuşuna hızla basarak kurtulmaya çalış.

**Ev:** 7C numaralı daire, savaş öncesinden kalma üç yatak odalı bir New York dairesinin ("classic seven") modern tadilat görmüş hali; odaların toplamı 155 m². Düzeni gerçek kat planlarına dayanıyor: kapı bir antreye açılıyor, salon ve yatak odaları sokağa bakıyor, banyolar aynı su tesisatını paylaşıyor, sakin odalar iç avluya bakıyor. Tadilatta mutfak salona açılmış, çalışma odası çelik ve cam bir bölmenin arkasına alınmış, bir dolap da kediye verilmiş. Plan `tools/art/plan.py` dosyasında; duvarlar, çarpışma kutuları, oyundaki harita ve yukarıdaki çizim aynı dosyadan üretiliyor.

**Kedi:** Dört kilo, siyah beyaz, burnunda bir çil var. Ölçüleri gerçek kedilerden alındı. Patileri bastığı yerde kalıyor; yürüyüşü, tırısı ve dörtnalası gerçek kedi adımlarını izliyor. Boş kalınca oturuyor, yalanıyor, geriniyor; korkunca bütün tüyleri kabarıyor.

**Sahip:** Otuz altı yaşında, evden çalışıyor, kimsenin patronu değil. Tişörtü ve eşofmanı kumaş simülasyonuyla üzerine giydirildi, kaşlarındaki her kıl mimiklerini izliyor; kollarındaki tırmıklar, kıyafetindeki tüyler ve sol çorabındaki delik kediden hatıra.

**Durum:** Geliştirmenin başındayız. Şimdilik tek kişilik: kediyi sen, sahibi bilgisayar oynuyor. Oyun mantığı Unity dışında bir simülasyonla denendi, ama proje henüz Unity içinde çalıştırılmadı. Sesler geçici. Yukarıdaki görseller Blender önizlemesidir. Modeller ve dokular `tools/art` içindeki kodlarla üretildi; yalnızca sahibin bedeni, kamu malı (CC0) MakeHuman modelinden yola çıkılarak yapıldı.

**Çalıştırma:** Unity 6.3 LTS ile 3D (URP) şablonunda bir proje aç, bu deponun `Assets` klasörünün içindekileri projenin `Assets` klasörüne kopyala, üst menüden **Scruffed > Build House**'u seç ve **Play**'e bas.

**Tuşlar:** WASD yürü, Shift koş, C sessizce yürü, Boşluk zıpla, sol tık pati at, Q miyavla (kızgın sahip yaklaşınca tısla), R baştan başla, Esc fareyi bırak.

**Sırada:** Unity'de ilk deneme, ardından sahibi ikinci bir oyuncunun yönetmesi ve çevrim içi bağlantı.

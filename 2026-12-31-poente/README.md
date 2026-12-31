# Poente

It is 5:42 pm in the summer of 1986. Enter the living room or start in the
street. The door beside the television leads outside. Across two rows of
gardens are four homes, each with one furnished room. Look for number 21
(the living room), 22 (the dining room), 23 (the library) and 24 (the studio).

![Evening light through the blinds](public/cover.jpg)

## Run in the browser

Use Node.js 24 and npm. Run these commands in this directory.

```sh
npm ci
npm run dev
```

Open the localhost URL in a recent browser with hardware acceleration.
Choose **Entrar na sala** or **Começar na rua**. Three.js uses WebGPU on HTTPS or localhost when
available and falls back to WebGL 2. The first visit loads about 28 MB,
including the furniture, light data, art and font, from the same server.

| Action | Desktop | Touch |
| --- | --- | --- |
| Walk | W A S D | Left stick |
| Look | Mouse, drag or arrow keys | Drag on the right |
| Use a nearby door, TV or lamp | E or left click while the mouse is captured | Tap the action prompt |
| Run | Hold Shift while walking | — |
| Flashlight | T | Flashlight button |
| Reading lamp | L | Lamp button |
| Pause | Escape | Pause button |
| Return to the entrance | R | Reload |
| Full screen | F | Expand button where supported |

## Check and build

```sh
npm test
npm run build
npm exec vite preview
```

The tests check walking speed, collisions, the route through all four
doors, actions and the baked lighting data. Open the preview, walk to the
door and face it until **Abrir porta** appears. Open it, step onto the
path, turn and close it. Walk through a gap in the fence and cross the
street. Visit the opposite house and turn off its reading lamp. The doors,
lamps and TV keep their state while you explore. Reloading resets them.
Serve the contents of `dist/` from any subdirectory.

![House 22 and the path to its front door](art/street.jpg)

## Light and geometry

`src/block.js` defines the plots, hinges and interaction state. Each plot
uses local coordinates in metres. The renderer and collision checks rotate
the far side of the street by half a turn. Doors swing away from the visitor.
A moving door waits if a visitor blocks its path. The street is bounded by
low masonry walls. The distant landscape is a panorama.

`src/room.js` groups static geometry by material. `src/street.js` builds
the facades, gardens, fences and road and instances the vegetation. The
30 local models use Meshopt compression and WebP textures. The jacarandas
use simplified branches and clusters of leaves sampled from the canopy.

Each `public/light*.bin` stores indirect light in RGB and a lamp contribution
in the fourth channel, in mesh and vertex order. The ray pass samples both
windows and two diffuse bounces with surface colour and local occlusion.
The fixed late sun uses a tighter shadow projection in each room. A second
shadow map follows the flashlight. The window glint, daylight through an
open door and sunlit dust in the air are approximations. The TV displays
a test pattern and casts a pool of light.

After changing geometry, model order or lighting, regenerate the light file
before building. This optional step uses Python 3.12 and Embree on x86-64.

```sh
python3 -m venv .bake/env
.bake/env/bin/pip install numpy==2.3.5 scipy==1.17.0 embreex==4.4.0.post1
node tools/geometry.js
for id in 0 1 2 3; do .bake/env/bin/python tools/light.py "$id"; done
```

## Sources

The following models, materials and panorama are [CC0](https://polyhaven.com/license).

| Poly Haven asset | Artist |
| --- | --- |
| [American Walnut Veneer](https://polyhaven.com/a/american_walnut_veneer) | Jenelle van Heerden |
| [Antique Ceramic Vase 01](https://polyhaven.com/a/antique_ceramic_vase_01) | James Ray Cock |
| [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel |
| [Book Encyclopedia Set 01](https://polyhaven.com/a/book_encyclopedia_set_01) | John Malcolm |
| [Boombox](https://polyhaven.com/a/boombox) | Thomas Paul Mouilleron |
| [Brick Wall 005](https://polyhaven.com/a/brick_wall_005) | Dario Barresi, Dimitrios Savva |
| [Camera 01](https://polyhaven.com/a/Camera_01) | Rajil Jose Macatangay |
| [Chess Set](https://polyhaven.com/a/chess_set) | Riley Queen |
| [Clay Roof Tiles 02](https://polyhaven.com/a/clay_roof_tiles_02) | Amal Kumar |
| [Coffee Table Round 01](https://polyhaven.com/a/coffee_table_round_01) | Ulan Cabanilla |
| [Concrete Pavement 02](https://polyhaven.com/a/concrete_pavement_02) | Charlotte Baglioni |
| [Evening Meadow](https://polyhaven.com/a/evening_meadow) | Alexander Scholten |
| [Fern 02](https://polyhaven.com/a/fern_02) | Rob Tuytel, Rico Cilliers |
| [Flower Empodium](https://polyhaven.com/a/flower_empodium) | Jenelle van Heerden, Rico Cilliers |
| [Grass Ground](https://polyhaven.com/a/grass_ground) | Charlotte Baglioni |
| [Herringbone Parquet](https://polyhaven.com/a/herringbone_parquet) | Jenelle van Heerden, Sergej Majboroda |
| [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree) | Rob Tuytel, Rico Cilliers |
| [Mid Century Lounge Chair](https://polyhaven.com/a/mid_century_lounge_chair) | Kuutti Siitonen |
| [Painted Wooden Cabinet](https://polyhaven.com/a/painted_wooden_cabinet) | Kirill Sannikov |
| [Painted Wooden Chair 01](https://polyhaven.com/a/painted_wooden_chair_01) | Kuutti Siitonen |
| [Painted Wooden Table](https://polyhaven.com/a/painted_wooden_table) | Kirill Sannikov |
| [Potted Plant 01](https://polyhaven.com/a/potted_plant_01) | Rico Cilliers |
| [Potted Plant 02](https://polyhaven.com/a/potted_plant_02) | Rico Cilliers |
| [Potted Plant 04](https://polyhaven.com/a/potted_plant_04) | James Ray Cock |
| [Rockingchair 01](https://polyhaven.com/a/Rockingchair_01) | Jorge Camacho |
| [Shrub 02](https://polyhaven.com/a/shrub_02) | Rico Cilliers |
| [Side Table 01](https://polyhaven.com/a/side_table_01) | James Ray Cock |
| [Sofa 02](https://polyhaven.com/a/sofa_02) | Kirill Sannikov |
| [Television 02](https://polyhaven.com/a/television_02) | Benny Weimer |
| [Throw Pillows 01](https://polyhaven.com/a/throw_pillows_01) | Serhii Khromov |
| [Vintage Day Bed](https://polyhaven.com/a/vintage_day_bed) | Aron Łyczek |
| [Vintage Grandfather Clock 01](https://polyhaven.com/a/vintage_grandfather_clock_01) | Yann Kervran, James Ray Cock |
| [Vintage Oil Lamp](https://polyhaven.com/a/vintage_oil_lamp) | Monsta3D |
| [Vintage Suitcase](https://polyhaven.com/a/vintage_suitcase) | Maximilian Schuster |
| [Vintage Wooden Drawer 01](https://polyhaven.com/a/vintage_wooden_drawer_01) | James Ray Cock |
| [White Plaster 02](https://polyhaven.com/a/white_plaster_02) | Rob Tuytel |
| [Wine Bottles 01](https://polyhaven.com/a/wine_bottles_01) | Rico Cilliers, Jurita Burger |
| [Wooden Bookshelf Worn](https://polyhaven.com/a/wooden_bookshelf_worn) | Ulan Cabanilla |
| [Wooden Table 01](https://polyhaven.com/a/WoodenTable_01) | Ethan Place |

The Metropolitan Museum of Art provides the public domain images below
through [Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access).

- [Stage Fort across Gloucester Harbor](https://www.metmuseum.org/art/collection/search/11396) by Fitz Henry Lane
- [The Mountain Ford](https://www.metmuseum.org/art/collection/search/10496) by Thomas Cole
- [River Scene](https://www.metmuseum.org/art/collection/search/10796) by Asher Brown Durand
- [‘Lotto’ Carpet](https://www.metmuseum.org/art/collection/search/445297), cropped and rotated for the floor

Instrument Serif uses the [SIL Open Font License](public/OFL.txt).
Three.js and the bundled meshoptimizer decoder use the [MIT license](public/MIT.txt).

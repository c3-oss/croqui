# Poente

It is 5:42 pm in the summer of 1986. Enter the living room or start in the
street, Rua dos Jacarandás. Eight homes open onto it, and each has one
furnished room. To the west the street ends at a lookout over the valley and
the setting sun. To the east it crosses the lane of the chapel and reaches a
square with a bandstand, under jacarandas in bloom.

| North side | South side |
| --- | --- |
| 19, the bedroom | 20, the kitchen |
| 21, the living room | 22, the dining room |
| 23, the library | 24, the studio |
| 25, the music room | 26, the corner shop |

![Evening light through the blinds](public/cover.jpg)

## Run in the browser

Use Node.js 24 and npm. Run these commands in this directory.

```sh
npm ci
npm run dev
```

Open the localhost URL in a recent browser with hardware acceleration.
The opening screen shows the current step and a progress bar. The first visit
loads about 37 MB of models, light data, textures, code and type from the same
server. The percentage tracks completed work across stages. Compiling materials
and drawing the first frames can take longer than the download, especially on
software renderers. **Tentar novamente** reloads the page if this fails.

Choose **Entrar na sala** or **Começar na rua**. Three.js uses WebGPU on HTTPS
or localhost when available and falls back to WebGL 2. The renderer lowers
resolution in steps when the average frame takes more than 36 ms. It keeps a
steady 30 fps image sharp and restores detail after four fast groups of 32 frames.

| Action | Desktop | Touch |
| --- | --- | --- |
| Walk | W A S D | Left stick |
| Look | Mouse, drag or arrow keys | Drag on the right |
| Use a nearby door, TV, lamp or bench | E or left click while the mouse is captured | Tap the action prompt |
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

The tests check walking speed, collisions, the route through all eight doors,
the walk from the lookout to the bandstand and the chapel lane, the edges of
the town, the benches, actions, exposure, baked lighting, sightlines, grass
placement and shadow updates. Open the preview, walk to the door and face it
until **Abrir porta** appears. Open it, step onto
the path, turn and close it. Walk through a gap in the fence and cross the
street. Visit the opposite house and turn off its reading lamp. Walk towards
the sun and sit on a bench at the lookout. Then follow the street to the square
and climb the steps of the bandstand. The doors, lamps and TV keep their state
while you explore. Reloading resets them. Serve the contents of `dist/` from any
subdirectory.

To check the first exit, start a fresh browser session. Wait at the menu until
the buttons appear. Record a performance trace as you turn towards the door,
open it, walk into the street and look both ways. Walk back in and repeat.
Compare the two crossings at the threshold. The first one should use the same
programs and textures as the second. Check that no additional assets load on
the way out.

Check the first frame after **Começar na rua** and after **R** for streaks from
the previous view. In the square, look down at the grass by a bench. The tips
should sway while the ground stays still. Turn slowly between the jacarandas
and the open sky. Watch for jumps in brightness and trails along the branches.

![House 22 and the path to its front door](art/street.jpg)

![The lookout and the sun above the mountains](art/lookout.jpg)

![The bandstand and the chapel across the square](art/square.jpg)

## Light and geometry

`src/block.js` holds the plan of the town: plots, paths, trees, benches, walls
and the height of the ground. Each plot uses local coordinates in metres. The
renderer and collision checks rotate the south side of the street by half a
turn. Doors swing away from the visitor. A moving door waits if a visitor
blocks its path. The visitor stays inside the overlapping rectangles in
`areas`. The houses around the square, the chapel and the valley are scenery.

| File | What it builds |
| --- | --- |
| `src/room.js`, `src/wallpaper.js` | The eight interiors, walnut panelling and a repeating floral print |
| `src/street.js` | Facades, louvres, gutters, tiled roofs, gardens, fences and wires |
| `src/windows.js` | Sightlines through the front window, garden window and open door |
| `src/square.js` | Benches, lampposts, bandstand, lookout, chapel and townhouses |
| `src/ground.js` | Terrain, asphalt, setts, mosaic paving, kerbs, beds and petals |
| `src/plants.js` | Crowns, flowers, shrubs, grass and wind |
| `src/sky.js` | Sky, clouds, mountains and haze |
| `src/ambient.js` | The grid of light probes that lights the town |
| `src/materials.js` | Weathered plaster, paving, wood and window glass |
| `src/sun.js`, `src/effects.js` | Sun shadows, room reflections, shafts of light, dust and the TV |

The 33 local models use Meshopt compression and WebP textures. The crowns of
the jacarandas are rebuilt from the leaves of the scan, and their flowers are
drawn in code. Light passes through the leaves. Each crown has its own bounds.
Grass grows in fixed 4 m patches on the lawns and fades within 8.5 m of the
visitor. A room stays visible around its doorway. Farther away, its furnishings
draw only when a window or open door can be seen.

Before the visitor enters, `src/render.js` compiles the materials against the
same render targets as the walk, including objects outside the starting view.
A small frame runs the whole pipeline and uploads the geometry and textures.
The renderer restores visibility, refreshes shadows and waits for the first
two full frames. During a walk, a swinging door updates the closest shadow
map every frame and the street map when the door stops.

Each `public/light*.bin` stores indirect light in RGB and a lamp contribution
in the fourth channel, in mesh and vertex order. The ray pass samples both
windows and four diffuse bounces with surface colour and local occlusion.
Near a reading lamp the shader brightens the light through the two rims of
the shade and softens the light through the fabric.

Outdoors, `public/ambient.bin` holds a grid of 97,280 light probes over the
town, 75 cm apart and closer together near the ground. Each one stores the
light that arrives from the sky and from sunlit walls, paving and trees after
three bounces, how that light leans, and the open share of the sky.
The bake also traces visibility to porch lights and street lamps. Their
warm light reaches nearby surfaces and bounces with the daylight.
`src/ambient.js` reads the grid for every surface, so a wall takes the
colour of what stands before it and the inside of a crown falls into shade.

`src/render.js` then treats the frame as a photograph.

| Step | What it does |
| --- | --- |
| Sun | Three nested shadow maps follow the visitor. Another follows the flashlight |
| Contact | Ambient occlusion, and reflections on varnish, tiles and stone of what the picture shows |
| Air | Haze in the valley, light broken up by the window frame and blinds, and dust in the beams |
| Exposure | Exposure follows the light around the visitor and stays steady when turning in place |
| Lens | Temporal antialiasing with smaller sample offsets at rest, sharpening, motion blur, colour fringes and darker corners |
| Film | Bloom that turns red around the highlights, a contrast curve, AgX tones and fine, fixed grain |

The reflection of the windows and the lamp on furniture and daylight through an
open door are approximations. Motion blur stays off for visitors who ask their
system for reduced motion. The TV displays a test pattern and casts a pool of
light.

After changing geometry, model order or lighting, regenerate the light files
before building. This optional step uses Python 3.13 and Embree on x86-64.
`tools/ambient.py` takes about a minute on four cores. It reads `tools/sky.bin`,
a small panorama in linear light. After changing the sky, run
`poente.sky(poente.view)` in the console of the development server and replace
that file. `tools/stones.py` draws the mosaic, setts and cement tiles in
`public/surfaces/`.

```sh
python3 -m venv .bake/env
.bake/env/bin/pip install numpy==2.6.0 scipy==1.18.1 embreex==4.4.0.post1 pillow==13.0.0
node tools/geometry.js
for id in 0 1 2 3 4 5 6 7; do .bake/env/bin/python tools/light.py "$id"; done
node tools/town.js
.bake/env/bin/python tools/ambient.py
.bake/env/bin/python tools/stones.py
```

## Sources

The following models and materials are [CC0](https://polyhaven.com/license).

| Poly Haven asset | Artist |
| --- | --- |
| [American Walnut Veneer](https://polyhaven.com/a/american_walnut_veneer) | Jenelle van Heerden |
| [Antique Ceramic Vase 01](https://polyhaven.com/a/antique_ceramic_vase_01) | James Ray Cock |
| [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel |
| [Book Encyclopedia Set 01](https://polyhaven.com/a/book_encyclopedia_set_01) | John Malcolm |
| [Boombox](https://polyhaven.com/a/boombox) | Thomas Paul Mouilleron |
| [Brick Wall 005](https://polyhaven.com/a/brick_wall_005) | Dario Barresi, Dimitrios Savva |
| [Camera 01](https://polyhaven.com/a/Camera_01) | Rajil Jose Macatangay |
| [Ceiling Fan](https://polyhaven.com/a/ceiling_fan) | Ulan Cabanilla |
| [Chess Set](https://polyhaven.com/a/chess_set) | Riley Queen |
| [Clay Roof Tiles 02](https://polyhaven.com/a/clay_roof_tiles_02) | Amal Kumar |
| [Coffee Table Round 01](https://polyhaven.com/a/coffee_table_round_01) | Ulan Cabanilla |
| [Concrete Pavement 02](https://polyhaven.com/a/concrete_pavement_02) | Charlotte Baglioni |
| [Electric Stove](https://polyhaven.com/a/electric_stove) | Kuutti Siitonen |
| [Fern 02](https://polyhaven.com/a/fern_02) | Rob Tuytel, Rico Cilliers |
| [Flower Empodium](https://polyhaven.com/a/flower_empodium) | Jenelle van Heerden, Rico Cilliers |
| [Grass Ground](https://polyhaven.com/a/grass_ground) | Charlotte Baglioni |
| [Herringbone Parquet](https://polyhaven.com/a/herringbone_parquet) | Jenelle van Heerden, Sergej Majboroda |
| [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree) | Rob Tuytel, Rico Cilliers |
| [Mid Century Lounge Chair](https://polyhaven.com/a/mid_century_lounge_chair) | Kuutti Siitonen |
| [Painted Wooden Cabinet](https://polyhaven.com/a/painted_wooden_cabinet) | Kirill Sannikov |
| [Painted Wooden Chair 01](https://polyhaven.com/a/painted_wooden_chair_01) | Kuutti Siitonen |
| [Painted Wooden Table](https://polyhaven.com/a/painted_wooden_table) | Kirill Sannikov |
| [Pot Enamel 01](https://polyhaven.com/a/pot_enamel_01) | Kuutti Siitonen |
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

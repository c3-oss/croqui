# Poente

Walk into a living room at 5:42 pm in the summer of 1986. Look through the
blinds, lean in over the chessboard or turn off the reading lamp and watch
its reflection disappear from the wall.

![Light through the blinds, a chess set and a sofa](public/cover.jpg)

## Run in the browser

Use Node.js 24 and npm. Run these commands in this directory.

```sh
npm ci
npm run dev
```

Open the localhost URL in a recent browser with hardware acceleration.
Choose **Entrar na sala**. Three.js uses WebGPU on HTTPS or localhost when
available and falls back to WebGL 2. The first visit loads about 15 MB,
including the furniture, light data, art and font, from the same server.

| Action | Desktop | Touch |
| --- | --- | --- |
| Walk | W A S D | Left stick |
| Look | Mouse, drag or arrow keys | Drag on the right |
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

The tests check walking speed, collision response and the bundled models.
Open the preview, walk toward the table, slide around the chair, turn to face
the TV and switch the lamp off and on. Pause and continue from the same spot.
The contents of `dist/` can be served from any subdirectory.

## Light and geometry

`src/room.js` builds the interior in metres. It groups static geometry by
material and expands the quantized meshes before applying their transforms.
The 12 Poly Haven models use Meshopt compression and WebP textures.

`public/light.bin` holds sky and diffuse bounce in RGB and the reading lamp
in the fourth channel, in mesh and vertex order. A CPU ray pass samples the
window, the light reflected from nearby surfaces and the visibility of the
lamp. The browser adds directional sunlight, filtered shadows, bloom, grain
and tone mapping. The view outside is a panorama. The sun and the furniture
stay fixed.

After changing geometry, model order or lighting, regenerate the light file
before building. This optional step uses Python 3.12 and Embree on x86-64.

```sh
python3 -m venv .bake/env
.bake/env/bin/pip install numpy==2.3.5 scipy==1.17.0 embreex==4.4.0.post1
node tools/geometry.js
.bake/env/bin/python tools/light.py
```

## Sources

The following models, materials and panorama are [CC0](https://polyhaven.com/license).

| Poly Haven asset | Artist |
| --- | --- |
| [American Walnut Veneer](https://polyhaven.com/a/american_walnut_veneer) | Jenelle van Heerden |
| [Antique Ceramic Vase 01](https://polyhaven.com/a/antique_ceramic_vase_01) | James Ray Cock |
| [Book Encyclopedia Set 01](https://polyhaven.com/a/book_encyclopedia_set_01) | John Malcolm |
| [Boombox](https://polyhaven.com/a/boombox) | Thomas Paul Mouilleron |
| [Chess Set](https://polyhaven.com/a/chess_set) | Riley Queen |
| [Coffee Table Round 01](https://polyhaven.com/a/coffee_table_round_01) | Ulan Cabanilla |
| [Forest Slope](https://polyhaven.com/a/forest_slope) | Andreas Mischok |
| [Herringbone Parquet](https://polyhaven.com/a/herringbone_parquet) | Jenelle van Heerden, Sergej Majboroda |
| [Mid Century Lounge Chair](https://polyhaven.com/a/mid_century_lounge_chair) | Kuutti Siitonen |
| [Potted Plant 01](https://polyhaven.com/a/potted_plant_01) | Rico Cilliers |
| [Potted Plant 02](https://polyhaven.com/a/potted_plant_02) | Rico Cilliers |
| [Side Table 01](https://polyhaven.com/a/side_table_01) | James Ray Cock |
| [Sofa 02](https://polyhaven.com/a/sofa_02) | Kirill Sannikov |
| [Television 02](https://polyhaven.com/a/television_02) | Benny Weimer |
| [Vintage Wooden Drawer 01](https://polyhaven.com/a/vintage_wooden_drawer_01) | James Ray Cock |
| [White Plaster 02](https://polyhaven.com/a/white_plaster_02) | Rob Tuytel |

The Metropolitan Museum of Art provides the public domain images below
through [Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access).

- [Stage Fort across Gloucester Harbor](https://www.metmuseum.org/art/collection/search/11396) by Fitz Henry Lane
- [The Mountain Ford](https://www.metmuseum.org/art/collection/search/10496) by Thomas Cole
- [River Scene](https://www.metmuseum.org/art/collection/search/10796) by Asher Brown Durand
- [‘Lotto’ Carpet](https://www.metmuseum.org/art/collection/search/445297), cropped and rotated for the floor

Instrument Serif uses the [SIL Open Font License](public/OFL.txt).
Three.js and the bundled meshoptimizer decoder use the [MIT license](public/MIT.txt).

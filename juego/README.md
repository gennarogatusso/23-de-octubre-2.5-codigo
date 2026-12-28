# 23 de octubre

Terror en primera persona en el Cerro Amigo, El Bolsón. Dura entre 20 y 30 minutos. Jugalo con auriculares.

## Arrancar

Necesitás [Node.js](https://nodejs.org) 20 o más nuevo.

```
npm install
npm run dev
```

Se abre solo en el navegador (Chrome o Edge). `npm run build` deja la versión final en `dist/`.

## Controles

| Tecla | Qué hace |
| --- | --- |
| W A S D, Shift | caminar, correr |
| Ctrl (o C) | agacharse |
| Clic izquierdo | sacar una foto; con el celular abierto, mandar la foto o cambiar de pantalla |
| E o Tab | celular, o usar lo que está enfrente |
| 1 a 4, rueda | pantallas del celular; acercar el mapa y pasar fotos |
| Q | mandarle la ubicación a Lucho: marca dónde estás en el mapa |
| F, R | prender o apagar la linterna, cambiarle las pilas |
| Clic derecho | tapar la luz: no te ven, y no ves |

Se guarda solo con cada foto. "Continuar" en el menú retoma desde ahí.

## Poner tus sonidos y modelos

**Sonidos:** reemplazá estos archivos en `public/audio/`, con el mismo nombre. Si borrás uno, el juego lo sintetiza por código.

`piano_nota_1.wav` a `piano_nota_6.wav`, `piano_golpe.wav`, `voz_mamadas.wav`, `voz_joven_1.wav`, `voz_joven_2.wav`, `voz_susurro_hermano.wav`, `voz_susurro_hermano2.wav`, `voz_final.wav`

Estos no vienen porque se sintetizan al cargar. Si los agregás, se usan los tuyos. Tienen que ser loops, sin corte al repetir:

`drone_bosque.wav`, `drone_peligro.wav`, `canto_ritual.wav`, `persecucion.wav`

**Modelos:** `public/models/joven.glb` y `public/models/encapuchado.glb`, mirando a +Z, en metros y con los pies en y = 0. Con un modelo propio se pierden las animaciones por código (el giro de cabeza y la carrera en cuatro patas).

**En el .exe:** creá una carpeta `mis-archivos` al lado del .exe, con `audio/` y `models/` adentro, y poné los archivos ahí.

## Dónde está cada cosa

- `src/datos/mapa.js`: alturas, senderos y lugares reales
- `src/mundo/`: terreno, árboles, objetos, cielo, fuego y materiales
- `src/juego/juego.js`: guion, pruebas, ritual, escape y final
- `src/juego/director.js`: cuándo y cómo asusta
- `src/personajes/`: El Vigía, los encapuchados y el joven
- `src/audio/`: sonido 3D, ambiente, música por capas y síntesis
- `src/post.js`: niebla, sombras de contacto, grano, color y fotos nocturnas
- `herramientas/`: los scripts de Python que generaron texturas, mallas y audio (no hacen falta para jugar)

## Créditos

Mapa: © colaboradores de OpenStreetMap (ODbL). Relieve: SRTM (NASA/USGS) vía OpenTopoMap (CC-BY-SA) para el cerro y vía Valhalla para los 52 km de alrededor (`src/datos/relieve.js`).
Texturas de suelo y roca: ambientCG, Ground037 y Rock023 (CC0). Piano: Salamander Grand Piano, Alexander Holm (CC-BY 3.0), desafinado para el juego. Sonidos: Kenney, OpenGameArt y Freesound vía FSD50K (CC0). Voces: Piper, voz es_MX "ald" (dominio público). Tipografías: Spectral y Roboto (OFL). Motor: Three.js (MIT).

Obra de ficción. La secta y los personajes no existen.

## Versión 2

- Ciclo de día y noche con la posición real del sol, la luna y las estrellas en El Bolsón el 23/10/2026 (`src/mundo/tiempo.js`, `atmosfera.js`, `cielo.js`) y clima que cambia solo (`clima.js`).
- Pruebas en cualquier orden: valen cinco de las ocho del cerro. El celular solo muestra las que ya encontraste.
- Modelos escaneados de Poly Haven (CC0): rocas, tocones, troncos, ramas, helechos, pastos, arbustos, linterna, mesa y silla. Se convierten con `herramientas/modelos_reales.py`.
- Mano, ropa y zapatillas: MakeHuman (CC0). Árboles de hoja ancha: EZ-Tree (MIT). Texturas: Poly Haven y ambientCG (CC0). Estrellas: d3-celestial (BSD).

- Auto: "Beetle/Fusca (Version 1)" (https://sketchfab.com/3d-models/beetlefusca-version-1-cb6e82e73386448fb3b4e2dd25255a5e) de soujagah (https://sketchfab.com/soujagah), licencia CC-BY 4.0 (http://creativecommons.org/licenses/by/4.0/). Modificado: pintura, barro, óxido y texturas unidas (`herramientas/auto.py`).
- Tréboles, ortigas, romazas, arbustos, musgo, ramas de los cipreses, tablones y postes de la pasarela y del cerco, maderas y corteza del arrayán: Poly Haven (CC0). Hongos: propios (`herramientas/hongos.py`).
- Cielo: foto 360 `overcast_soil` de Poly Haven (CC0), `herramientas/cielo.py`. Choza de la entrada: "Medieval shack", OpenGameArt (CC0), `herramientas/choza.py`.
- Relieve: SRTM (NASA/USGS), vía Valhalla / OpenStreetMap; el Piltriquitrón está medido cada 250 m.
- Suelos (hojarasca, tierra, pasto, musgo): Poly Haven `forest_leaves_03`, `forest_ground_04`, `forrest_ground_01` y ambientCG `Ground037` (CC0). `herramientas/paleta.py` lleva todas las texturas naturales a la misma gama.
- F3 muestra FPS, resolución y placa de video.

## Version para el navegador
`WEB_PUB=<copia liviana de public> npx vite build --outDir <salida>` y despues `python3 herramientas/paquetes_web.py <copia liviana> <salida>` junta audio, mallas y texturas en pocos archivos.

Sonidos de ambiente (`herramientas/ambiente.py`): viento de felix.blume (Freesound 139337, CC0), arroyo de gluckose (333987, CC0), aves de kvgarlic (156826, CC0), hojas secas de qubodup (OpenGameArt, CC0); viento en los arboles, buho, ranas, carpintero, lluvia, gotas, trueno y valle de noche de Moodist (licencia de contenido de Pixabay o CC0).

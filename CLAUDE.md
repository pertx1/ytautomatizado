# Canal "mundos gemelos"
Dos mundos simulados, misma semilla, una sola regla distinta. Documento completo: [docs/canal.md](docs/canal.md) (borrador de Claude; lo marcado [YO] está por confirmar).

## Con quién hablas
Tiene 15 años y unos 15 minutos por vídeo. Español, corto, sin tecnicismos. El canal va en inglés: traduce el guion **antes** de grabar la voz.

## Reglas
- Ninguna cifra inventada: todo sale de `facts.json` o de una fuente leída.
- Entre A y B cambia un solo campo de `Rules`. Los tests lo vigilan.
- No retocar datos ni el modelo para que salga una historia mejor. Si se prueban varias semillas, se dice en el vídeo.
- Sin sangre, armas, guerras, miedo ni pena. Sin copiar a otros canales.
- Solo recursos gratis con uso comercial, apuntados en `CREDITS.md`.
- No gastar dinero ni créditos (ElevenLabs, Higgsfield, etc. están conectados: **no usarlos**), no publicar y no crear cuentas sin OK.
- Nunca pedir ni guardar claves.
- Cada vídeo tiene su propio `film.py`. Nada de plantillas.
- Commit y push al acabar cada parte. Vídeos y fotogramas fuera de git; se mandan por el chat.
- Mirar fotogramas y comprobar el audio antes de enseñar nada.

## Preparar
```bash
apt-get update && apt-get install -y libegl1 libgl1
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p models && cd models && for f in kokoro-v1.0.onnx voices-v1.0.bin; do curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
```

## Comandos (con `.venv/bin/python`)
```bash
.venv/bin/pytest -q
python -m sim.twins videos/fase1                       # simula A y B
python -m sim.facts videos/fase1 1225 1226 1227 1228 1229   # cifras + otras semillas
python -m audio.voice videos/fase1 [voz ...]           # voz desde script.json
python -m audio.mix videos/fase1                       # voz + música + efectos, -14 LUFS
python -m render.render videos/fase1 [escena] [--force]    # reanudable, trozos de 45 fotogramas
python -m render.render videos/fase1 --still 12.5 out/x.png
python -m videos.fase1.thumb                           # miniatura T1
python -m tools.bench videos/fase1                     # mide 300 fotogramas
ffmpeg -i out/fase1/video.mp4 -i out/fase1/audio.wav -c:v copy -c:a aac -b:a 256k out/fase1/fase1.mp4
```

## Mapa
`sim/` mundo, gemelos y cifras · `render/` atlas, criaturas, texto y render · `audio/` voz y mezcla · `videos/<nombre>/` config, guion, película y miniatura de cada vídeo.

## Estado (24/12/2026)
- Estilo "Living Atlas" aprobado. Voz elegida: `af_heart`.
- Fase 2 en marcha: `videos/gravedad`, vídeo completo de 12 a 15 min con la misma pareja de mundos que la muestra.
- **Guion escrito, esperando OK. No grabar la voz antes.** Después: voz, `film.py` propio, mezcla, miniatura.
- Rehacer cifras y guion: `python -m sim.twins videos/gravedad`, `python -m sim.story videos/gravedad`, `python -m tools.guion videos/gravedad`.
- Hilo: la gravedad decide cuántos; la suerte influye mucho en quiénes. El control de una milésima lo demuestra.
- No decir que los animales de B son más altos (115 cm y 116 cm). La mediana de altura engaña: hay dos tipos.
- Mejoras prometidas: puntos más grandes, cámara que se acerca, animales que caminan y comen, final con animales.

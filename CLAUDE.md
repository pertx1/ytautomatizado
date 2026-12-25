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

## Vídeo de la gravedad
```bash
python -m sim.twins videos/gravedad && python -m sim.story videos/gravedad && python -m sim.extra videos/gravedad   # datos (no están en git)
python -m tools.guion videos/gravedad && python -m audio.narrate videos/gravedad af_heart   # guion y voz por frases (holds.json = pausas)
python -m videos.gravedad.mix && python -m videos.gravedad.thumb && python -m render.render videos/gravedad
python -m tools.contact videos/gravedad out/x.png s6_2@.9 s8_4@.5   # hoja de fotogramas de cada plano
```

## Estado (24/12/2026)
- Estilo "Living Atlas" aprobado. Voz elegida: `af_heart`.
- Fase 2: `videos/gravedad`, vídeo completo de 13 min. **Vídeo y miniatura aprobados.** Sin publicar: hace falta su OK aparte. Textos para subirlo en `videos/gravedad/youtube.md`; título elegido: "I Cut Gravity in Half for 2,000 Years". Lo sube quien lleva el canal.
- `film.py` tiene un plano por frase del guion (`s6_2` = capítulo 6, frase 2). Si cambia una frase, borrar en `out/` los planos posteriores: se mueven los tiempos.
- Hilo: la gravedad decide cuántos; la suerte influye mucho en quiénes. El control de una milésima lo demuestra.
- Altura: en la pareja principal no hay gigantes (115 y 116 cm), pero con media gravedad 3 de 10 simulaciones suben a unos 156 cm y con gravedad normal ninguna. No decir que la gravedad no cambia los cuerpos.
- La mediana de altura de todos engaña: hay dos tipos.
